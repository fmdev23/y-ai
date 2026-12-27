"""Kiểm tra độc lập các phát hiện Phase 6.5 qua parser và Flask API test."""
import unittest

from chatbot import assessment_question_intent, symptom_question_target
from conversation import age_statement, itch_location
from nlp import extract_symptoms_with_context
from tests.evaluate_continuity import evaluate


def chat(*turns):
    suite = [{"id": "phase65-probe", "split": "development",
              "turns": [{"text": text} for text in turns]}]
    rows = evaluate("all", suite=suite, scorer=lambda *_: [])
    if not all(row["storage"] for row in rows):
        raise AssertionError("API và snapshot SQLite không đồng nhất")
    return rows


class Phase65AuditTests(unittest.TestCase):
    def test_itch_location_uses_later_clause(self):
        self.assertEqual(itch_location("Hết ngứa trong họng nhưng còn ho.", awaiting=False,
                                       known_throat=True), "cleared")
        self.assertEqual(itch_location("Hết ngứa trong họng nhưng vẫn còn ngứa trong họng.",
                                       awaiting=False, known_throat=True), "throat")
        self.assertEqual(itch_location("Không còn ngứa ngoài da nhưng vẫn ngứa trong họng.",
                                       awaiting=False, known_skin=True), "replace_skin")
        self.assertEqual(itch_location("Khong con ngua ngoai da nhung van ngua trong hong.",
                                       awaiting=False, known_skin=True), "replace_skin")
        self.assertIsNone(itch_location("Má tui đã hết ngứa trong họng rồi.", awaiting=False,
                                        known_throat=True))

    def test_itch_location_multi_clause_updates_api_state(self):
        first, replace, still, recovered = chat(
            "Tui ngứa ngoài da.",
            "Không còn ngứa ngoài da nhưng vẫn ngứa trong họng.",
            "Hết ngứa trong họng nhưng vẫn còn ngứa trong họng.",
            "Hết ngứa trong họng nhưng còn ho.",
        )
        self.assertEqual(first["facts"]["itching"]["state"], "present")
        self.assertEqual(replace["facts"]["itching"]["state"], "resolved")
        self.assertTrue(replace["profile"].get("throat_itch"))
        self.assertTrue(still["profile"].get("throat_itch"))
        self.assertNotIn("đã hết ngứa trong họng", still["reply"].lower())
        self.assertFalse(recovered["profile"].get("throat_itch"))
        self.assertEqual(recovered["facts"]["cough"]["state"], "present")

    def test_inline_age_correction_does_not_keep_rejected_age(self):
        row, = chat("Tui 30 tuổi, nhưng không phải 30, tui 17.")
        self.assertEqual(row["profile"].get("age"), 17)
        self.assertFalse(row["facts"])
        # Con số được nêu như số lần dùng thuốc không trở thành tuổi.
        update = age_statement("Tui 30 tuổi, nhưng không phải 30, tui uống 17 lần.", {})
        self.assertNotEqual(update.get("age"), 17)
        self.assertEqual(age_statement("Má tui 65 tuổi.", {}), {})

    def test_symptom_question_is_not_a_report_and_uses_session_context(self):
        self.assertEqual(symptom_question_target("Có phải tôi đang bị sốt không?"), "fever")
        self.assertNotEqual(assessment_question_intent("Có phải tôi đang bị sốt không?"), "symptom_certainty")
        before, question = chat("Tui đau đầu.", "Có phải tôi đang bị sốt không?")
        self.assertEqual(question["facts"], before["facts"])
        self.assertEqual(question["primary"], "health_information")
        self.assertEqual(question["dialogue"]["action"], "symptom_certainty")
        self.assertNotIn("chưa hiểu rõ ý", question["reply"].lower())
        self.assertNotIn("fever", question["facts"])

    def test_standalone_swallowing_question_keeps_clarification_route(self):
        row, = chat("Tôi có khó nuốt không?")
        self.assertFalse(row["facts"])
        self.assertEqual(row["primary"], "unknown")
        self.assertNotEqual(row["dialogue"]["action"], "symptom_certainty")

    def test_throat_word_does_not_turn_statement_into_question(self):
        row, = chat("Tôi bị sổ mũi với đau họng.")
        self.assertNotEqual(row["dialogue"]["action"], "symptom_certainty")
        self.assertEqual(row["facts"]["runny_nose"]["state"], "present")
        self.assertEqual(row["facts"]["sore_throat"]["state"], "present")

    def test_uncertainty_question_can_be_clarified_by_short_answer(self):
        self.assertIsNone(symptom_question_target("Tui không biết mình còn ho không."))
        first, unsure, answer = chat("Tui ho.", "Tui không biết mình còn ho không.", "Không.")
        self.assertEqual(first["facts"]["cough"]["state"], "present")
        self.assertEqual(unsure["facts"]["cough"]["state"], "unknown")
        self.assertEqual(unsure["question"]["target"], "cough")
        self.assertEqual(answer["facts"]["cough"]["state"], "absent")

    def test_disease_question_does_not_create_reported_condition(self):
        first, question = chat("Tui đau đầu.", "Vậy tui có bị cảm lạnh không?")
        self.assertEqual(question["facts"], first["facts"])
        self.assertEqual(question["dialogue"]["action"], "assessment_certainty")
        self.assertFalse(question["reported"])
        self.assertIn("chưa thể xác nhận cảm lạnh", question["reply"].lower())

    def test_reason_link_negation_and_spans(self):
        checks = [
            ("Không phải vì tôi không bị khó thở, mà vì đau đầu.", {"headache": "present"}),
            ("Không dám hoạt động vì đau ngực.", {"chest_pain": "present"}),
            ("Tôi không bị đau tai.", {"ear_pain": "absent"}),
            ("Tôi không bị đỏ mắt.", {"eye_redness": "absent"}),
            ("Tôi không đo được nhiệt độ vì đau đầu.", {"headache": "present"}),
            ("Tui hông bị đau tai, mà tai nghe hơi rè.", {"ear_pain": "absent"}),
        ]
        for text, expected in checks:
            with self.subTest(text=text):
                mentions = extract_symptoms_with_context(text)["mentions"]
                self.assertEqual({item["code"]: item["state"] for item in mentions}, expected)
                for item in mentions:
                    self.assertEqual(text[slice(*item["span"])], item["evidence"])

    def test_self_safety_remains_sticky_and_other_subject_stays_separate(self):
        first, detour, followup = chat(
            "Tui đau ngực và khó thở dữ dội.",
            "Thôi, hỏi chuyện khác.",
            "Vậy còn cảnh báo gì không?",
        )
        self.assertTrue(first["urgent"] and detour["urgent"] and followup["urgent"])
        self.assertEqual(detour["safety"]["self_flags"], first["safety"]["self_flags"])
        other, self_report = chat("Má tui đau ngực và khó thở dữ dội.", "Còn tui thì đau đầu.")
        self.assertFalse(other["facts"])
        self.assertFalse(other["safety"]["self_flags"])
        self.assertEqual(self_report["facts"].keys(), {"headache"})
        self.assertFalse(self_report["safety"]["self_flags"])
        self.assertNotIn("chest_pain", self_report["facts"])
        self.assertNotIn("shortness_of_breath", self_report["facts"])


if __name__ == "__main__":
    unittest.main()
