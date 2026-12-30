"""A small local classifier that notices emergencies said in words the rules do not know.

It never declares one. When the rules are silent and it is suspicious, the app asks about that situation and says what to do
if it is so. Trained at start-up (under a second) from data/emergency_sentences.jsonl: synthetic sentences only, so how it
does on real users is unknown. Measure with scripts/measure_danger_model.py. PENDING_CLINICAL_REVIEW.
"""
import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SENTENCES = ROOT / "data" / "emergency_sentences.jsonl"
MOOD_RISK = ROOT / "data" / "mood_risk_sentences.jsonl"  # synthetic: despair, voices or persecution, and talk that only sounds like it
EVERYDAY = ROOT / "data" / "everyday_sentences.jsonl"  # quarrels, chores, small aches: never an emergency
# 29/12/2026: lowered from 0.71 because a missed emergency costs more than an extra question. Chosen on batch 4 and the
# scripted conversations (no extra questions there), before batch 5 was scored.
# 30/12/2026: 0.5 once everyday talk was added to the sentences it learns as harmless, and only when the second step is at
# least this sure which situation it is. Five-fold check: 96.2% of emergencies still asked about (96.5% before), and out of
# 25 everyday sentences never learned, 2 asked about instead of 6. See artifacts/phase_17/do_nghi_ngo_2.py.
THRESHOLD = 0.5
SURE_WHICH = 0.1
MOOD_THRESHOLD = 0.5  # five-fold check in artifacts/phase_17/do_tam_trang_3.py
SURE_ALONE = 0.2  # below this, a second reader has to see something bodily in the sentence too: 95.7%, and 0 of the 25


# "Cúi xuống là nhói" (a sore back) is not meningitis: some situations need their own words in the sentence.
_NEEDS_WORDS = {"T05": r"\b(?:ngat|xiu|bat tinh|bat dong|phan ung|phan hoi|lay|goi|tinh|guc|nga|te)\b", "T12": r"\b(?:sot|nong|co|gay|sang|dau dau|nhuc dau)\b",
                "T14": r"\b(?:dap (?!nhanh|manh|loan)|va (?:dau|vao|trung)|dung (?:dau|trung)|te|nga|truot|danh|chan thuong)", "S03": r"\b(?:noi (?:kho|do|ngong|lap|khong|nham)|do luoi|cung luoi|mieng|khong hieu)\b",
                "T04": r"\b(?:tim|xam|tai|nhot|bech|xanh|den|thui|bam|sam|chuyen mau|doi mau)\b", "T24": r"\b(?:duong|doi|run|xiu|ngat|lu|lo mo|va mo hoi|insulin|met)\b",
                # Taking too much says how much, that it was a mistake or meant, or what it did: "đang uống thuốc huyết áp" says none.
                "T31": r"\b(?:qua|lieu|nhieu|nham|lo|du|vi|vien|voc|nam|dong|het|sach|ca|noc|gap doi|mot luc|tu tu|tu sat|chet|thuoc ngu|"
                       r"li bi|lo mo|lu du|non|oi|choang|chong mat|ngat|xiu)\b",
                "T30": r"\b(?:hoa chat|thuoc (?:diet|tru|sau|ray|tay|chuot|xit)|xang|dau (?:hoa|lua|hoi)|chat tay|nuoc (?:tay|lau|rua|javel|thong)|a ?xit|ruou|nham|lon|phai)\b",
                "T41": r"\b(?:nang|nong (?:hung|buc|ran|nhu)|troi nong|lo mo|lu lan|xiu|ngat|lao dao|choang)\b",
                "T06": r"\b(?:moi|luoi|hong|mat|mieng|tho|nuot)\b",
                "T26": r"\b(?:dau|oi|non|mau|choang|lu du|bung)\b",
                "S01": r"\b(?:meo|xe|lech|liet|mieng cuoi|xech)\b",
                "T15": r"\b(?:dap|va|te|nga|truot|danh|dung|chan thuong|tai nan)\b",
                "T45": r"\b(?:bap|bong chan|cang|dui|(?:mot |1 )?ben chan|chan (?:trai|phai))\b",
                "S04": r"\b(?:mat|nhin|thi luc|mu|toi (?:sam|om|den|thui)|mo (?:mat|di|han|tit)|(?:khong|hong|chang|ko) thay)\b",
                # A warning about one organ needs that organ: "đau bên trái" alone says nothing about a testicle.
                "T22": r"\b(?:tinh hoan|hon|dai|biu|trung|ha bo|sinh duc|cho kin|vung kin|cau nho|chim|cua quy|duong vat)\b",
                "T43": r"\b(?:bung|bao tu|da day|ron|ruot|hong)\b", "T46": r"\b(?:bung|ruot thua|ron|hong)\b",
                "T48": r"\b(?:tho|hut hoi|ngop|nguc)\b"}


