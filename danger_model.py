"""A small local classifier that notices emergencies said in words the rules do not know.

It never declares one. When the rules are silent and it is suspicious, the app asks about that situation and says what to do
if it is so. Trained at start-up (under a second) from data/emergency_sentences.jsonl: synthetic sentences only, so how it
does on real users is unknown. Measure with scripts/measure_danger_model.py. PENDING_CLINICAL_REVIEW.
"""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SENTENCES = ROOT / "data" / "emergency_sentences.jsonl"
# 29/12/2026: lowered from 0.71 because a missed emergency costs more than an extra question. Chosen on batch 4 and the
# scripted conversations (no extra questions there), before batch 5 was scored.
THRESHOLD = 0.6


# "Cúi xuống là nhói" (a sore back) is not meningitis: some situations need their own words in the sentence.
_NEEDS_WORDS = {"T05": r"\b(?:ngat|xiu|bat tinh|lay|goi|tinh|guc|nga|te)\b", "T12": r"\b(?:sot|nong|co|gay|sang|dau dau|nhuc dau)\b",
                "T14": r"\b(?:dap (?!nhanh|manh|loan)|va (?:dau|vao|trung)|dung (?:dau|trung)|te|nga|truot|danh|chan thuong)", "S03": r"\b(?:noi (?:kho|do|ngong|lap|khong|nham)|do luoi|cung luoi|mieng|khong hieu)\b",
                "T04": r"\b(?:moi|mat|da|tim|xam|tai)\b", "T24": r"\b(?:duong|doi|run|xiu|ngat|lu|lo mo|va mo hoi|insulin|met)\b",
                "T30": r"\b(?:hoa chat|thuoc (?:diet|tru|sau|ray|tay|chuot|xit)|xang|dau (?:hoa|lua|hoi)|chat tay|nuoc (?:tay|lau|rua|javel|thong)|a ?xit|ruou|nham|lon|phai)\b",
                "T41": r"\b(?:nang|nong (?:hung|buc|ran|nhu)|troi nong|lo mo|lu lan|xiu|ngat|lao dao|choang)\b",
                "T26": r"\b(?:dau|oi|non|mau|choang|lu du|bung)\b",
                "S01": r"\b(?:meo|xe|lech|liet|mieng cuoi|xech)\b",
                "T15": r"\b(?:dap|va|te|nga|truot|danh|dung|chan thuong|tai nan)\b",
                "T45": r"\b(?:bap|bong chan|cang|dui|(?:mot |1 )?ben chan|chan (?:trai|phai))\b",
                "S04": r"\b(?:mat|nhin|thi luc|mu|toi (?:sam|om|den|thui)|mo (?:mat|di|han|tit)|(?:khong|hong|chang|ko) thay)\b"}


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
        rows = [json.loads(line) for line in SENTENCES.read_text("utf-8").splitlines() if line]
        any_emergency = _build().fit([row["text"] for row in rows], [row["kind"] == "positive" for row in rows])
        positive = [row for row in rows if row["kind"] == "positive"]
        which = _build().fit([row["text"] for row in positive], [row["id"] for row in positive])
    except (OSError, ImportError, ValueError, KeyError):
        return None
    return any_emergency, which


@lru_cache(maxsize=1)
def situations():
    data = json.loads((ROOT / "data" / "emergency_checklist.json").read_text("utf-8"))
    return {row["id"]: row for row in data["tinh_huong"]}


# Situations that a plain word rules out unless another one is also there: a period on time is not a late one.
_RULED_OUT = {"T19": (r"\b(?:toi thang|den thang|hanh kinh|den do|dang co kinh|ngay kinh)\b",
                      r"\b(?:tre|cham|mat kinh|thai|bau|que|hai vach|quan he)\b")}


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
    situation = situations().get(pair[1].predict([message])[0])
    if situation and situation["id"] in _NEEDS_WORDS:
        from nlp import fold_text
        if not re.search(_NEEDS_WORDS[situation["id"]], fold_text(message)):
            return None
    if situation and situation["id"] in _RULED_OUT:
        from nlp import fold_text
        usual, unless = _RULED_OUT[situation["id"]]
        if re.search(usual, fold_text(message)) and not re.search(unless, fold_text(message)):
            return None
    if situation and situation["id"] == "S05":
        from nlp import fold_text
        if "đầu" not in message.lower() and not re.search(r"\b(?:dau dau|nhuc dau|nua dau)\b", fold_text(message)):
            return None
    if situation and situation["id"] == "S02":
        from nlp import fold_text
        said = fold_text(message)
        if _SORE_JOINT.search(said) and not (_SUDDEN_WEAK.search(said) or re.search(r"\btê\b", message.lower())):
            return None
    return None if situation is None else {**situation, "score": round(score, 3)}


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
