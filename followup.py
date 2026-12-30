"""One place that knows what Y-AI just asked and reads the next sentence as its answer.

The normal pipeline answers first. This module steps in only when that answer is stuck: it repeats the sentence
back, says it did not understand, or drops a detail the person just gave. Only a plain answer is taken here: no new
complaint, no question, no warning sign, nobody else's story, so warnings are never decided here.
"""
import copy
import re
import unicodedata

import intake
import local_nlu
from chatbot import detail_duration
from conversation import merge_facts, short_answer_state
from nlp import SELF_AT_START, SYMPTOM_DISPLAY, fold_text
from symptom_slots import store_slots

# ---------------------------------------------------------------- what was just asked
_ASKED = (
    ("age", r"tuổi"),
    ("temperature", r"nhiệt (?:độ|kế)|bao nhiêu độ"),
    ("more", r"khó chịu nào khác|còn gì khác|còn chỗ nào|điều mới thấy khó chịu|muốn kể thêm|hỏi thêm gì"),
    ("trigger", r"tăng lên hoặc đỡ|nặng hơn hoặc đỡ|đỡ hơn không|làm (?:nó )?(?:đỡ|tăng|nặng)|trước khi ngủ"),
    ("severity", r"mức (?:này|khó chịu|độ)|nhẹ, vừa|nặng cỡ nào|so với mọi khi|ảnh hưởng (?:tới|đến)"),
    ("episode", r"mỗi cơn|kéo dài (?:khoảng )?bao lâu|liên tục hay"),
    ("onset", r"từ khi nào|từ hồi nào|bắt đầu|bao lâu rồi|lúc nào vậy"),
    ("quality", r"kiểu gì|âm ỉ, quặn|đau kiểu"),
    ("location", r"vị trí|ở đâu|chỗ nào|vùng nào|một bên, cả đầu|bên trái hay phải|khớp nào"),
    ("worry", r"chuyện gì|điều gì .{0,30}(?:lo|nghĩ|buồn|nặng)"),
    ("presence", r"(?:bạn )?có .{2,80} không\?"),
)


def question_of(reply):
    lines = [line.strip() for line in re.split(r"(?<=[.!?])\s+|\n+", reply or "") if "?" in line]
    return lines[-1] if lines else ""


def asked_slot(reply):
    # The whole paragraph is read: "nhẹ, vừa hay nặng? Có làm bạn khó ngủ không?" asks how bad, not yes or no.
    question = next((part for part in reversed((reply or "").split("\n\n")) if "?" in part), "").lower()
    return next((slot for slot, pattern in _ASKED if re.search(pattern, question)), None) if question else None


def last_reply(conv):
    return next((row["content"] for row in reversed(conv.get("messages", ())) if row["role"] == "bot"), "")


# ---------------------------------------------------------------- what the sentence says
_TAIL = r"(?: (?:dau|a|nha|nhe|nghen|do|ha|ban|bac si|bs|roi|thoi|luon|het|ne|ak))*"
_NOTHING = re.compile(
    r"(?:(?:da|u|uh|um|o|a) )?(?:(?:khong|hong|hok|ko|chang|cha|chua)(?: (?:co|con|thay|bi))?"
    r"(?: (?:gi|chi|cai gi|trieu chung gi|cho nao))?(?: (?:khac|nua|them))*|het(?: (?:roi|gi|y))*|"
    r"(?:chi )?(?:co )?(?:nhiu|bay nhieu|vay|the|nhieu do|bao nhieu do)(?: (?:thoi|do|la het))+|du roi|chac (?:la )?het(?: roi)?|"
    r"khong con gi(?: (?:khac|nua))*)" + _TAIL)
_YES = re.compile(r"(?:(?:da|a|thi) )?(?:u|um|uh|uhm|vang|da|dung(?: (?:roi|vay|the))?|phai(?: roi)?|co|ok|oke|okay|"
                  r"chac (?:vay|the|la vay)|cung (?:vay|co))" + _TAIL)
_UNSURE = re.compile(r"\b(?:(?:khong|hong|hok|ko|chang|chua|cha) (?:biet|ro|nho|de y|chac)|kho (?:ta|noi|dien ta|noi lam)|"
                     r"de (?:coi|xem|nghi)|khong phan biet duoc|sao sao)\b")
# Words that keep the talk going without telling anything: never written down as a symptom or a detail.
_END = r"(?: (?:di|nha|nhe|nghen|a|ha|da|do|ban|bac si|bs|nhieu|lam|roi|thoi|luon|ne|ak|ghe|nua))*"
_THANKS = re.compile(r"(?:(?:da|u|ok|oke|okay|vang) )*(?:(?:xin )?cam on|thank(?: you|s)?|tks|cam onn?)(?: (?:ban|bac si|bs))?" + _END)
_GO_ON = re.compile(r"(?:(?:ban|bs|bac si|cu) )*(?:hoi(?: (?:tiep|them|nua))?|ke tiep|tiep|noi tiep)(?: (?:di|nua))" + _END)
_FED_UP = re.compile(r"\b(?:hoi (?:chi |gi |sao )?(?:ma )?(?:nhieu|hoai|quai|lam|mai)|dung hoi|khoi hoi|hoi (?:hoai|hoi))\b")
_FILLER = re.compile(r"(?:(?:thi|chac) )?(?:vay(?: (?:do|day|a))?|vay thoi|o|u|um|uh|ukm|hmm+|sao cung duoc|noi sao(?: gio| day)?|"
                     r"biet noi sao(?: gio)?|sao gio|ke di|thi ke)" + _END)

_QUESTION = re.compile(r"\?|\b(?:co sao|tai sao|vi sao|sao (?:vay|the|day)|lam (?:sao|gi|the nao)|the nao|bi gi|benh gi|"
                       r"co nen|nen (?:lam|an|uong|di|kham|kieng)|kham o dau|khoa nao|co (?:nguy hiem|lay|nang) (?:khong|hong))\b")
_OTHER_BUSINESS = re.compile(r"\b(?:thuoc|uong|toa|tiem|mua|tom tat|cam on|thank|tam biet|bye|chao|ngu ngon|ban (?:la|ten|an)|"
                             r"dat lich|bac si nao|benh vien)\b")
_PLACE = re.compile(
    r"\b(?:ben (?:trai|phai)|hai ben|mot ben|ca hai|o giua|chinh giua|giua|quanh|xung quanh|phia|tren ron|duoi ron|ron|"
    r"thuong vi|ha suon|thai duong|(?:ben|vung|khop|dau|o) hong|hong (?:trai|phai|ben)|tran|gay|dinh dau|sau dau|dang sau|phia sau|phia truoc|khap|ca dau|ca bung|"
    r"ca nguoi|o (?:day|do|cho)|lan (?:ra|xuong|len|qua) \w+|cho (?:nay|do|kia)|"
    r"canh tay|ban tay|cang tay|cang chan|ban chan|bap chan|\bdui\b|ngon (?:tay|chan)|khuyu tay|mat (?:phai|trai)|tai (?:phai|trai)|ham (?:duoi|tren)|bung duoi|bung tren|that lung|mot cho|"
    r"(?:lung|bung|dau) (?:tren|duoi|giua)|long ban|ngon)\b")
_WHEN = re.compile(
    r"\b(?:(?:tu|hoi|bat dau(?: tu| hoi| tu hoi)?) (?:hom|toi|sang|trua|chieu|bua|dem|luc|tuan|thang|nam|qua|nay|may|"
    r"khoang|\d+|mot|hai|ba)\b[a-z0-9 ]{0,14}|hom qua|hom kia|hom no|sang nay|toi qua|dem qua|chieu nay|trua nay|"
    r"hom ray|bua gio|may (?:hom|bua|ngay|tuan|thang) (?:nay|roi)|tu (?:luc|khi|dot|sau) [a-z0-9 ]{2,24}|(?:ca|hon) (?:tuan|thang|ngay|nam)(?: (?:nay|roi))*|(?:\d+|(?:hai|ba|bon|nam|sau|bay|tam) (?:ba|bon|nam|sau|bay|tam|chin)(?= (?:bua|ngay|hom|tuan|thang|nam))|mot|hai|ba|bon|nam|sau|bay|vai|may|hai ba|"
    r"ba bon) (?:(?:bua|ngay|hom|tuan|thang|nam)(?: (?:nay|roi|truoc))*|(?:tieng|gio)(?: (?:nay|roi|truoc))+)|moi (?:day|bi|co|dau|hom)|lau roi|vua moi)\b")
_LASTING = re.compile(
    r"\b(?:moi (?:lan|con|dot)|(?:\d+|may|vai|mot|hai|nua) (?:phut|giay)|luc co luc khong|tung (?:con|dot|hoi|luc)|"
    r"(?:hai|ba|bon|nam|sau|may|vai|[2-9]|\d\d) (?:(?:ba|bon|nam|sau) )?(?:lan|cu|bai)(?! dau)|lien tuc|ca ngay|suot|hoai|"
    r"(?:\d+|may|vai|mot|hai|nua) (?:tieng|gio)(?: (?:la|thi))? (?:het|khoi)|thinh thoang|lau lau|het roi lai|roi lai (?:bi|dau|sot|ho|ngua|nhu cu|noi)|(?:sot|dau|ho|ngua|bi) (?:di )?(?:roi )?lai|keo dai|mot (?:lat|chut|hoi)|"
    r"(?:am i|dai dang) (?:ca|suot))\b")
_QUALITY = re.compile(r"\b(?:am i|quan(?: that)?|nhoi|rat|buot|tuc|dau nang|nang nang|cang(?: tuc)?|cham chich|giat(?: giat)?|"
                      r"bong rat|e am|nhuc|that|keo cang|dau nhu|khan|co dom|khac dom)\b")
