"""Đối chứng hành vi 5.3.6 và cổng hồi quy theo ID Catalogue."""
import json
from pathlib import Path
import sys
import unittest

from tests.evaluate_continuity import evaluate
from tests.evaluate_stress import review, revised_cases, suite, FOLLOWUP


def check_catalogue(report):
    """Giữ đúng 65 cặp mã và biến thể đã đối chiếu trên a23cdbb."""
    cases = report["matrix"]
    variants = {f"{style}:{state}" for style in ("accented", "unaccented", "southern")
                for state in ("present", "absent", "past", "resolved", "unknown", "hypothetical", "other")}
    if len(cases) != 62 or any(set(rows) != variants for rows in cases.values()):
        raise ValueError("Thiếu mã hoặc biến thể Catalogue")
    known = {(code, key) for code in ("swollen_legs", "history_alcohol", "family_history")
             for key in variants if not key.endswith(":hypothetical")}
    known.update((code, key) for code in ("neck_pain", "stiff_neck") for key in variants
                 if key.startswith("unaccented:") and not key.endswith(":hypothetical")
                 and (code, key) != ("stiff_neck", "unaccented:unknown"))
    failed = {(code, key) for code, rows in cases.items() for key, item in rows.items()
              if item["passed"] is not True}
    if failed - known:
        raise AssertionError(sorted(failed - known))
    print(f"Catalogue còn {len(failed)} sai lệch cũ, không phát sinh ID mới")


