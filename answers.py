"""Trả lời câu hỏi trong phạm vi triệu chứng bằng tri thức đã có nguồn (knowledge_base/self_care.json).

Chạy tại máy, không gọi model, không chẩn đoán, không nêu thuốc hay liều. Chủ đề lấy từ câu hỏi; câu hỏi cụt
("chườm nóng được không") thì lấy từ điều người dùng đang kể. Không có nguồn cho đúng ý thì nói là không có.
"""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from nlp import extract_symptoms_with_context, fold_text

_PATH = Path(__file__).with_name("knowledge_base") / "self_care.json"


@lru_cache(maxsize=1)
def knowledge():
    return json.loads(_PATH.read_text("utf-8"))


# Loại câu hỏi, xét trên chữ đã bỏ dấu. Hỏi thuốc để cho phần dược sĩ xử lý.
_KINDS = (
    ("contagious", r"\b(?:co lay|lay (?:cho|sang|qua|khong|hong|ko)\b|bi lay (?:khong|hong|ko)|truyen nhiem)"),
    ("duration", r"\b(?:may (?:bua|hom|ngay|tuan) (?:nua )?(?:thi |moi |la )?(?:het|khoi|do)|(?:co |bao lau |khi nao )?tu (?:het|khoi)(?: duoc)? (?:khong|hong|ko)|bao lau (?:thi |moi |la )?(?:het|khoi|do)|may ngay (?:thi |moi )?(?:het|khoi|do)|"
                 r"(?:khi|bao) (?:nao|gio) (?:thi |moi )?(?:het|khoi))\b"),
    ("prevent", r"\b(?:phong (?:ngua|tranh|benh(?! vien)|no|the nao|sao|bang cach)|(?:cach|lam sao(?: de)?) (?:phong|ngua|tranh)\b(?! kham))"),
    ("signs", r"\b(?:dau hieu|trieu chung|bieu hien)\b.{0,40}\b(?:gi|nao|ra sao|the nao)\b"),
    ("when", r"\b(?:chung nao (?:thi )?(?:moi |can |nen |phai )*(?:di )?(?:kham|vien|benh vien|bac si|nguy hiem)|bao lau (?:thi |moi |nen |phai |can )*(?:di )?(?:kham|vien|bac si)|(?:co )?dang (?:lo|ngai) (?:khong|hong|ko)|khi nao (?:thi )?(?:can |nen |phai )?(?:di )?(?:kham|vien|nhap vien|bac si|cap cuu)|"
             r"may do (?:thi |la |moi )?(?:phai |nen |can )?(?:di|nguy|goi|nhap|kham)|nguy hiem (?:khong|hong|ko)|"
             r"co (?:sao|nang|nguy hiem) (?:khong|hong|ko)|(?:co )?(?:can|nen|phai) (?:di )?(?:kham|vien|nhap vien|(?:di|gap) bac si) "
             r"(?:khong|hong|ko))\b"),
    ("care", r"\b(?:(?:an|uong|chuom|tam|suc|ngam|dap|xong|boi|tap|ngu|mac|dung)\b.{0,30}\b(?:duoc|dc) (?:khong|hong|ko|k)\b|"
             r"(?:co )?nen (?:an|uong|kieng|chuom|tam|suc|dap|nghi|lam)\b|kieng (?:gi|an gi|khem)|nen kieng|"
             r"cham soc (?:sao|the nao|nhu the nao)|(?:lam (?:sao|gi|the nao)|cach nao) (?:de |cho )?(?:do|bot|het|giam|khoi|dot|mau)|"
             r"meo (?:gi|nao)|cach (?:gi|nao) (?:de |cho )?(?:do|bot|het|giam|khoi|chua|tri)\b|(?:boi|suc) gi\b|(?:cho|de) (?:mau|nhanh) (?:lanh|khoi|het|do)\b|tap (?:gi|the nao|dong tac|bai)\b|(?:nam|ngoi|ngu|an|uong) (?:sao|the nao|kieu gi) (?:cho|de)\b|chuom \w+ hay (?:la )?(?:chuom )?\w+|an gi (?:cho|thi|duoc|de)|lam gi (?:bay gio|de do)|phai lam sao|(?:lam (?:sao|the nao)|cach nao) (?:de |cho )?(?:ngu|an) (?:duoc|ngon)|(?:thi|la) lam (?:sao|the nao))\b"),
)
_MEDICINE = re.compile(r"\b(?:thuoc(?! la)|lieu|\d+ vien|may vien|vien thuoc|mg|uong gi|chich|tiem|paracetamol|panadol|efferalgan|"
                       r"hapacol|ibuprofen|aspirin|decolgen|tiffy|berberin|oresol|amox\w*|khang sinh)\b")  # "viện" also folds to "vien"