_HIGH = re.compile(r"\b(?:nhieu|du(?: doi)?|qua troi|khong chiu (?:noi|duoc)|chiu (?:khong|hong) (?:noi|duoc)|khung khiep|"
                   r"nang(?! (?:nhat|nang|hon|o\b|ben))|(?:8|9|10) ?(?:/|tren) ?10|kho (?:ngu|an|tap trung|lam viec)|(?:khong|hong) (?:ngu|an|lam) (?:duoc|noi))\b")
_MIDDLE = re.compile(r"\b(?:vua(?: vua)?|tam tam|trung binh|kha(?: la)?|(?:4|5|6|7) ?(?:/|tren) ?10|cung hoi)\b")
_LOW = re.compile(r"\b(?:nhe|it thoi|chut chut|chiu duoc|so so|(?:1|2|3) ?(?:/|tren) ?10)\b")
_CHANGE = re.compile(
    r"\b(?:khi|luc|moi khi|moi lan|sau khi|truoc khi|an (?:vo|xong|no)|doi bung|nam|ngoi|dung len|di lai|cui|van dong|"
    r"lam viec|troi (?:lanh|nong)|nghi ngoi|ve (?:dem|toi|khuya)|buoi (?:sang|toi|chieu|trua))\b.*\b(?:tang|dau hon|"
    r"nang hon|te hon|do|bot|giam|bi|nhieu hon)\b|\b(?:do|bot|tang|nang hon|dau hon) (?:khi|luc)\b|"
    r"\b(?:khong|hong|chua) (?:thay )?(?:gi )?(?:dac biet|ro|de y)\b|\bve (?:dem|toi|khuya)\b|"
    r"\b(?:dem|toi|khuya|sang|trua|chieu)\b[^.]{0,16}\bhon\b|\b(?:nghi|nam|ngu|uong|an)(?: \w+){0,2} (?:thi|la) (?:do|bot|het|khoi)\b|\bsau (?:khi )?(?:an|uong|ngu|lam)\b")
_FEELING = re.compile(r"\b(?:buồn(?! (?:nôn|ngủ|tiểu|đi|cười|ói|mửa))|lo(?: lắng| quá| lắm| ghê)|lo$|sợ(?! mũi)|"
                      r"chán(?! ăn)|nản|stress|tủi|tức|bực|áp lực|mệt (?:quá|ghê|mỏi)|khổ|bất an|rầu)")
_FEELING_PLAIN = re.compile(r"\b(?:buon(?! (?:non|ngu|tieu|di|cuoi|oi|mua))|lo (?:qua|lam|ghe)|chan(?! an)|so qua|stress|"
                            r"ap luc|met qua|buon qua)\b")


def read(message):
    """The pieces of an answer found in the sentence; empty values are left out."""
    accented = unicodedata.normalize("NFC", message).lower().strip()
    said = re.sub(r"[^a-z0-9/ ]+", " ", fold_text(message))
    said = re.sub(r"\s+", " ", said).strip()
    found = {}
    if not said:
        return found
    for key, pattern in (("thanks", _THANKS), ("go_on", _GO_ON), ("filler", _FILLER)):
        if pattern.fullmatch(said) and not (key == "filler" and _NOTHING.fullmatch(said)):
            found[key] = True
    if _FED_UP.search(said) and "hơi" not in accented and "cung hoi" not in said:
        found["fed_up"] = True
    if _NOTHING.fullmatch(said):
        found["nothing"] = True
    if _YES.fullmatch(said):
        found["yes"] = True
    if _UNSURE.search(said):
        found["unsure"] = True
    feeling = (_FEELING_PLAIN.search(said) if accented.isascii() else _FEELING.search(accented))
    if feeling:
        found["feeling"] = feeling[0]
    if _QUESTION.search(accented if "?" in accented else said):
        found["question"] = True
    if found.keys() & {"nothing", "yes", "thanks", "go_on", "filler", "fed_up"}:
        return found
    if _PLACE.search(said) and not (re.search(r"\bhông\b", accented) and not re.search(r"(?:bên|vùng|khớp|đau|ở) hông|hông (?:trái|phải|bên)", accented)):
        found["location"] = True
    if _CHANGE.search(said):
        found["trigger"] = True
    if intake.outcome(message):
        found["trigger"] = True  # "xoa một hồi thì nhả ra" tells what eases it
    if _WHEN.search(said) and not found.get("trigger"):
        found["onset"] = True
    if _LASTING.search(said) and not found.get("trigger"):
        found["episode"] = True
    if _QUALITY.search(said):
        found["quality"] = True
    for level, pattern in (("high", _HIGH), ("moderate", _MIDDLE), ("low", _LOW)):
        if pattern.search(said):
            found["severity"] = level
            break
    return found


_LEAD_IN = re.compile(r"(?i)^(?:(?:cứ|dạ|da|ừ|ờ|à|thì|thi|chắc(?: là)?|chac(?: la)?|nó|no|là|la|cũng|cung|bị|bi|đau|dau|ở|o|"
                      r"tại|tai|chỗ|cho|khoảng|khoang|tầm|tam|cỡ|co|mình|minh|tui|tôi|toi|em)\s+)+(?=\S)")
_TRAIL = re.compile(r"(?i)(?:[\s,]+(?:á|a|ạ|ak|nè|ne|nha|nhé|nghen|đó|do|thôi|thoi|luôn|luon|hà|ha|bạn|bác sĩ|đấy|day))+$")


def tidy(message, *, keep_start=False):
    """The person's own words without the fillers around them."""
    words = message.strip(" .!,;…")
    words = _TRAIL.sub("", words) or words
    if not keep_start:
        words = _LEAD_IN.sub("", words) or words
    words = re.sub(r"(?i)^(?:bắt đầu (?:từ )?(?:hồi )?|từ hồi |hồi )", lambda m: "từ " if "từ" in m[0].lower() else "", words)
    return words[:120].strip()


# ---------------------------------------------------------------- what is being talked about
_FIRST = ("chest_pain", "abdominal_pain", "headache", "back_pain", "joint_pain", "neck_pain", "ear_pain", "sore_throat",
          "shortness_of_breath", "dizziness", "diarrhea", "vomiting", "cough", "restlessness")
_PART_WORDS = {"headache": "đầu", "abdominal_pain": "bụng", "back_pain": "lưng", "chest_pain": "ngực", "joint_pain": "khớp",
               "sore_throat": "họng", "ear_pain": "tai", "cough": "ho", "fever": "sốt", "restlessness": "ngủ",
               "dizziness": "chóng mặt", "diarrhea": "tiêu chảy", "nausea": "buồn nôn"}


def _present(conv):
    return [code for code, fact in conv["facts"].items() if fact["state"] == "present" and code in SYMPTOM_DISPLAY]


def _active_complaints(conv):
    return [index for index, row in enumerate(conv.get("complaints", ())) if row["state"] in {"present", "unsure"}]


def topic(conv):
    """("symptom", code), ("complaint", index), ("mood", None) or None."""
    complaints = conv.get("complaints", [])
    waiting = conv.get("complaint_question")
    if waiting and waiting["index"] < len(complaints):
        return ("complaint", waiting["index"])
    present = _present(conv)
    pending = conv.get("pending_question") or {}
    field = pending.get("field") or ""
    target = pending.get("target_symptom") or pending.get("symptom")
    if field.startswith("headache_"):
        target = "headache"
    elif field.startswith("abdominal_"):
        target = "abdominal_pain"
    question = question_of(last_reply(conv)).lower()
    named = [code for code in present if re.search(rf"\b{_PART_WORDS.get(code, SYMPTOM_DISPLAY[code].lower())}\b", question)]
    held = (conv.get("followup") or {}).get("topic")
    if named:
        return ("symptom", named[0])
    if target in present:
        return ("symptom", target)
    if held and held[0] == "symptom" and held[1] in present:
        return tuple(held)
    if present:
        return ("symptom", min(present, key=lambda code: _FIRST.index(code) if code in _FIRST else len(_FIRST)))
    active = _active_complaints(conv)
    if active:
        return ("complaint", active[-1])
    if conv.get("mood") and conv["turn_count"] - conv["mood"]["turn"] <= 6:
        return ("mood", None)
    return None


def _kind(conv, subject):
    if subject[0] == "complaint":
        return conv["complaints"][subject[1]].get("kind") or "general"
    if subject[0] == "mood":
        return "mind"
    return local_nlu.CODE_KIND.get(subject[1], "general")


def _label(conv, subject):
    if subject[0] == "complaint":
        return conv["complaints"][subject[1]]["text"]
    if subject[0] == "mood":
        return "chuyện này"
    return SYMPTOM_DISPLAY[subject[1]].split(" / ")[0].split(" (")[0].lower()


# ---------------------------------------------------------------- what is known and what is still missing
_PAINS = {"head", "abdomen", "back", "neck", "joint", "knee", "shoulder", "ear", "tooth", "throat", "chest", "mouth", "urine", "menstrual"}
_PLACED = {"head", "abdomen", "back", "joint", "knee", "shoulder", "tooth", "chest", "numbness", "skin", "swelling", "cramp"}


_PAIN_CODES = {"headache", "abdominal_pain", "back_pain", "neck_pain", "chest_pain", "joint_pain", "muscle_pain", "ear_pain",
               "sore_throat", "flank_pain", "burning_urination", "stiff_neck", "abdominal_discomfort"}
_PAIN_WORDS = re.compile(r"\b(?:đau|nhức|buốt|rát|dau|nhuc|buot|rat)\b", re.I)
_SHOWS_PLACE = {"skin", "swelling", "numbness", "cramp", "breast", "injury", "burn", "bite"}