# The same words with their accents, for a sentence typed with accents: "mới sinh" is not "môi" turning blue.
_NEEDS_ACCENTED = {"T04": r"\b(?:tím|xám|tái|nhợt|bệch|xanh|đen|thui|thâm|bầm|sẫm|sậm|chuyển màu|đổi màu)\b",
                   "T24": r"\b(?:đường|đói|run|xỉu|ngất|lú|lơ mơ|vã mồ hôi|insulin|mệt)\b",
                   "T06": r"\b(?:môi|lưỡi|họng|cổ|mặt|miệng|thở|nuốt)\b",  # "hông" is a hip, not a throat
                   "T22": r"\b(?:tinh hoàn|hòn|dái|bìu|trứng|hạ bộ|sinh dục|chỗ kín|vùng kín|cậu nhỏ|chim|của quý|dương vật)\b",
                   "S04": r"\b(?:mắt|nhìn|thị lực|mù|tối (?:sầm|om|đen|thui)|mờ (?:mắt|đi|hẳn|tịt)|(?:không|hổng|chẳng) thấy)\b"}


# "Đau vai, giơ tay không nổi" is explained by the pain; a stroke weakens a limb without that. Anything sudden or weak
# in the same sentence still gets the question (L-330).
_SORE_JOINT = re.compile(r"\b(?:dau|nhuc|bong gan|trat)\b.{0,12}\b(?:vai|khuyu|cui cho|co tay|khop|goi|hang|co chan|ban tay|ngon)\b|"
                         r"\b(?:vai|khuyu|cui cho|co tay|khop|goi|hang|co chan|ban tay|ngon)\b.{0,12}\b(?:dau|nhuc)\b")
_SUDDEN_WEAK = re.compile(r"\b(?:tu nhien|dot nhien|dot ngot|bong dung|bong nhien|tu dung|yeu|liet|meo|noi (?:do|kho|ngong)|"
                          r"mot ben nguoi|nua nguoi|mat cam giac)\b|\btê\b|\bte (?:ran|bi|tay|chan|liet)\b")


_BARE_ASK = re.compile(r"(?:(?:vay|gio|the|roi) )*(?:(?:toi|tui|minh|em) )?(?:(?:phai|nen|can) )?(?:lam sao|lam gi|the nao|sao)"
                       r"(?: (?:bay gio|gio|day|ha|ta|vay))*[ ?.!]*")


def enabled():
    return os.getenv("YAI_DANGER_MODEL", "true").lower() != "false"