# Câu có dấu hiệu nặng không được coi là câu hỏi kiến thức: để cổng an toàn và luật xử lý.
_SERIOUS = re.compile(r"\b(?:kho tho|dau nguc|tuc nguc|co giat|ngat|bat tinh|chay mau|ra mau|lo mo|li bi|tim tai|tu tu|"
                      r"tu sat|meo mieng|liet|du doi|uong nham|ran can)\b")
_OWN_REPORT = re.compile(r"\b(?:toi|tui|minh|em|con|chau|be)(?: \w+){0,2}? (?:bi|dang bi|mac|thay (?:dau|met|nhuc))\b")
_CHILD = re.compile(r"(?i)\b(?:con (?:tôi|tui|mình|em)|bé|cháu|trẻ|em bé|sắp nhỏ)\b")
# Việc cụ thể được hỏi tới; nguồn không nhắc thì phải nói rõ.
_ITEMS = ("chườm", "tắm", "nước đá", "đá lạnh", "sữa", "trứng", "gừng", "mật ong", "cà phê", "rượu", "bia", "tập",
          "râu ngô", "râu bắp", "máy lạnh", "quạt", "xông", "cạo gió", "lá", "dầu gió", "muối")
# Những chủ đề là tên bệnh: suy từ triệu chứng đang kể thì phải nói đó mới là giả định.
_CONDITIONS = {"gout", "shingles", "common_cold", "flu", "uti", "hives", "conjunctivitis", "dengue", "hfmd", "eczema"}

def kind_of(message):
    said = fold_text(message)
    if _MEDICINE.search(said):
        return None
    for kind, pattern in _KINDS:
        if re.search(pattern, said):
            # "Lấy" cũng thành "lay" khi bỏ dấu.
            if kind == "contagious" and not message.isascii() and not re.search(r"(?i)lây|truyền nhiễm", message):
                continue
            return kind
    # Causes are answered only for topics whose page lists them.
    if _CAUSE.search(said) and any(card.get("causes") for card in _named(message)):
        return "cause"
    return None


_CAUSE = re.compile(r"\b(?:thieu (?:chat )?gi|tai sao|vi sao|nguyen nhan|la do (?:dau|gi|cai gi))\b")


# "Giờ tôi phải làm sao" đã có lời khuyên theo hồ sơ; không chuyển nó sang tra cứu.
_ADVICE = re.compile(r"\b(?:lam gi (?:bay gio|gio)|phai lam sao|nen lam gi)\b")


def pure(message):
    """True when the sentence only asks, so nothing in it may be written down as the user's own symptom."""
    said = fold_text(message)
    kind = kind_of(message)
    if _SUPPOSED.search(said.strip()):
        return False  # "giả sử tui bị ho…" keeps the wording that says nothing is being recorded
    if kind == "signs" and not _named(message):
        return False  # "tui còn triệu chứng gì" asks about this session, not about a disease
    if not kind or _OWN_REPORT.search(said) or _SERIOUS.search(said) or _ADVICE.search(said):
        return False
    return not _reports(message, kind)