def plan(conv, subject):
    """Which details are worth asking: only a pain has a kind of pain, only some things have a place."""
    kind = _kind(conv, subject)
    if kind in {"sleep", "mind"}:
        return ("onset", "worry", "severity")
    pain = (subject[1] in _PAIN_CODES if subject[0] == "symptom"
            else bool(_PAIN_WORDS.search(conv["complaints"][subject[1]]["text"])))
    placed = (kind in _PLACED and pain) or kind in _SHOWS_PLACE
    name = subject[1] if subject[0] == "symptom" else conv["complaints"][subject[1]]["text"]
    steady = re.match(r"(?i)(?:ăn|chán|mệt|ngủ|uể oải|loss_of_appetite|fatigue)", name)
    middle = ("quality", "trigger", "severity") if pain else ("severity",) if steady else ("episode", "severity", "trigger")
    return (("location",) if placed else ()) + ("onset",) + middle


def _known(conv, subject):
    if subject[0] == "complaint":
        details = conv["complaints"][subject[1]]["details"]
        known = {"location": "location", "onset": "onset", "severity": "severity", "trigger": "trigger"}
        have = {slot for slot, key in known.items() if key in details}
        if any(fact.get("duration") for fact in conv.get("facts", {}).values() if fact.get("state") == "present"):
            have.add("onset")  # the time was told about the sign this goes with
        if "more" in details:
            have |= {"quality", "episode", "worry"}
        return have
    if subject[0] == "mood":
        return set()
    fact, profile = conv["facts"].get(subject[1], {}), conv.get("profile", {})
    have = set()
    if kind := local_nlu.CODE_KIND.get(subject[1]):
        for row in conv.get("complaints", ()):
            if row.get("kind") == kind and row.get("state") == "present":
                have |= {slot for slot in ("location", "onset", "severity") if slot in row.get("details", {})}
    if fact.get("location") or subject[1] == "headache" and (profile.get("headache_side") or profile.get("headache_laterality")) \
            or subject[1] == "abdominal_pain" and profile.get("abdominal_location"):
        have.add("location")
    if fact.get("duration") or fact.get("elapsed_duration"):
        have.add("onset")
    if fact.get("episode_duration") or fact.get("frequency"):
        have.add("episode")
    if fact.get("quality") or subject[1] == "headache" and profile.get("headache_quality"):
        have.add("quality")
    if fact.get("circumstance"):
        have.add("trigger")
    if fact.get("severity") not in (None, "", "unspecified"):
        have.add("severity")
    return have


_ASK = {
    "location": {"head": "Bạn đau ở đâu trên đầu: trán, thái dương, sau gáy hay cả đầu?",
                 "abdomen": "Đau ở vùng nào của bụng: trên rốn, quanh rốn, bụng dưới hay một bên?",
                 "back": "Đau ở lưng trên, lưng giữa hay vùng thắt lưng?",
                 "joint": "Khớp nào đau, một bên hay cả hai?", "knee": "Đau mặt trước, mặt trong hay phía sau gối, một bên hay cả hai?",
                 "": "Bạn thấy {label} rõ nhất ở chỗ nào?"},
    # Not "từ khi nào": the older rules read that as the time of every symptom having been asked.
    "onset": {"sleep": "Chuyện khó ngủ này có từ hồi nào vậy bạn?", "mind": "Cảm giác này theo bạn được bao lâu rồi?",
              "": "{Label} có từ hồi nào vậy bạn?"},
    "quality": {"": "Cơn đau nó kiểu gì: âm ỉ, nhói, quặn hay rát?"},
    "episode": {"": "{Label} là liên tục hay lúc có lúc không, mỗi lần chừng bao lâu?"},
    "severity": {"sleep": "Ngủ ít vậy ban ngày bạn thấy mức nào: nhẹ, vừa hay nặng, có khó làm việc không?",
                 "mind": "Nó đang làm bạn khó ăn, khó ngủ hay khó làm việc tới mức nào: nhẹ, vừa hay nhiều?",
                 "": "Mức này nhẹ, vừa hay nặng? Có làm bạn khó ngủ, khó ăn hay khó làm việc không?"},
    "trigger": {"sleep": "Trước khi ngủ bạn thường làm gì, và có điều gì làm bạn đỡ trằn trọc hơn không?",
                "": "Có lúc nào nó nặng hơn hoặc đỡ hơn không, ví dụ khi ăn, khi nằm nghỉ hay khi làm việc?"},
    "worry": {"": "Lúc nằm xuống hay ngồi một mình, điều gì cứ quay lại trong đầu bạn nhiều nhất?"},
}


def _ask(conv, subject, slot):
    words = _ASK[slot]
    label = _label(conv, subject)
    if slot == "severity" and re.match(r"(?i)(?:ăn|chán ăn|ngon miệng)", label):
        return "Mấy bữa nay bạn ăn được chừng bao nhiêu so với mọi khi, còn uống nước được không?"
    return words.get(_kind(conv, subject), words[""]).format(label=label, Label=label[0].upper() + label[1:])


def _state(conv, subject):
    held = conv.setdefault("followup", {})
    key = f"{subject[0]}:{subject[1]}"
    if held.get("key") != key:
        held.update(key=key, topic=list(subject), asked=held.get("asked_by", {}).get(key, []))
    return held


def next_question(conv, subject):
    """The next missing detail for this topic, asked once; None when enough is known."""
    held = _state(conv, subject)
    asked = held.setdefault("asked_by", {}).setdefault(held["key"], [])
    have = _known(conv, subject)
    if len(asked) >= 3 or conv["turn_count"] - conv.get("followup", {}).get("quiet", -9) <= 3:
        return None
    for slot in plan(conv, subject):
        if slot not in have and slot not in asked:
            asked.append(slot)
            if subject[0] == "complaint":
                row = conv["complaints"][subject[1]]
                if slot not in row["asked"]:
                    row["asked"].append(slot)
                if slot in {"location", "onset", "severity", "trigger"}:
                    conv["complaint_question"] = {"index": subject[1], "field": slot}
                else:
                    conv.pop("complaint_question", None)
            else:
                # The last question owns the next short answer: an older one about a complaint no longer does.
                conv.pop("complaint_question", None)
            return _ask(conv, subject, slot)
    return None


# ---------------------------------------------------------------- recording
_FACT_FIELD = {"location": "location", "onset": "duration", "episode": "episode_duration", "quality": "quality",
               "trigger": "circumstance"}


def record(conv, subject, slot, value, level=None):
    """Put one answered detail where the sidebar and the summary read it."""
    if subject[0] == "complaint":
        details = conv["complaints"][subject[1]]["details"]
        key = slot if slot in {"location", "onset", "severity", "trigger"} else "more"
        held = details.get(key)
        if held and value.lower() in held.lower():
            return False
        details[key] = "; ".join(filter(None, [held, value]))[:300] if key in {"more", "trigger"} else value
        return True
    fact = conv["facts"][subject[1]]
    if slot == "severity":
        if not level:
            return False
        fact["severity"] = level
        return True
    field = _FACT_FIELD.get(slot)
    if slot == "episode" and re.search(r"(?i)\b(?:lúc có lúc không|thỉnh thoảng|lâu lâu|hoài|suốt|liên tục|cả ngày|từng)\b", value):
        field = "frequency"
    if not field:
        return False
    held = fact.get(field)
    if held and (field != "circumstance" or value.lower() in str(held).lower()):
        return False
    store_slots(fact, {field: (f"{held}, {value}" if held and field == "circumstance" else value, value)}, conv["turn_count"])
    if slot == "onset":
        fact["time_kind"] = "onset"
    return True


_PREDICATE = re.compile(r"\s+(?:nó|cứ|thì|là|bị|cũng|lại|hay|đang|no|cu|thi|la|bi|cung|lai|dang)\s+")


def _place_and_rest(words):
    """The place and what is said of it, when the answer to "where" is a whole sentence."""
    parts = _PREDICATE.split(words, maxsplit=1)
    if len(parts) == 2 and (local_nlu.body_word(parts[0]) or _PLACE.search(fold_text(parts[0]))) and len(parts[1].split()) >= 2 \
            and not _PLACE.search(fold_text(parts[1])):  # "nặng nhất là hai bên thái dương" goes on naming the place
        return parts[0].strip(" ,"), parts[1].strip(" ,")
    return None


# ---------------------------------------------------------------- wording
_SAID = {
    "location": "Vậy là {label} ở **{value}**.",
    "onset": "Mình ghi nhận {label} bắt đầu **{value}**.",
    "episode": "Mình ghi về thời gian của {label}: **{value}**.",
    "quality": "Cơn đau kiểu **{value}**, mình ghi lại rồi.",
    "trigger": "Mình ghi nhận thêm: **{value}**.",
}
_DEGREE_SAID = {"high": "Vậy là khá nặng rồi, chịu như vậy mệt lắm.", "moderate": "Mức vừa, mình ghi lại rồi.",
                "low": "Mức còn nhẹ, mình ghi lại rồi."}


def acknowledge(conv, subject, filled, message):
    """Say back what was understood, in ordinary words."""
    label = _label(conv, subject)
    parts = []
    for slot, value in filled:
        if slot == "severity":
            parts.append(_DEGREE_SAID[value])
            continue
        line = _SAID[slot].format(label=label, value=value)
        if slot == "onset" and not re.match(r"(?i)(?:từ|hôm|hồi|sáng|trưa|chiều|tối|đêm|mới|tuần|tháng|năm|tu|hom|sang|toi|moi)\b", value):
            line = f"Mình ghi lại: {label}, {value}." 
        if line not in parts:
            parts.append(line)
    return " ".join(parts[:2])


def _care_row(conv, subject):
    kind = _kind(conv, subject)
    return intake._entry_guide(kind)


