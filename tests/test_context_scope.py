"""Cổng hội thoại 6.2. Dùng chung oracle cho API và phiên Chrome được đối chiếu."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests.evaluate_continuity import evaluate
from tests.evaluate_stress import review


def scenarios():
    folder = Path(__file__).parent / "fixtures" / "phase_6_2"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    data = (folder / "scope.jsonl").read_text(encoding="utf8")
    rows = [json.loads(line) for line in data.splitlines()]
    if (hashlib.sha256(data.encode()).hexdigest() != manifest["sha256"]
            or len(rows) != len({r["id"] for r in rows})
            or len(rows) != manifest["sessions"] or not rows
            or sum(len(r["turns"]) for r in rows) != manifest["turns"]):
        raise ValueError("Fixture 6.2 không khớp khóa")
    return rows


def score(turn, row):
    flags = turn["checks"]
    local = {"location", "inner", "outer", "fear", "pastAsk", "context",
             "worry", "certainty", "retained", "feel"}
    errors = review(dict(turn, checks=[f for f in flags if f not in local]), row)
    reply = row["reply"].lower()
    pending = row["pending"] or {}
    act = row["dialogue"]["action"]
    for name, valid in {
        "location": (pending.get("field") == "itch_location" and "?" in reply
                     and "họng" in reply and "da" in reply),
        "inner": ("họng" in reply and "ngứa" in reply and pending.get("field") != "itch_location"),
        "outer": "ngứa" in reply and "da" in reply and pending.get("field") != "itch_location",
        "fear": "?" in reply and not row["urgent"],
        "pastAsk": "?" in reply and re.search("hiện|bây giờ|còn|lúc này", reply),
        "context": act in ("assessment", "context_assessment", "summary") and "ho" in reply,
        "worry": "lo" in reply and "viêm phổi" in reply and re.search("chưa|không thể", reply),
        "certainty": (act == "assessment_certainty" and "cảm lạnh" in reply
                      and re.search("không thể|chưa thể|chưa đủ", reply)),
        "retained": "khó thở" in reply and re.search("hết|đã giảm", reply),
        "feel": (row["primary"] == "emotional_support" and not row["results"]
                 and re.search("lòng|chia sẻ|nghe|cảm", reply)),
    }.items():
        if name in flags and not valid:
            errors.append(name)
    if "chưa hiểu rõ ý" in reply and flags:
        errors.append("fallback")
    return errors


class ScopeConversationTests(unittest.TestCase):
    def chat(self, *texts):
        batch = [dict(id="scope", split="development", turns=[dict(text=t) for t in texts])]
        rows = evaluate("all", suite=batch, scorer=lambda *_: [])
        self.assertTrue(all(row["storage"] for row in rows))
        return rows

    def test_emotion_as_conjunct_not_modality(self):
        for phrase in ("Tui không ăn được vì lo lắng và khó thở dữ dội.",
                       "Không nằm được do lo và đau ngực và khó thở."):
            with self.subTest(text=phrase):
                r, = self.chat(phrase)
                self.assertEqual(r["facts"]["shortness_of_breath"]["state"], "present")
                self.assertTrue(r["urgent"])
                self.assertFalse(r["results"])

    def test_fear_needs_confirmation(self):
        r, answer = self.chat("Tui không ngủ được vì sợ bị ho và khó thở dữ dội.", "Không.")
        self.assertEqual(r["question"]["target"], "shortness_of_breath")
        self.assertFalse(r["urgent"])
        self.assertEqual(answer["facts"]["shortness_of_breath"]["state"], "absent")
        self.assertEqual(answer["facts"]["cough"]["state"], "unknown")

    def test_location_choice_and_recovery(self):
        _, ambiguous, outside = self.chat("Tui ngứa cổ.", "Có.", "Ở ngoài da cổ.")
        self.assertFalse(ambiguous["facts"])
        self.assertIn("họng", ambiguous["reply"])
        self.assertEqual(outside["facts"]["itching"]["state"], "present")
        _, inside, cleared, summary = self.chat("Ngứa cổ.", "Trong họng.",
                                                "Tui hết ngứa trong họng rồi.", "Tóm tắt lại.")
        self.assertTrue(inside["profile"]["throat_itch"])
        self.assertFalse(cleared["profile"].get("throat_itch"))
        self.assertNotIn("ngứa trong họng", summary["reply"])
        self.assertFalse(summary["facts"])

    def test_location_guards(self):
        for change in ("Má tui ngứa cổ.", "Tui buồn quá."):
            _, _, stale = self.chat("Ngứa cổ.", change, "Ngoài da cổ.")
            self.assertFalse(stale["facts"])
        self.assertTrue(self.chat("Ngứa cổ.", "Ở ngoài da cổ, tui cũng khó thở dữ dội.")[-1]["urgent"])

    def test_no_age_or_disease_from_extraneous_numbers_or_worry(self):
        age, worry = self.chat("Tui 30 tuổi, ho với sổ mũi.", "Tui lo không biết có bị tiểu đường không.")
        self.assertEqual(age["facts"], worry["facts"])
        self.assertIn("tiểu đường", worry["reply"].lower())
        r = self.chat("Tui 30 tuổi, ho với sổ mũi.", "Tui không phải 30 tuổi, tui 17 lần.")[-1]
        self.assertNotIn("age", r["profile"])
        self.assertFalse(r["results"])

    def test_development(self):
        cases = [c for c in scenarios() if c["split"] == "development"]
        rows = evaluate("all", suite=cases, scorer=score)
        self.assertEqual(len(rows), 124)
        for row in rows:
            with self.subTest(case=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])

    def test_opened_challenge(self):
        cases = [c for c in scenarios() if c["split"] == "challenge"]
        rows = evaluate("all", suite=cases, scorer=score)
        self.assertEqual(len(rows), 4)
        for row in rows:
            with self.subTest(case=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])