# Words that place a complaint in the speaker's own days.
_STORY = re.compile(r"\b(?:toi(?! da)|tui|minh|em|chau|may (?:bua|hom|ngay|nay|tuan)|\d+ (?:bua|hom|ngay|tuan|thang|gio|tieng)|"
                    r"tu (?:hom|sang|trua|chieu|toi|dem)|(?:sang|toi|qua|nay) gio|qua troi|qua chung|nhieu|hoai|suot)\b")


def _reports(message, kind):
    """True when the sentence also tells of a symptom. Writing one down too many beats losing what a person said."""
    rest = message
    for card in knowledge()["cards"]:
        if card["id"] in _CONDITIONS:  # a disease's name is the topic: "sốt xuất huyết" is not a report of fever
            for alias in card["aliases"]:
                rest = re.sub(rf"(?i)(?<!\w){re.escape(alias)}(?!\w)", " ", rest)
    found = extract_symptoms_with_context(rest)
    codes = set(found.get("confirmed", ())) | set(found.get("denied", ()))
    if not codes:
        return False
    return (len(codes) > 1 or kind == "danger" or bool(_STORY.search(fold_text(rest)))
            or bool(re.search(r"(?i)\b(?:quá|lắm)\b", unicodedata.normalize("NFC", rest))))


def _named(text):
    """Cards whose topic the words name, most specific first."""
    accented = not text.isascii()
    said = unicodedata.normalize("NFC", text).lower() if accented else fold_text(text)
    found = []
    for card in knowledge()["cards"]:
        for alias in card["aliases"]:
            words = alias if accented else fold_text(alias)
            if re.search(rf"(?<!\w){re.escape(words)}(?!\w)", said):
                found.append(card)
                break
    return found


def topic_of(message, conv=None):
    """(card, how): how is "asked" when the question names it, "context" when the conversation does."""
    conv = conv or {}
    cards = {card["id"]: card for card in knowledge()["cards"]}
    earlier = [row["content"] for row in conv.get("messages", ()) if row.get("role") == "user"]
    earlier = [text for text in earlier if text != message][-4:]
    child = bool(_CHILD.search(message)) or any(_CHILD.search(text) for text in earlier[-2:])
    complaints = [row["text"] for row in conv.get("complaints", ()) if row.get("state") in {"present", "unsure"}]
    for how, texts in (("asked", [message]), ("context", complaints[::-1] + earlier[::-1])):
        for text in texts:
            found = _named(text)
            if how == "context":  # "không sốt" names fever only to rule it out
                states = {code: fact.get("state") for code, fact in conv.get("facts", {}).items()}
                found = [c for c in found if not any(states.get(code) == "absent" for code in c["codes"])
                         or any(states.get(code) == "present" for code in c["codes"])]
            if found:
                card = found[0]
                return (cards["fever_child"] if card["id"] == "fever_adult" and child else card), how
    facts = sorted(conv.get("facts", {}).items(), key=lambda item: -item[1].get("turn", 0))
    for code, fact in facts:
        if fact.get("state") == "present":
            for card in knowledge()["cards"]:
                # One shared sign is not enough to bring up a disease: "ngứa" alone is not mề đay (L-328).
                if card["id"] in _CONDITIONS and sum(
                        conv["facts"].get(other, {}).get("state") == "present" for other in card["codes"]) < min(2, len(card["codes"])):
                    continue
                if code in card["codes"]:
                    return (cards["fever_child"] if card["id"] == "fever_adult" and child else card), "context"
    return None, None


def _list(items):
    return "; ".join(items)


_SUPPOSED = re.compile(r"^(?:vay |the )?(?:gia su|gia nhu|vi du|neu)\b")