def _topic_care(subject):
    if subject[0] != "symptom":
        return None
    from chatbot import guidance_data
    rows = [row for row in guidance_data()["topics"] if subject[1] in row.get("symptoms", ())]
    return rows[0] if len(rows) == 1 else None


def _summary_lines(conv):
    from chatbot import symptom_details
    lines = []
    listed = {group["code"]: group for group in symptom_details(conv)}
    for code in _present(conv):
        details = [str(item["value"]) for item in listed.get(code, {}).get("details", ())]
        lines.append(SYMPTOM_DISPLAY[code] + (": " + " · ".join(dict.fromkeys(details)) if details else ""))
    lines += [intake.complaint_lines(conv)[index] for index in _active_complaints(conv)]
    return lines


_UNSURE_LINES = ("Không sao đâu, chưa rõ cũng được.", "Được mà, chưa rõ thì mình để trống phần đó.",
                 "Ừ, không cần trả lời cho bằng được đâu.")
_THINKING = re.compile(r"\bde (?:coi|xem|nghi|nho)(?: (?:da|cai|lai|chut|ti))*$|\btu tu\b|\bcho (?:chut|ti)\b")


_AFTER = (
    "Ừ, vậy bạn cứ nghỉ ngơi nhé. Nếu thấy khác đi hoặc nặng hơn thì nhắn mình ngay, còn cần đưa bác sĩ xem thì "
    "bấm “Tải tóm tắt phiên”.",
    "Mình vẫn ở đây. Có thêm điều gì, dù nhỏ, bạn cứ nói.",
    "Chúc bạn mau dễ chịu hơn nhé. Khi nào cần thì quay lại kể tiếp.",
)


def wrap_up(conv, subject):
    """Close the topic with what was noted and what the sourced guide says to do."""
    held = _state(conv, subject)
    if held.get("wrapped") and conv["turn_count"] - held["wrapped"] <= 6:
        held["closed"] = held.get("closed", 0) + 1
        return _AFTER[(held["closed"] - 1) % len(_AFTER)]
    held["wrapped"] = conv["turn_count"]
    conv["pending_question"] = None
    conv.pop("complaint_question", None)
    row, topic_row = _care_row(conv, subject), _topic_care(subject)
    parts = []
    if lines := _summary_lines(conv):
        parts.append("Cảm ơn bạn đã kể. Mình đang ghi:\n" + "\n".join("• " + line for line in lines))
    care = row.get("care") or (topic_row or {}).get("care")
    if care:
        parts.append(f"**Lúc này bạn có thể:** {care[0].upper() + care[1:]}".rstrip(".") + ".")
    parts.append(f"**Nên đi khám** ở {row['specialty']} nếu {row['soon']}.")
    parts.append(f"**Gọi 115 hoặc đến cấp cứu ngay** nếu có: {row['urgent']}.")
    link = row.get("source") or (topic_row or {}).get("url")
    if link:
        parts.append(f"Nguồn: [{'WHO' if 'who.int' in link else 'NHS'}]({link})")
    parts.append("Có gì thay đổi bạn cứ nhắn mình nhé.")
    return "\n\n".join(parts)


_SUPPORT = {
    "buon": "Nghe bạn đang buồn, vừa mệt trong người vừa nặng trong lòng thì càng khó chịu hơn.",
    "lo": "Lo như vậy là dễ hiểu, nhất là khi trong người đang không ổn.",
    "so": "Mình hiểu bạn đang sợ. Mình ở đây cùng bạn gỡ từng chút.",
    "met": "Mệt vậy thì cực thật, bạn không cần cố tỏ ra ổn đâu.",
    "": "Nghe bạn đang khó chịu trong lòng, mình nghe đây.",
}


_HABITS = (
    (r"dien thoai|luot|tiktok|facebook|youtube|may tinh|xem phim|tivi|ti vi|choi game",
     "Cầm máy tới khi buồn ngủ là thói quen nhiều người mắc lắm. Ánh sáng màn hình làm mình khó ngủ hơn, bạn thử cất máy "
     "trước khi ngủ chừng một tiếng, đổi qua việc gì nhẹ nhàng như nghe nhạc êm xem sao."),
    (r"ca phe|cafe|tra dac|tra sua|nuoc tang luc|hut thuoc|ruou|bia",
     "Mấy thứ đó dễ làm khó ngủ lắm, nhất là khi dùng từ chiều tối. Bạn thử bớt lại vài hôm xem giấc ngủ có khác không."),
    (r"thuc khuya|ngu trua|gio ngu|day muon|lam dem|ca dem|hoc khuya",
     "Giờ ngủ thất thường dễ làm cơ thể lệch nhịp. Thử đi ngủ và thức dậy gần cùng một giờ mỗi ngày, kể cả ngày nghỉ."),
    (r"vao giac|tran troc|thuc giac|giat minh|day som|chap chon|khong ngu lai duoc",
     "Nằm hoài mà chưa ngủ được thì bực lắm. Nếu trằn trọc lâu, bạn thử dậy làm việc gì êm dịu một lát rồi hãy nằm lại."),
)


def _habit(said):
    return next((advice for pattern, advice in _HABITS if re.search(rf"\b(?:{pattern})\b", said)), None)


def support(feeling):
    plain = fold_text(feeling or "")
    return next((line for key, line in _SUPPORT.items() if key and re.search(rf"\b{key}\b", plain)), _SUPPORT[""])


# ---------------------------------------------------------------- the turn
def _new_report(message, conv, codes):
    """Does the sentence tell of something not yet on record?"""
    if any(conv["facts"].get(code, {}).get("state") != "present" for code in codes):
        return True
    found = (local_nlu.read(message) or {}).get("findings", ()) if local_nlu.active() else ()
    held = " ".join(row["text"].lower() for row in conv.get("complaints", ()))
    for item in found:
        if item.get("code") != "other" and conv["facts"].get(item.get("code"), {}).get("state") == "present":
            continue
        name = item.get("name")
        if name and name.lower() not in held:
            return True
    return False


_NOT_YET = re.compile(r"(?:(?:da|a) )?(?:chua|khong|hong|hok|ko|chang)(?: (?:co|thay|bi|nghe))?(?: (?:gi|het))?" + _TAIL)
_HELD_MOOD = (
    ("nothing", ("Ừ, không cần nói thêm đâu. Mình vẫn ở đây, lúc nào muốn thì bạn cứ kể. Tối nay ráng ăn chút gì và ngủ sớm nhé.",
                 "Được, bạn nghỉ đi. Khi nào lòng nặng lại thì quay lại đây, mình nghe.")),
    ("yes", ("Mình nghe đây, bạn cứ kể tiếp: chuyện gì làm bạn nghĩ nhiều nhất?",
             "Ừ, mình đang nghe. Trong chuyện đó, điều gì làm bạn khó chịu nhất?")),
    ("unsure", ("Không sao, có lúc cảm giác khó gọi tên lắm. Mấy hôm nay bạn ăn ngủ thế nào?",
                "Chưa nói rõ được cũng được mà. Lúc nào trong ngày bạn thấy nặng nề nhất?",
                "Bạn cứ thong thả, mình ngồi đây nghe.")),
)


def _mood_turn(message, conv, found):
    """A short word in a talk about feelings keeps that talk going instead of starting over."""
    for key, lines in _HELD_MOOD:
        if found.get(key) or key == "unsure" and found.get("filler") or key == "yes" and found.get("go_on"):
            seen = conv["mood"].get(key, 0)
            if seen >= len(lines):
                return None
            conv["mood"] = {**conv["mood"], key: seen + 1, "turn": conv["turn_count"]}
            return lines[seen], ("mood", None), []
    return None


def _presence(message, conv, previous):
    """"Chưa thấy", "hổng có nha" answer a yes or no question the short-answer list does not know."""
    pending = conv.get("pending_question") or {}
    code = pending.get("symptom")
    said = re.sub(r"[^a-z ]+", " ", fold_text(message)).strip()
    label = SYMPTOM_DISPLAY.get(code, "").split(" / ")[0].split(" (")[0].lower()
    if not label or label not in question_of(previous).lower() or code in conv["facts"] or short_answer_state(message):
        return None
    unsure = bool(_UNSURE.search(said))
    if not (unsure or _NOT_YET.fullmatch(said)):
        return None
    merge_facts(conv, {"unknown" if unsure else "denied": [code]})
    conv["pending_question"] = None
    lead = f"Mình ghi là bạn chưa rõ có {label} hay không." if unsure else f"Được, vậy là không {label}."
    subject = topic(conv)
    if not subject or subject[0] == "mood":
        return None
    question = next_question(conv, subject)
    return (f"{lead}\n\n{question}" if question else lead + "\n\n" + wrap_up(conv, subject)), subject, []


def _sleep_habit(message, conv, subject):
    advice = _habit(fold_text(message))
    if not advice or _kind(conv, subject) not in {"sleep", "mind"}:
        return None
    record(conv, subject, "trigger", tidy(message, keep_start=True))
    conv["pending_question"] = None
    conv.pop("complaint_question", None)
    held = _state(conv, subject)
    held["filled"] = [["trigger", message]]
    asked = held.setdefault("asked_by", {}).setdefault(held["key"], [])
    asked.extend(slot for slot in ("worry", "trigger") if slot not in asked)
    question = next_question(conv, subject)
    return advice + ("\n\n" + question if question else "\n\n" + wrap_up(conv, subject)), subject, held["filled"]