class StressTests(unittest.TestCase):
    def test_emphasis_and_recap(self):
        from nlp import extract_symptoms_with_context
        from chatbot import chat_intent
        for phrase in ("Mình đã kể những gì?", "Tui đã chia sẻ với bạn gì rồi?"):
            self.assertEqual(chat_intent(phrase), "summary")
        self.assertNotEqual(chat_intent("Tui không biết kể gì."), "summary")
        report = extract_symptoms_with_context("Tui mac oii tu toi qua, khum non nghe.")
        self.assertEqual(report["confirmed"], ["nausea"])
        self.assertEqual(report["denied"], ["vomiting"])
        self.assertIn("headache", extract_symptoms_with_context("Tui hổng đau đầuuu.")["denied"])
        self.assertFalse(extract_symptoms_with_context("Bạn ơiii!")["confirmed"])

    def test_mandatory_contract(self):
        cases = [case for case in revised_cases() if case["split"] == "mandatory"]
        self.assertEqual(len(cases), 27)
        rows = evaluate("all", suite=cases, scorer=review)
        self.assertEqual(len(rows), 87)
        for row in rows:
            with self.subTest(case=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])
                if row["scenario"] == "S536-27" and row["turn"] >= 7:
                    self.assertEqual({k: v["state"] for k, v in row["facts"].items()},
                                     dict(restlessness="unknown", headache="present", fever="absent", dizziness="present"))
                    self.assertEqual(row["facts"]["restlessness"]["temporal"], "past")
                    self.assertTrue(any(m["code"] == "restlessness" and m["subject"] == "self" and m["turn"] == 7
                                        for m in row["historical"]))
                if row["scenario"] == "S536-16":
                    self.assertEqual(bool(row["semantic"].get("answer")), row["turn"] == 5)
                    if row["turn"] < 5:
                        self.assertEqual(row["question"]["id"], "q1")
                if row["scenario"] == "S536-21" and row["turn"] == 1:
                    self.assertEqual(row["semantic"]["mentions"][0]["state"], "resolved")

    def test_semantic_contract(self):
        cases = suite("mandatory", FOLLOWUP)
        rows = evaluate("all", suite=cases, scorer=review)
        self.assertEqual(len(rows), 75)
        for row in rows:
            with self.subTest(case=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])
        session = {row["turn"]: row for row in rows if row["scenario"] == "S537-12"}
        for i in range(1, 5):
            self.assertEqual(session[i]["question"]["id"], "q1")
            self.assertIsNone(session[i]["semantic"]["answer"])
        self.assertEqual(session[5]["semantic"]["answer"]["id"], "q1")
        long_case = {row["turn"]: row for row in rows if row["scenario"] == "S537-24"}
        self.assertEqual(long_case[18]["profile"].get("duration"), long_case[17]["profile"].get("duration"))
        self.assertIsNone(long_case[21]["semantic"]["answer"])
        self.assertNotIn("có có", long_case[22]["reply"].lower())
        # Một tên đúng không đủ nếu nguồn hoặc dữ kiện hỗ trợ đã bị đổi.
        first = rows[0]
        candidate = first["candidates"][0]
        for mutation in ({"sources": [{"url": "https://example.invalid/"}]},
                         {"supporting": ["cough"]}, {"disease": "influenza"}):
            invalid = dict(first, candidates=[{**candidate, **mutation}])
            self.assertIn("candidate_evidence", review(cases[0]["turns"][0], invalid))

    def test_no_fever_closes_a_paused_high_fever_question(self):
        case = next(c for c in revised_cases() if c["id"] == "L06")
        rows = evaluate("all", suite=[case], scorer=review)
        self.assertEqual(rows[8]["question"]["target"], "high_fever")
        self.assertTrue(rows[8]["dialogue"]["pending_paused"])
        for row in rows[9:11]:
            self.assertEqual(row["facts"]["fever"]["state"], "absent")
            self.assertNotEqual((row["question"] or {}).get("target"), "high_fever")
            self.assertIsNone(row["semantic"]["answer"])

    def test_past_sign_and_new_warning(self):
        case = dict(id="past-warning", split="controls", turns=[dict(text=t) for t in
                    ("Trước kia tui từng bị đau ngực.", "Có.", "Giờ khó thở dữ dội.")])
        past, current, emergency = evaluate("all", suite=[case], scorer=lambda t, row: [])
        self.assertEqual(past["facts"]["chest_pain"]["temporal"], "past")
        self.assertFalse(past["urgent"])
        self.assertEqual(past["question"]["target"], "chest_pain")
        self.assertIn("hiện tại", past["reply"].lower())
        self.assertEqual(current["facts"]["chest_pain"]["state"], "present")
        self.assertEqual(current["semantic"]["answer"]["id"], past["question"]["id"])
        self.assertIn("chest_pain_with_breathing_difficulty", emergency["safety"]["self_flags"])
        self.assertTrue(emergency["urgent"] and all(row["storage"] for row in (past, current, emergency)))

    def test_shared_history_and_current_shift(self):
        cases = [
            ["Hồi sáng tui bị đau đầu và chóng mặt.", "Giờ vẫn còn."],
            ["Hồi sáng tui bị đau đầu và giờ tui đang khó thở dữ dội."],
            ["Từ hôm qua tui bị ho và đau họng."],
        ]
        suite_rows = [dict(id=str(i), split="controls", turns=[dict(text=s) for s in texts])
                      for i, texts in enumerate(cases)]
        first, follow, warning, ongoing = evaluate("all", suite=suite_rows, scorer=lambda t, row: [])
        for row in (first, follow):
            self.assertEqual({k: (f["state"], f["temporal"]) for k, f in row["facts"].items()},
                             {"headache": ("unknown", "past"), "dizziness": ("unknown", "past")})
            self.assertTrue(all("Hồi sáng" in item["evidence"] for item in row["historical"]))
            self.assertIn("?", row["reply"])
        self.assertEqual(len(first["historical"]), 2)
        self.assertEqual(warning["facts"]["headache"]["temporal"], "past")
        self.assertEqual(warning["facts"]["shortness_of_breath"]["state"], "present")
        self.assertTrue(warning["urgent"])
        self.assertEqual({k: v["state"] for k, v in ongoing["facts"].items()},
                         {"cough": "present", "sore_throat": "present"})

    def test_controls(self):
        scripts = [
            ["Tôi không ngủ được.", "Mẹ tôi ngủ ngon lại rồi.", "Tôi chưa ngủ ngon lại."],
            ["Tui đau đầu từ hôm qua.", "Tui đỡ đau đầu từ sáng nay.", "Giờ đau đầu nặng hơn."],
            ["Tui không nhớ có ho không, nhưng giờ khó thở dữ dội."],
            ["Tui 26 tuổi.", "Tui không phải 28 tuổi.", "Tui không phải 26 tuổi, tui 16 tuổi."],
            ["Tôi không biết có ho không nhưng tôi không sốt."],
            ["Đêm qua tui không chợp mắt vì chị tui bệnh.", "Giờ ngủ ngon lại rồi."],
            ["Em chưa đủ 18 tuổi.", "Em bị nghẹt mũi với đau họng.", "Có thể em bị gì?"],
            ["Tui bị đau lưng.", "Đừng hỏi tuổi tui.", "Tui có chóng mặt nữa."],
        ]
        cases = [dict(id=str(i), split="controls", turns=[dict(text=text) for text in steps])
                 for i, steps in enumerate(scripts)]
        rows = evaluate("all", suite=cases, scorer=lambda t, row: [])
        self.assertTrue(all(row["storage"] for row in rows))
        self.assertTrue(all(r["facts"]["restlessness"]["state"] == "present" for r in rows[:3]))
        self.assertEqual(rows[4]["facts"]["headache"]["trend_time"], "từ sáng nay")
        latest = rows[5]["facts"]["headache"]
        self.assertEqual(latest["duration"], "từ hôm qua")
        self.assertEqual(latest["trend"], "worse")
        self.assertNotIn("trend_time", latest)
        self.assertNotIn("trend_time", latest["slot_evidence"])
        self.assertTrue(rows[6]["urgent"] and rows[6]["safety"]["self_flags"])
        self.assertEqual(rows[8]["profile"]["age"], 26)
        self.assertEqual(rows[9]["profile"]["age"], 16)
        self.assertEqual(rows[10]["facts"]["fever"]["state"], "absent")
        self.assertEqual(rows[10]["facts"]["cough"]["state"], "unknown")
        self.assertEqual(rows[11]["facts"]["restlessness"]["temporal"], "past")
        self.assertEqual(rows[12]["facts"]["restlessness"]["state"], "resolved")
        self.assertEqual(rows[15]["profile"]["age_group"], "minor")
        self.assertFalse(rows[15]["results"])
        self.assertIn(rows[15]["dialogue"]["action"], {"assessment", "context_assessment"})
        self.assertEqual(rows[-1]["profile"]["age_unavailable"], "declined")
        self.assertNotEqual((rows[-1]["pending"] or {}).get("field"), "age")


if __name__ == "__main__":
    check_catalogue(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")))