def possible(codes):
    """A sourced direction when two recorded signs are both on one condition's page. Never a diagnosis."""
    for card in knowledge()["cards"]:
        if card["id"] in _CONDITIONS and len(card["codes"]) > 1 and set(card["codes"]) <= set(codes):
            lines = [f"Các dấu hiệu bạn kể cùng nằm trong nhóm mà trang NHS mô tả cho **{card['title'].lower()}**. "
                     "Đây là một hướng để hỏi bác sĩ, chưa phải chẩn đoán: nhiều nguyên nhân khác cũng gây ra như vậy."]
            if card.get("signs"):
                lines.append("Tình trạng này còn có thể kèm: " + _list(card["signs"]) + ".")
            if card.get("doctor"):
                lines.append("Nên đi khám khi: " + _list(card["doctor"][:3]) + ".")
            lines.append(f"[NHS]({card['url']}) · {knowledge()['label']}")
            return "\n\n".join(lines)
    return None


def reply(message, conv=None):
    """The sourced answer to a question, or None when this is not a question we can place."""
    kind = kind_of(message)
    if not kind or _SUPPOSED.search(fold_text(message).strip()):
        return None
    card, how = topic_of(message, conv)
    if card is None or kind == "signs" and how != "asked":
        return None
    title = card["title"].lower()
    lines = []
    if how == "context" and card["id"] in _CONDITIONS:
        lines.append(f"Qua lời kể mình không xác định được bạn bị bệnh gì; nếu là {title} thì:")
    urgent = card.get("emergency") or []
    doctor = card.get("doctor") or []
    if kind == "care":
        asked = unicodedata.normalize("NFC", message).lower()
        body = " ".join(card.get("do", []) + card.get("dont", []))
        item = next((word for word in _ITEMS if re.search(rf"(?<!\w){word}(?!\w)", asked)), None)
        if item and item not in body:
            lines.append(f"Nguồn mình đối chiếu không nói riêng về “{item}”. Những điều nguồn có nêu cho {title}:")
        else:
            lines.append(f"**Chăm sóc khi {title}:**")
        if card.get("do"):
            lines.append("Nên: " + _list(card["do"]) + ".")
        if card.get("dont"):
            lines.append("Cần tránh: " + _list(card["dont"]) + ".")
        if doctor:
            lines.append("Nên đi khám khi: " + _list(doctor[:3]) + ".")
    elif kind == "prevent":
        if not (card.get("prevent") or card.get("contagious")):
            return None
        lines.append(card.get("prevent") or card["contagious"])
        urgent = []
    elif kind == "duration":
        lines.append(card.get("duration") or f"Nguồn mình đối chiếu không nêu bao lâu thì khỏi {title}.")
        if doctor:
            lines.append("Đừng chờ thêm, nên đi khám khi: " + _list(doctor[:3]) + ".")
    elif kind == "cause":
        lines.append(card["causes"])
        if doctor:
            lines.append("Nên đi khám khi: " + _list(doctor[:3]) + ".")
        urgent = []
    elif kind == "contagious":
        lines.append(card.get("contagious") or f"Nguồn mình đối chiếu không nói {title} có lây hay không; trong lúc chưa được "
                     "khám thì rửa tay thường xuyên, không dùng chung khăn, gối, ly, và hỏi bác sĩ khi đi khám.")
    elif kind == "signs":
        signs = card.get("signs")
        lines.append(f"**{card['title']}** thường có: " + _list(signs) + "." if signs
                     else f"Nguồn mình đối chiếu không liệt kê dấu hiệu của {title}.")
        if card.get("note"):
            lines.append(card["note"])
    else:
        lines.append(f"**{card['title']}**, nên đi khám khi: " + _list(doctor) + "." if doctor
                     else f"Với {title}, nếu nặng lên hoặc làm bạn lo thì nên đi khám.")
    if urgent:
        lines.append("**Gọi 115 hoặc đến cấp cứu ngay** nếu: " + _list(urgent) + ".")
    lines.append(f"[NHS]({card['url']}) · {knowledge()['label']}")
    return "\n\n".join(lines)