_OTHER_HELP = "Mình không đánh giá được người khác qua lời kể"
_OTHER_NEXT = (
    "Về người bạn vừa kể, nếu thấy thêm dấu hiệu gì (sốt, khó thở, lừ đừ, bỏ ăn uống…) bạn cứ nói, mình chỉ hướng tiếp.",
    "Chăm người bệnh cũng mệt lắm, bạn nhớ giữ sức nhé. Người đó có gì khác đi thì kể mình nghe.",
    "Mình vẫn ở đây. Nếu người đó nặng lên nhanh hoặc bạn thấy lo, đừng chần chừ đưa đi khám hoặc gọi 115.",
)


# Short sentences that need an answer of their own, not "Đã ghi: …".
_PLAN = re.compile(r"\b(?:(?:mai|chut|toi|ngay mai|tuan sau|sap) (?:(?:tui|toi|minh|em) )?(?:se )?(?:di|qua)|(?:tui|toi|minh|em) (?:se )?di) "
                   r"(?:kham|bac si|benh vien)\b")
_AGREED = re.compile(r"(?:vang|da|u|uh|um|ok|oke|okie|duoc roi|dung roi)(?: (?:a|ban|nha|nhe|roi))*")
_WHY = re.compile(r"(?:(?:ua|vay|ma|a|ban oi) )?(?:(?:tai |vi )?sao(?: lai)?(?: (?:bi|bi vay|vay|the|nhu vay|nhu the|v))+|do dau (?:ma )?(?:bi|vay))(?: (?:ta|ha|a|nhi|ban))*")
_STILL_FINE = re.compile(r"(?:(?:van|cung) )?(?:ngu|an|an ngu|an uong|di lai|sinh hoat|di tieu|tieu|di ngoai|uong nuoc) (?:(?:van|cung) )*"
                         r"(?:duoc|binh thuong|ngon|tot|on)(?: (?:thoi|a|het|ma))*")
_CAUSE = re.compile(r"(?i)^\W*(?:(?:chắc|có lẽ|có thể|hình như) )?(?:là )?(?:do|tại|vì) ")


def _plain_turn(message, conv):
    """(reply) for a plan, a "vâng", a thing that is still fine, or a guess at the cause; else None."""
    said = re.sub(r"[^a-z ]+", " ", fold_text(message))
    said = re.sub(r"\s+", " ", said).strip()
    words = message.strip(" .!?")
    subject = topic(conv)
    feeling_talk = subject is not None and subject[0] == "mood"
    if re.fullmatch(r"(?:(?:toi|tui|minh|em|con) )?(?:bi )?(?:dau|nhuc)(?: (?:qua|lam))?", said) \
            and not conv.get("facts") and not conv.get("complaints"):
        return "Bạn đau ở đâu trong người: đầu, ngực, bụng, lưng, tay chân hay chỗ khác?"
    if _WHY.fullmatch(said):
        return ("Chỉ qua lời kể mình chưa biết chắc vì sao, vì một khó chịu có thể do nhiều nguyên nhân; bác sĩ khám trực tiếp mới "
                "phân biệt được. Bạn để ý giúp xem nó hay đến lúc nào, sau khi ăn gì hay làm gì, để kể lại khi đi khám.")
    if _PLAN.search(said):
        return ("Vậy tốt rồi. Đi khám nhớ mang theo phần tóm tắt phiên này (bấm “Tải tóm tắt phiên”). Trước đó mà nặng lên thì "
                "đừng chờ, đi ngay. Chúc bạn mau khỏe.")
    if _STILL_FINE.fullmatch(said) or _CAUSE.match(words):
        notes = conv.setdefault("notes", [])
        if words not in notes:
            notes.append(words)
        lead = "Vậy là tốt, mình ghi lại" if _STILL_FINE.fullmatch(said) else "Mình ghi điều bạn nghĩ là nguyên nhân"
        return f"{lead}: {words[0].lower()}{words[1:]}."
    if feeling_talk and said:
        if _HABIT_TOLD.search(said):
            return f"Mình ghi nhận: {words[0].lower()}{words[1:]}. Những lúc nặng lòng như vậy, điều gì làm bạn thấy dễ thở hơn một chút?"
        if _WHEN.search(said):
            return f"Bạn kể là “{words}”. Từ dạo đó có chuyện gì xảy ra khiến bạn thấy như vậy không?"
        if _CHANGE.search(said):
            return f"Vậy là có lúc nhẹ hơn, có lúc nặng hơn: {words[0].lower()}{words[1:]}. Những lúc đó bạn thường đang làm gì?"
        if _HIGH.search(said) or _LOW.search(said):
            return "Mình nghe rồi. Chuyện này đang làm bạn khó ngủ, khó ăn hay khó làm việc không?"
    return None


def joined(message, conv):
    """"Đau" and then "bụng á": the two halves of one report, put together."""
    part = re.fullmatch(r"(?i)\W*(?:(?:ở|bị) )?(bụng|đầu|lưng|ngực|cổ|họng|răng|tai|mắt|chân|tay|gối|vai)(?: (?:á|a|đó|nè|này))*\W*",
                        unicodedata.normalize("NFC", message))
    if not part:
        return None
    for row in [row for row in reversed(conv.get("messages", ())) if row.get("role") == "user"][:2]:
        feeling = re.fullmatch(r"(?i)\W*(?:(?:tôi|tui|em|mình) )?(?:bị )?(đau|nhức|ngứa|tê|sưng|rát|mỏi)(?: (?:quá|lắm))?\W*",
                               unicodedata.normalize("NFC", row["content"]))
        if feeling:
            return f"{feeling[1].lower()} {part[1].lower()}"
    return None


def _small_talk(message, conv, found, previous):
    """Thanks, "ask me", "why so many questions" and fillers: keep company without writing anything down."""
    if found.keys() & {"feeling", "question"} or conv.get("risk_check"):
        return None
    held = conv.setdefault("followup", {})
    subject = topic(conv)
    if _THINKING.search(fold_text(message)) and (not subject or subject[0] == "mood"):
        return "Bạn cứ thong thả, nhớ ra lúc nào thì nói mình nghe lúc đó nhé.", subject, []
    about_other = previous.startswith(_OTHER_HELP) or held.get("other") == conv["turn_count"] - 1
    if found.get("thanks"):
        return "Không có chi, rất vui vì giúp được bạn. Bạn giữ sức nhé, khi nào thấy khác đi hoặc muốn kể thêm thì cứ nhắn mình.", subject, []
    if found.get("fed_up"):
        conv["pending_question"] = None
        conv.pop("complaint_question", None)
        held["quiet"] = conv["turn_count"]
        return ("Xin lỗi vì mình hỏi dồn. Bạn không cần trả lời hết đâu; muốn kể gì thì kể, còn không thì bấm “Tải tóm "
                "tắt phiên” để giữ lại phần đã nói."), subject, []
    if about_other and found.keys() & {"filler", "go_on", "yes", "unsure", "nothing"}:
        held["other"] = conv["turn_count"]
        held["other_said"] = held.get("other_said", -1) + 1
        lead = "Không sao, chưa rõ hết cũng được. " if found.get("unsure") else ""
        return lead + _OTHER_NEXT[held["other_said"] % len(_OTHER_NEXT)], subject, []
    if not (found.keys() & {"filler", "go_on"}):
        return None
    if subject and subject[0] == "mood":
        return None
    conv["pending_question"] = None
    conv.pop("complaint_question", None)
    if not subject:
        return "Mình đang nghe đây. Bạn thấy khó chịu ở đâu, hay đang có chuyện gì trong lòng?", None, []
    _state(conv, subject)
    lead = "Được, mình hỏi tiếp nhé." if found.get("go_on") else "Không sao, mình hỏi ý khác cho dễ trả lời nhé."
    question = next_question(conv, subject)
    return (f"{lead}\n\n{question}" if question else wrap_up(conv, subject)), subject, []


def _about_other(conv, previous):
    """The talk is about a relative: what follows is about them until the speaker says otherwise."""
    recent = [row["content"] for row in conv.get("messages", ()) if row.get("role") != "user"][-6:]
    return previous.startswith((_OTHER_HELP, "Mình ghi thêm về người bạn vừa kể")) \
        or not conv.get("facts") and any(line.startswith(_OTHER_HELP) for line in recent) \
        or (conv.get("followup") or {}).get("other") == conv["turn_count"] - 1