def _build():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline, make_union

    from nlp import fold_text

    return make_pipeline(make_union(
        TfidfVectorizer(preprocessor=fold_text, analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
        TfidfVectorizer(preprocessor=fold_text, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        LogisticRegression(C=16.0, max_iter=3000, class_weight="balanced"))


@lru_cache(maxsize=1)
def models():
    """(is it an emergency, which situation), or None when the data or scikit-learn is unavailable."""
    try:
        rows = [json.loads(line) for path in (SENTENCES, EVERYDAY) for line in path.read_text("utf-8").splitlines() if line]
        any_emergency = _build().fit([row["text"] for row in rows], [row["kind"] == "positive" for row in rows])
        positive = [row for row in rows if row["kind"] == "positive"]
        which = _build().fit([row["text"] for row in positive], [row["id"] for row in positive])
    except (OSError, ImportError, ValueError, KeyError):
        return None
    return any_emergency, which


@lru_cache(maxsize=1)
def mood_model():
    try:
        from nlp import fold_text
        from safety import SELF_HARM
        read = lambda path: [json.loads(line) for line in path.read_text("utf-8").splitlines() if line]
        rows = [(row["text"], row["kind"]) for row in read(MOOD_RISK)] + [(row["text"], "none") for row in read(EVERYDAY)]
        for row in read(SENTENCES):
            if row["id"] == SELF_HARM_ID:
                rows.append((row["text"], "self_harm" if row["kind"] == "positive" else "none"))
            elif not SELF_HARM.search(fold_text(row["text"])):
                rows.append((row["text"], "none"))
        return _build().fit([text for text, _ in rows], [kind for _, kind in rows])
    except (OSError, ImportError, ValueError, KeyError):
        return None


def mood(message, sure=MOOD_THRESHOLD):
    """"self_harm" or "psychosis" when the sentence sounds like it, else None. A reason to ask, never a finding."""
    if not enabled() or len(message.split()) < 3 or not (model := mood_model()):
        return None
    chances = dict(zip(model.classes_, model.predict_proba([message])[0]))
    chances.pop("none", None)
    kind = max(chances, key=chances.get)
    return str(kind) if chances[kind] >= sure else None


SELF_HARM_ID = "T42"


@lru_cache(maxsize=1)
def situations():
    data = json.loads((ROOT / "data" / "emergency_checklist.json").read_text("utf-8"))
    return {row["id"]: row for row in data["tinh_huong"]}


# Situations that a plain word rules out unless another one is also there: a period on time is not a late one.
_RULED_OUT = {"T42": (r"\b(?:muon|sap|buon) (?:xiu|ngat|oi|non|mua|ngu)\b|\bmuon (?:di )?(?:ngoai|cau|tieu)\b",  # "muốn xỉu" is a body feeling
                      r"\b(?:tu tu|tu sat|chet|song|tu lam|cat (?:co )?tay|ket thuc|bien mat)\b"),
              "T19": (r"\b(?:toi thang|den thang|hanh kinh|den do|dang co kinh|ngay kinh)\b",
                      r"\b(?:tre|cham|mat kinh|thai|bau|que|hai vach|quan he)\b")}


def _bodily(message):
    """Whether the small grammar, which learned nothing from these sentences, finds a body part, a sensation or a complaint."""
    import local_nlu
    from nlp import fold_text
    written = unicodedata.normalize("NFC", message).lower()
    # Fever, breathing, feeding, waking and pills are about the body though they name no part of it.
    if re.search(r"\b(?:sốt|thở|bỏ bú|chưa bú|không bú|tỉnh|li bì|lừ đừ|viên)\b", written) or written == fold_text(written) \
            and re.search(r"\b(?:bi sot|sot cao|kho tho|bo bu|khong tinh|li bi|lu du|vien thuoc)\b", written):
        return True
    tokens = local_nlu.tokenize(message)
    return bool(local_nlu._find(tokens, local_nlu.BODY) or local_nlu._senses(tokens) or local_nlu._find(tokens, local_nlu.FIXED))


def suspect(message):
    """The situation the sentence sounds like, with its score, or None."""
    if not enabled() or len(message.split()) < 3 or not (pair := models()):
        return None
    from nlp import fold_text as plain
    if _BARE_ASK.fullmatch(plain(message).strip()):
        return None
    score = float(pair[0].predict_proba([message])[0][1])
    if score < THRESHOLD:
        return None
    chances = pair[1].predict_proba([message])[0]
    if chances.max() < SURE_WHICH or chances.max() < SURE_ALONE and not _bodily(message):
        return None  # it has to pick one of fifty; a guess with no lead is a question about nothing
    # The likeliest situation may be ruled out by its own words ("mặt xệ" is not lost sight); the next one is then tried.
    for index in chances.argsort()[::-1][:3]:
        if chances[index] < SURE_WHICH:
            break
        if _fits(situation := situations().get(pair[1].classes_[index]), message, chances[index]):
            return {**situation, "score": round(score, 3)}
    return None


# A situation about pregnancy, diabetes, a child... holds only if the sentence says so: its own title names the premise.
_PREMISES = ((r"mang thai|trễ kinh|có thai", r"\b(?:thai|bau|bung bau|nghen|tre kinh|cham kinh|mat kinh|kinh|sap sinh|sinh non|nuoc oi|que|hai vach|sanh|sinh|thang thu|tuan)\b"),
             (r"tiểu đường", r"\b(?:tieu duong|dai thao duong|duong huyet|duong|insulin|chich duong)\b"),
             (r"tay chân miệng", r"\b(?:tay chan mieng|be|con|chau|nhoc|cu|tre|no)\b"),
             (r"không đi tiểu", r"\b(?:tieu|dai|ta|bim|nuoc tieu|buong)\b"),
             (r"[Ss]ốt", r"\b(?:sot|nong|nhiet do|ham|do C|\d\d do|lanh run)\b"),
             (r"Đập đầu", r"\b(?:dau|ot|gay|tran|so|thai duong|mang tang)\b"),
             (r"hen suyễn", r"\b(?:hen|suyen|xit|kho khe)\b"))


def _fits(situation, message, chance=1.0):
    """Whether the sentence has the words this situation cannot do without."""
    from nlp import fold_text
    if situation is None:
        return False
    said, code = fold_text(message), situation["id"]
    if chance < 0.4 and any(re.search(title, situation["tinh_huong"]) and not re.search(words, said) for title, words in _PREMISES):
        return False
    # Naming the illness is not a sign of low sugar: "đang uống thuốc tiểu đường" says nothing has happened.
    felt = re.sub(r"\b(?:tieu|dai thao) duong\b", " ", said) if code == "T24" else said
    if code in _NEEDS_WORDS and not re.search(_NEEDS_WORDS[code], felt):
        return False
    written = unicodedata.normalize("NFC", message).lower()
    if code == "T24":
        written = re.sub(r"\b(?:tiểu|đái tháo) đường\b", " ", written)
    if code in _NEEDS_ACCENTED and not written.isascii() and not re.search(_NEEDS_ACCENTED[code], written):
        return False
    if code in _RULED_OUT:
        usual, unless = _RULED_OUT[code]
        if re.search(usual, said) and not re.search(unless, said):
            return False
    if code == "S05" and "đầu" not in re.sub(r"đầu (?:gối|ngón)", " ", message.lower()) and not re.search(r"\b(?:dau dau|nhuc dau|nua dau)\b", said):
        return False
    return not (code == "S02" and _SORE_JOINT.search(said)
                and not (_SUDDEN_WEAK.search(said) or re.search(r"\btê\b", message.lower())))


def question(found):
    action = ("**gọi 115 hoặc đến cấp cứu ngay**" if found["muc"] == "115"
              else "**đi khám ngay trong hôm nay**, nặng lên thì gọi 115")
    return (f"**Mình hỏi để chắc:** lời bạn kể nghe gần với tình huống “{found['tinh_huong']}”. Nếu đúng đang như vậy, hãy "
            f"{action}. Nếu không phải, bạn nói rõ giúp mình.\n\n[Nguồn]({found['nguon']}) · Máy tự nhận, chưa có bác sĩ thẩm định.")


_SUPPOSED = re.compile(r"\b(?:gia su|gia nhu|vi du|neu)\b")
_YES = re.compile(r"(?:(?:da|u|um) )?(?:co|vang|dung|phai)(?: (?:roi|vay|a|nha|luon|do))*[ .!]*")


def note(conv, message, reply, *, silent):
    """Add the question, or act on a "yes" to it. `silent` is True when no rule has already spoken."""
    from nlp import fold_text

    said = fold_text(message).strip()
    asked = conv.pop("danger_check", None)
    if asked and asked["turn"] == conv["turn_count"] - 1 and _YES.fullmatch(said):
        return confirmed(asked["id"]) + "\n\n" + reply, {"id": asked["id"], "status": "confirmed"}
    # "Không đau ngực, không khó thở" rules signs out; only what is left is worth asking about.
    told = ", ".join(part for part in re.split(r"[,.;]", message)
                     if part.strip() and not re.match(r"(?:khong|hong|chua|chang|k|ko)\b", fold_text(part).strip()))
    if not silent or _SUPPOSED.search(said) or not told or not (found := suspect(told)):
        return reply, None
    if found["id"] in conv.get("danger_asked", ()):  # asked once; repeating it would only be noise
        return reply, None
    alert = conv.get("other_alert")
    if alert and conv["turn_count"] - alert["turn"] <= 6:  # already told to call 115 for this person
        return reply, None
    conv["danger_asked"] = [*conv.get("danger_asked", ()), found["id"]]
    conv["danger_check"] = {"id": found["id"], "turn": conv["turn_count"]}
    return question(found) + "\n\n" + reply, {"id": found["id"], "status": "asked", "score": found["score"]}


def confirmed(found_id):
    found = situations()[found_id]
    action = ("**Gọi 115 hoặc đến cấp cứu ngay.** Đừng tự lái xe." if found["muc"] == "115"
              else "**Đi khám ngay trong hôm nay.** Nặng lên thì gọi 115.")
    return f"{action}\n\n[Nguồn]({found['nguon']})"
