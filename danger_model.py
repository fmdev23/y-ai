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
# Chosen by cross-validation on the training sentences (about 2% false questions), not on the sentences it is scored on.
THRESHOLD = 0.71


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


def suspect(message):
    """The situation the sentence sounds like, with its score, or None."""
    if not enabled() or len(message.split()) < 3 or not (pair := models()):
        return None
    score = float(pair[0].predict_proba([message])[0][1])
    if score < THRESHOLD:
        return None
    situation = situations().get(pair[1].predict([message])[0])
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
    if not silent or _SUPPOSED.search(said) or not (found := suspect(message)):
        return reply, None
    if found["id"] in conv.get("danger_asked", ()):  # asked once; repeating it would only be noise
        return reply, None
    conv["danger_asked"] = [*conv.get("danger_asked", ()), found["id"]]
    conv["danger_check"] = {"id": found["id"], "turn": conv["turn_count"]}
    return question(found) + "\n\n" + reply, {"id": found["id"], "status": "asked", "score": found["score"]}


def confirmed(found_id):
    found = situations()[found_id]
    action = ("**Gọi 115 hoặc đến cấp cứu ngay.** Đừng tự lái xe." if found["muc"] == "115"
              else "**Đi khám ngay trong hôm nay.** Nặng lên thì gọi 115.")
    return f"{action}\n\n[Nguồn]({found['nguon']})"