def take(message, conv, codes, *, model=False, stuck=False):
    """(reply, subject, filled) when the sentence answers what was asked, else None."""
    previous = last_reply(conv)
    words = len(message.split())
    if not previous or words > 30:
        return None
    if words <= 9 and (not codes or codes <= {"restlessness"} and read(message).get("fed_up")):
        if told := _small_talk(message, conv, read(message), previous):
            return told
    subject = topic(conv)
    if subject and subject[0] != "mood" and not (conv.get("risk_check") or "?" in message
            or _OTHER_BUSINESS.search(fold_text(message)) or _new_report(message, conv, codes - {"restlessness"})):
        if told := _sleep_habit(message, conv, subject):
            return told
    held_over = (conv.get("followup") or {}).pop("waiting", None)
    shown = asked_slot(previous)
    asked = shown or (held_over[0] if held_over and held_over[1] == conv["turn_count"] - 1 else None)
    if (earlier := _asked_before_comfort(conv)) and shown in {None, "worry"} and earlier in read(message):
        asked = earlier  # "Cả đầu" after a word of comfort still answers where it hurts
    if asked == "age" and not (re.search(r"\d|\btuoi\b|\b(?:chua|du roi|tren|duoi|lon|nho)\b", fold_text(message))
                               or read(message).get("yes")):
        asked = shown = None
    if asked == "presence" and not conv.get("risk_check"):
        told = _presence(message, conv, previous)
        if told or not stuck or len(message.split()) <= 2 and not read(message).keys() & {"severity", "quality", "onset",
                                                                                         "episode", "trigger", "location"}:
            return told
        asked = shown = None  # something else was said instead of yes or no
    if _about_other(conv, previous):
        if not codes and re.search(r"\b(?:dua di dau|di (?:kham )?o dau|kham (?:o )?(?:dau|khoa nao)|khoa nao|di bac si nao)\b",
                                   fold_text(message)):
            return ("Bạn đưa người đó tới phòng khám nội tổng quát hoặc bác sĩ gia đình trước, nơi đó sẽ chuyển đúng khoa. Đi cùng "
                    "và kể giúp: bắt đầu từ khi nào, thay đổi ra sao, đang dùng thuốc gì. Lú lẫn đột ngột, nói khó, yếu một bên "
                    "người hay ngất thì gọi 115 ngay."), None, []
        if codes or "?" in message or conv.get("risk_check") \
                or read(message).keys() & {"feeling", "question", "thanks", "fed_up"} \
                or SELF_AT_START.match(fold_text(message)):
            return None  # never filed under the speaker's own symptoms
        held = conv.setdefault("followup", {})
        held["other"] = conv["turn_count"]
        held["other_said"] = held.get("other_said", -1) + 1
        return (f"Mình ghi thêm về người bạn vừa kể: {tidy(message, keep_start=True)}. "
                + _OTHER_NEXT[held["other_said"] % len(_OTHER_NEXT)]), None, []
    if asked in {"age", "temperature", "presence"} \
            or shown and (conv.get("complaint_question") or {}).get("field") == "screen" \
            or (conv.get("pending_question") or {}).get("field") == "itch_location" \
            or (conv.get("pending_question") or {}).get("field") in {"age", "temperature_c"} and re.search(r"\d", message) \
            or conv.get("risk_check"):
        return None
    subject = topic(conv)
    if not subject:
        if asked == "more" and "nothing" in read(message):
            return "Được, khi nào có gì thêm hoặc thấy khác đi, bạn cứ nhắn mình nhé.", None, []
        return None
    said = fold_text(message)
    found = read(message)
    # "Không biết nữa" must not be filed under a symptom an older question named.
    if found.keys() & {"nothing", "yes", "unsure"} and asked != "presence":
        codes = set()
    # "Uống trà sữa nhiều" tells of a habit; "uống thuốc" is another matter.
    habit_told = _HABIT_TOLD.search(said) and not re.search(r"(?<!hut )\bthuoc\b(?! la)|\b(?:toa|tiem|mua)\b", said)
    if habit_told:
        found.pop("severity", None)  # "nhiều" counts the drinking, not the illness
    if found.get("question") or _OTHER_BUSINESS.search(said) and not habit_told or _new_report(message, conv, codes):
        return None
    if subject[0] == "mood":
        return None if model else _mood_turn(message, conv, found)  # a model reads the whole talk
    if re.search(r"\b\d{1,3} ?tuoi\b|\b(?:\d{2}(?:[.,]\d)?) ?do\b", said):
        return None
    if re.search(r"\b(?:nham|khong phai|sua lai|noi lai|mot lan|1 lan)\b", said):
        return None  # a correction or a single past episode is for the pipeline to place
    slots = [slot for slot in ("location", "onset", "episode", "quality", "trigger") if slot in found]
    low = unicodedata.normalize("NFC", message).lower()
    eased = r"\b(?:do do|do (?:chut|xiu)|bot (?:chut|xiu|roi))\b" if low == said else r"\b(?:đỡ|bớt) (?:được|chút|xíu|rồi)\b"
    if stuck and re.search(eased, said if low == said else low) and "trigger" not in found:
        return "Đỡ được chút là tín hiệu tốt, mình ghi lại. Nếu nặng trở lại thì bạn nhắn mình ngay nhé.", subject, []
    if asked in {"trigger", "severity"} and re.fullmatch(r"(?:cung )?binh thuong(?: thoi| a)?", said):
        found, slots = ({"nothing": True} if asked == "trigger" else {"severity": "low"}), []
    if "trigger" in found and re.search(r"\bhon\b", said):
        found.pop("severity", None)
    # "Đỡ rồi", "hết đau rồi", "nặng hơn" change the state and belong to the pipeline.
    if re.search(r"\b(?:do (?:roi|hon|nhieu)|het (?:roi|dau|bi|sot|ho)(?!(?: roi)? lai\b)|khoi (?:roi|han)|nang hon|te hon|tro nang)\b", said) \
            and "trigger" not in found and not found.get("nothing"):
        return None
    if found.get("unsure") and not _SOME_TIME.search(said):
        slots = [slot for slot in slots if slot not in {"onset", "episode"}]
    held = _state(conv, subject)

    if held.get("wrapped") and conv["turn_count"] - held["wrapped"] <= 6 and found.keys() & {"nothing", "yes"}:
        return wrap_up(conv, subject), subject, []
    if found.get("nothing"):
        if asked == "more" or asked is None:
            return wrap_up(conv, subject), subject, []
        conv["pending_question"] = None
        conv.pop("complaint_question", None)
        if asked == "severity" and re.search(r"\b(?:khac|them|het|nhiu|bay nhieu|vay thoi|the thoi|du roi)\b", said):
            return wrap_up(conv, subject), subject, []
        if asked == "severity":
            record(conv, subject, "severity", "nhẹ", "low")
            lead = "Vậy là chưa ảnh hưởng nhiều tới sinh hoạt, mừng cho bạn."
        elif asked == "trigger":
            lead = "Ừ, vậy là chưa thấy gì làm nó tăng hay giảm."
        else:
            lead = "Được, phần đó chưa có gì cũng không sao."
    elif found.get("yes"):
        if asked == "more":
            return "Ừ, bạn kể thêm nhé: còn chỗ nào khó chịu, hay điều gì đang làm bạn lo?", subject, []
        if asked in _ASK and not held.get("rephrased") == asked:
            held["rephrased"] = asked
            return ("Mình nghe đây. Bạn tả thêm giúp mình một chút: " + _ask(conv, subject, asked)[0].lower()
                    + _ask(conv, subject, asked)[1:]), subject, []
        lead = "Ừ, mình ghi nhận."
    elif _THINKING.search(said) and asked in _ASK:
        held["waiting"] = (asked, conv["turn_count"])  # the question stays open without being read out again
        return "Bạn cứ thong thả, nhớ ra lúc nào thì nói mình nghe lúc đó nhé.", subject, []
    elif found.get("feeling") and not slots and "severity" not in found:
        conv["mood"] = {"turn": conv["turn_count"], "word": found["feeling"]}
        conv["pending_question"] = None
        if asked in _ASK:
            held["waiting"] = (asked, conv["turn_count"])
            tail = "Trong lòng đang có chuyện gì thì bạn cứ nói ra, còn câu mình hỏi lúc nãy trả lời sau cũng được."
        else:
            tail = "Điều gì đang làm bạn nặng lòng nhất lúc này?"
        return support(found["feeling"]) + "\n\n" + tail, subject, []
    else:
        lead = None
        filled = []
        level = found.get("severity")
        if asked == "severity" and level:
            record(conv, subject, "severity", tidy(message), level)
            filled.append(("severity", level))
            slots = [slot for slot in slots if slot in {"trigger"}]
        elif asked in {"onset", "episode", "quality", "trigger", "location"} and asked in slots:
            slots.sort(key=lambda slot: slot != asked)
        elif asked == "episode" and "onset" in slots:
            slots = ["episode"]
        elif asked == "onset" and "episode" in slots:
            slots = ["episode"] if _BRIEF.search(said) else ["onset"]
        parts = [part for part in re.split(r"\s*[,;.]\s*", message.strip(" .!?")) if part] or [message]
        allowed = set(plan(conv, subject)) | {asked, "onset", "episode", "trigger"}
        if re.search(r"\b(?:mat|tai|tay|chan|ben|phia) (?:trai|phai)\b|\bca hai\b|\bhai (?:ben|mat|tai|tay|chan)\b", said):
            allowed.add("location")
        slots = [slot for slot in slots if slot in allowed]
        if asked == "episode" and "episode" not in slots and re.search(r"\b(?:\d+|may|vai|mot|hai|nua) (?:tieng|gio)\b", said):
            slots.insert(0, "episode")
        for slot in slots[:2]:
            # The clause that carries this detail, so one sentence does not fill two fields with the same words.
            clause = next((part for part in parts if slot in read(part)), message) if len(parts) > 1 else message
            if slot == "location" and not any(other in read(part) for part in parts for other in ("onset", "trigger")):
                clause = message.strip(" .!?")  # "hai bên, nặng nhất bên phải" is one place
            value = tidy(clause, keep_start=slot in {"trigger", "onset", "episode"})
            if slot == "location" and (parted := _place_and_rest(value)):
                value, rest = parted  # "bắp chân nó gồng cứng ngắc" is a place and what it feels like
                record(conv, subject, "quality", rest)
            if slot == "location" and subject == ("symptom", "headache") and "đầu" in value.lower():
                value = tidy(clause, keep_start=True)
            if value and not any(value.lower() in other.lower() or other.lower() in value.lower() for _, other in filled) \
                    and record(conv, subject, slot, value):
                filled.append((slot, value))
        if level and asked != "severity" and record(conv, subject, "severity", tidy(message), level) \
                and level == "high" and not filled:
            filled.append(("severity", level))
        if not filled:
            if found.get("unsure"):
                held["unsure"] = held.get("unsure", 0) + 1
                lead = _UNSURE_LINES[(held["unsure"] - 1) % len(_UNSURE_LINES)]
            elif asked == "worry" and words >= 2:
                conv["mood"] = {"turn": conv["turn_count"], "word": found.get("feeling", "lo")}
                record(conv, subject, "trigger", tidy(message, keep_start=True))
                lead = "Cảm ơn bạn đã nói ra. Mang chuyện đó trong đầu thì khó mà yên được."
            elif asked in _ASK and shown and 1 <= words <= 14 and not _HABIT_TOLD.search(said) \
                    and not (asked in {"onset", "episode"} and not (_TIMEISH.search(said) and intake._fits("onset", message))):
                value = tidy(message, keep_start=True)
                if not record(conv, subject, asked, value, found.get("severity")):
                    return None
                lead = f"Mình ghi lại theo đúng lời bạn: **{value}**."
            elif words <= 16 and (value := tidy(message, keep_start=True)) and _HABIT_TOLD.search(said):
                notes = conv.setdefault("notes", [])
                if value not in notes:
                    notes.append(value)
                lead = f"Mình ghi thêm: **{value}**. Chi tiết này bác sĩ sẽ muốn biết."
            elif stuck and 2 <= words <= 8 and re.match(r"(?:khong|hong|chua|chang|ko) ", said):
                value = message.strip(" .!")
                notes = conv.setdefault("notes", [])
                if value not in notes:
                    notes.append(value)
                lead = f"Được, mình ghi là {value[0].lower()}{value[1:]}."
            elif stuck and 2 <= words <= 16 and _BEHAVES.search(said) and record(conv, subject, "trigger", tidy(message, keep_start=True)):
                lead = f"Mình ghi thêm: **{tidy(message, keep_start=True)}**."
            elif stuck and words <= 16 and found.keys() & {"severity", "quality", "onset", "episode", "trigger"}:
                value = tidy(message, keep_start=True)
                notes = conv.setdefault("notes", [])
                if value not in notes:
                    notes.append(value)
                lead = f"Mình ghi thêm: **{value}**."
            else:
                return None
        else:
            lead = acknowledge(conv, subject, filled, message)
            if found.get("feeling"):
                lead += " Nghe bạn đang không vui nữa, mình hiểu."
            elif found.get("unsure"):
                lead = "Không sao, chưa rõ hết cũng được. " + lead
        conv["pending_question"] = None
        conv.pop("complaint_question", None)
        held["filled"] = [list(item) for item in filled]

    question = next_question(conv, subject)
    if question:
        return f"{lead}\n\n{question}", subject, held.get("filled", [])
    return lead + "\n\n" + wrap_up(conv, subject), subject, []


_STUCK = re.compile(
    r"(?:^|\n)(?:Đã ghi: “|Mình đã ghi thêm)|^Mình đã ghi: (?!bạn \d)|^Mình ghi nhận thêm về |^Mình đã ghi ý này|"
    r"^Phần .{1,60} mình đã ghi rồi|Mình chưa hiểu rõ ý bạn|^Mình nghe đây\. Hôm nay bạn thấy trong người|"
    r"^Ừ, mình nghe đây\. Bạn cứ kể tiếp|^Mình nghe bạn nói đang buồn ngủ|^Khó tả cũng được\. Bạn cứ bắt đầu|"
    r"^Mình vẫn ghi nhận [^\n]{1,90}\. Bạn (?:có thể|cứ) kể thêm nếu có thay đổi|^Mình đã ghi nguyên lời bạn")
_HABIT_TOLD = re.compile(r"\b(?:hut thuoc|thuoc la|uong (?:ruou|bia|ca phe|tra sua|nuoc ngot|nuoc da)|di nhau|hay nhau|ca phe|tra sua|"
                         r"thuc khuya|an (?:cay|man|chua|do song|hai san)|bo bua|nhin an|xa bong|my pham|sua tam)\b")
# A time answer has a time in it: "ở hai cánh tay" must never be filed as when something started.
_TIMEISH = re.compile(r"\d|\b(?:so|hom|bua|ngay|tuan|thang|nam|sang|chieu|toi|dem|hoi|tu|lau|moi|nay|gio|tieng|phut|giay|may|vai|khi|"
                      r"luc|dot|suot|hoai|lien tuc|thinh thoang)\b")
_BEHAVES = re.compile(r"\b(?:khi|luc|moi lan|nam|ngoi|dung day|cui|gai|leo|van dong|an vao|uong vao|do hon|nang hon|tang|giam|"
                      r"ban dem|ve dem|buoi sang|la (?:dau|ngua|met|kho|chong|buon)|thi (?:dau|do|het))\b")
# "Không nhớ từ khi nào" names no time; "không rõ, chắc hai hôm nay" does.
_SOME_TIME = re.compile(r"\d|\b(?:mot|hai|ba|bon|nam|sau|bay|may|vai) (?:bua|ngay|hom|tuan|thang|nam|tieng|gio)\b|"
                        r"\blau (?:lau|roi|lam|nay)\b|\b(?:hom qua|hom kia|sang nay|toi qua|chieu qua|dem qua|tuan truoc|thang truoc)\b")
# "Vài giây là hết" says how long one spell lasts, not when the illness began.
_BRIEF = re.compile(r"\b(?:\d+|vai|may|mot|hai|nua) (?:giay|phut|tieng|gio)\b.{0,14}\b(?:het|khoi|bien mat|roi thoi)\b")
_DETAIL = {"location", "onset", "episode", "quality", "trigger", "severity"}
_CHAT = {"thanks", "filler", "go_on", "fed_up"}


def _held_data(conv):
    """What has been understood so far; free notes kept word for word do not count."""
    return ({code: {key: value for key, value in fact.items() if key != "turn"} for code, fact in conv.get("facts", {}).items()},
            [(row.get("state"), {key: value for key, value in row.get("details", {}).items() if key != "more"})
             for row in conv.get("complaints", ())],
            {key: value for key, value in conv.get("profile", {}).items() if key != "duration"})  # a time tied to no sign


# Replies that ask the person to make something clear, or that check on their safety, are never talked over.
_HOLD = re.compile(r"Ý bạn là|Mình muốn chắc|chưa gắn|làm đau bản thân không|tự làm hại|Bước tiếp theo")
_ECHO_AFTER = re.compile(r"\n+Đã ghi: “[\s\S]*$")


def _asked_before_comfort(conv):
    """Where it hurts or what it is like, still open when only a word of comfort came after the question.

    A time ("mới bị đây") is not taken up again: after a talk about feelings it could mean either.
    """
    mood = conv.get("mood")
    replies = [row["content"] for row in conv.get("messages", ()) if row.get("role") != "user"]
    if mood and mood["turn"] >= conv["turn_count"] - 1 and len(replies) > 1 and asked_slot(replies[-1]) in {None, "worry"}:
        earlier = asked_slot(replies[-2])
        return earlier if earlier in {"location", "quality"} else None
    return None


def rescue(message, reply, before, conv, codes, *, model=False):
    """(reply, subject, filled) to use instead of a stuck answer; conv is then replaced by the state it belongs to."""
    previous = last_reply(before)
    asks_why = _WHY.fullmatch(re.sub(r"[^a-z ]+", "", fold_text(message)).strip()) and "chưa có nguồn" in reply
    if not (_HOLD.search(reply) or conv.get("risk_check") or codes) and (_STUCK.search(reply.strip()) or asks_why) \
            and ("?" not in message or _WHY.fullmatch(re.sub(r"[^a-z ]+", "", fold_text(message)).strip())) \
            and len(message.split()) <= 12:
        work = copy.deepcopy(before)
        work["turn_count"] = conv["turn_count"]
        if told := _plain_turn(message, work):
            conv["notes"] = work.get("notes", conv.get("notes", []))
            if "complaints" in before:  # a question or a plan is not one more detail of the complaint
                conv["complaints"] = work["complaints"]
            return told, None, []
    # "Từ nãy" to a question about something else still says when it began.
    if reply.startswith("Mình chưa gắn câu này") and re.fullmatch(r"(?:tu (?:hoi )?|moi (?:hoi )?)?nay(?: gio)?(?: (?:a|do|ne))*",
                                                                 re.sub(r"[^a-z ]+", "", fold_text(message)).strip()) \
            and "nãy" in unicodedata.normalize("NFC", message).lower():
        work = copy.deepcopy(before)
        work["turn_count"] = conv["turn_count"]
        subject = topic(work)
        if subject and subject[0] != "mood" and record(work, subject, "onset", tidy(message, keep_start=True)):
            lead = f"Mình ghi là {_label(work, subject)} có {tidy(message, keep_start=True)}."
            question = next_question(work, subject)
            for key in ("facts", "complaints", "followup", "pending_question", "complaint_question"):
                if key in work:
                    conv[key] = work[key]
            return (f"{lead}\n\n{question}" if question else lead), subject, [("onset", message)]
    if reply.startswith(("Mình chưa gắn câu này", "Đã ghi: “")) and (told := detail_duration(message)):
        subject = topic(before)
        held = before.get("facts", {}).get(subject[1], {}).get("duration") if subject and subject[0] == "symptom" else None
        # "Có bầu 7 tuần" tells how far the pregnancy is, not when the complaint began.
        if held and held.lower() != told.lower() and not re.search(r"\b(?:bau|thai|tuoi)\b", fold_text(message)):
            label = _label(before, subject)
            return (f"Lúc nãy bạn kể {label} {held}, giờ là “{tidy(message, keep_start=True)}”. Mốc nào đúng vậy bạn? "
                    "Bạn nói lại giúp mình để ghi cho chính xác."), None, []
    # A "vâng" must not make the whole first assessment come out again.
    if "**Nhận định hiện tại:**" in reply and "**Nhận định hiện tại:**" in "".join(
            row["content"] for row in before.get("messages", ()) if row.get("role") != "user") \
            and _AGREED.fullmatch(re.sub(r"[^a-z ]+", "", fold_text(message)).strip()):
        return "Dạ, mình đã ghi. Có gì thay đổi hay muốn hỏi thêm, bạn cứ nhắn mình nhé.", None, []
    if _HOLD.search(reply) or _HOLD.search(previous):
        return None
    if (kept := _ECHO_AFTER.sub("", reply)) != reply and len(kept) > 60:
        return kept, None, []  # the answer before the echo was a real one: only the echo goes
    found = read(message)
    subject = topic(before)
    # A habit at bedtime deserves its own answer, not the general "how long has this been going on".
    habit = subject and subject[0] == "symptom" and _kind(before, subject) == "sleep" and _habit(fold_text(message))
    # After a detour the earlier question is on hold: a later "mới bị đây" is not filed as its answer.
    resumed = _asked_before_comfort(before) in found.keys()
    if not resumed and found.keys() & _DETAIL and (before.get("question_context") or {}).get("status") == "paused" \
            and asked_slot(previous) in {None, "worry", "more", "presence"} and not (before.get("followup") or {}).get("waiting"):
        return None
    # "Hết rồi" to "còn gì khác không?" means nothing more to tell, not that the sickness is over.
    closing = "nothing" in found and asked_slot(last_reply(before)) == "more"
    if not closing and _held_data(before) != _held_data(conv):
        return None  # the pipeline understood something: its answer stands
    stuck = closing or bool(_STUCK.search(reply.strip())) \
        or _about_other(before, previous) and reply.startswith("Mình nghe đây")
    answers = asked_slot(last_reply(before)) in found.keys() & _DETAIL and "unsure" not in found
    chat = bool(found.keys() & _CHAT)
    if not (stuck or answers or chat or habit):
        return None
    work = copy.deepcopy(before)
    taken = take(message, work, codes, model=model, stuck=stuck)
    if not taken or not (stuck or chat or habit or taken[2]):
        return None
    for key in ("facts", "confirmed_symptoms", "denied_symptoms", "resolved_symptoms", "unknown_symptoms", "complaints",
                "profile", "notes", "followup", "pending_question", "pending_paused", "complaint_question", "mood"):
        if key in work:
            conv[key] = work[key]
        else:
            conv.pop(key, None)
    return taken


_MORE_TAIL = "Bạn còn khó chịu nào khác không, hay muốn mình tóm tắt lại để mang đi khám?"
# A time filed, and nothing asked next.
_NOTED = re.compile(r"Mình ghi nhận (?:[^\n?]{1,120} bắt đầu: [^\n?]+|mốc thời gian bạn kể là “[^\n?”]+”)\.")
# "Ho thì đỡ rồi": the good news, then the dead line that the sign is still on file.
_STILL_ON_FILE = re.compile(r"(.+?)\s+Mình vẫn ghi nhận [^\n]{1,90}\. Bạn có thể kể thêm nếu có thay đổi\.", re.S)
_BARE = re.compile(r"^Mình ghi nhận câu trả lời của bạn: [^\n]+\.$")


_WEIGHS_ON = re.compile(r"(?i)\b(?:ăn|chán ăn|ngủ|mệt|uể oải|ngon miệng)\b")
_WEIGHED_DOWN = {"loss_of_appetite", "fatigue", "restlessness"}


def _soften(conv, reply):
    """Losing appetite or sleep right after something upsetting is met as part of that talk, not as a new case."""
    mood = conv.get("mood")
    if not mood or conv["turn_count"] - mood["turn"] > 4 or "**Gọi 115" not in reply:
        return reply
    present = {code: fact for code, fact in conv["facts"].items() if fact["state"] == "present"}
    new = [code for code, fact in present.items() if fact.get("turn") == conv["turn_count"]]
    added = [row for row in conv.get("complaints", ()) if row.get("turn") == conv["turn_count"] and row["state"] == "present"]
    if mood["turn"] >= conv["turn_count"] or set(present) - _WEIGHED_DOWN:
        return reply  # said together with the upset, or there is more to it than that
    if len(added) == 1 and not present and _WEIGHS_ON.match(added[0]["text"]):
        what = added[0]["text"]
    elif len(new) == 1 and not added:
        what = SYMPTOM_DISPLAY[new[0]].lower()
    else:
        return reply
    care = ("Bạn ráng ăn chút gì nhẹ, uống đủ nước và đừng ép mình quá." if re.search(r"(?i)\băn\b|ngon miệng", what)
            else "Tối nay bạn thử cho mình nghỉ sớm một chút, đừng ép mình quá.")
    question = next((line for line in reply.split("\n\n") if line.endswith("?")), "")
    return "\n\n".join(filter(None, [
        f"Trong lòng đang nặng thì **{what}** cũng dễ hiểu thôi, mình ghi lại rồi. {care}",
        question,
        "Nếu chuyện này kéo dài quá hai tuần, bạn sụt cân hay thấy không gượng dậy nổi thì nên đi khám; còn nếu có lúc nghĩ "
        "tới chuyện làm đau bản thân, hãy gọi 115 hoặc nói ngay với người thân nhé."]))


_NAMED_PLACE = re.compile(r"(?i)\b(?:thắt lưng|lưng (?:dưới|trên|giữa)|bụng (?:dưới|trên)|(?:bên|phía) (?:trái|phải)|hai bên(?: thái dương)?|"
                          r"(?:trên|dưới|quanh) rốn|thái dương|sau gáy|vùng trán|cả đầu)\b")


def harvest(message, conv):
    """Where it hurts and what makes it worse, told in the very first sentence, are not asked again."""
    if brief := _BRIEF.search(fold_text(message)):
        for fact in conv["facts"].values():
            if fact.get("duration") and brief[0] in fold_text(fact["duration"]):
                fact["episode_duration"] = fact.pop("duration")
    new = [code for code, fact in conv["facts"].items()
           if fact["state"] == "present" and fact.get("turn") == conv["turn_count"] and code in _PART_WORDS]
    if len(new) != 1:
        return
    code, fact = new[0], conv["facts"][new[0]]
    for clause in re.split(r"\s*[,;.]\s*", message):
        if (place := _NAMED_PLACE.search(clause)) and not fact.get("location"):
            store_slots(fact, {"location": (place[0].lower(), place[0])}, conv["turn_count"])
        if re.search(r"\b(?:khi|luc|moi khi|moi lan)\b.*\b(?:dau hon|nang hon|tang|do|bot|bi|nhoi)\b|"
                     r"\b(?:dau hon|nang hon|do hon) (?:khi|luc)\b", fold_text(clause)) and not fact.get("circumstance"):
            store_slots(fact, {"circumstance": (clause.strip(), clause)}, conv["turn_count"])


_LIST_ONLY = re.compile(r"(?:Đã ghi: (?!“)[^\n]+?(?:\n\n|\. ))?Mình ghi nhận \*{0,2}[^\n?]{1,80}?\*{0,2}\.(?: từ [^\n.]+)?")
_HEAT = re.compile(r"(?i)\b(3[5-9]|4[0-2])(?:[.,](\d))? ?độ(?: (rưỡi))?")
_AGAIN = "Thông tin này đã nằm trong tóm tắt để bạn đưa bác sĩ xem."


def carry_on(conv, reply, message=""):
    """Small additions that keep a reply part of the same conversation."""
    reply = _soften(conv, reply)
    subject = topic(conv)
    # The advice for the visit is given once; after that only what was just added is said.
    if _AGAIN in reply and any(_AGAIN in row["content"] for row in conv.get("messages", ()) if row.get("role") != "user"):
        return reply.split("\n\n" + _AGAIN)[0] + "\n\nCòn gì nữa bạn cứ kể, hoặc bảo mình tóm tắt lại."
    if (heat := _HEAT.search(message)) and reply.startswith("Mình vẫn ghi nhận"):
        value = heat[1] + (f",{heat[2]}" if heat[2] else ",5" if heat[3] else "")
        reply = f"Mình ghi nhận nhiệt độ bạn đo được: {value}°C."
        question = next_question(conv, subject) if subject and subject[0] != "mood" else None
        return f"{reply}\n\n{question}" if question else reply
    if _LIST_ONLY.fullmatch(reply.strip()) and reply.startswith("Đã ghi") and subject and subject[0] != "mood" \
            and (question := next_question(conv, subject)):
        return reply.split("Mình ghi nhận")[0].strip() + "\n\n" + question
    # "Còn khó chịu nào khác không?" waits until what was just told has been asked about.
    if reply.endswith(_MORE_TAIL) and (subject := topic(conv)) and subject[0] != "mood" \
            and (question := next_question(conv, subject)):
        return reply[:-len(_MORE_TAIL)].rstrip() + "\n\n" + question
    if reply.startswith("**Tóm tắt dữ kiện") and "khám" in fold_text(message).replace("kham", "khám"):
        subject = topic(conv)
        if subject and subject[0] != "mood":
            row = _care_row(conv, subject)
            return (f"{reply}\n\nKhi đi khám, bạn có thể đến {row['specialty']} và nói thêm: {row['note']}. "
                    "Bấm “Tải tóm tắt phiên” để mang theo bản này.")
    if (kept := _STILL_ON_FILE.fullmatch(reply.strip())) and "115" not in reply:
        subject = topic(conv)
        question = next_question(conv, subject) if subject and subject[0] != "mood" else None
        told = f"{kept[1]} Nếu nó còn kéo dài hay nặng lại thì bạn nói mình nhé."
        return f"{told}\n\n{question}" if question else told
    plain = _NOTED.fullmatch(reply.strip()) and "115" not in reply
    if not (_BARE.match(reply.strip()) or plain):
        return reply
    subject = topic(conv)
    if not subject or subject[0] == "mood":
        return reply
    question = next_question(conv, subject)
    if plain:
        return f"{reply}\n\n{question}" if question else reply
    return f"{reply}\n\n{question}" if question else reply + "\n\n" + wrap_up(conv, subject)
