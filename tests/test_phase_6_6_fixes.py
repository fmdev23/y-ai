"""Phase 6.6: lỗi tìm được khi thử app thật trên Chrome, kèm phản ví dụ."""
import unittest

from conversation import age_statement
from tests.evaluate_continuity import evaluate


def chat(*turns):
    suite = [{"id": "phase66-probe", "split": "development",
              "turns": [{"text": text} for text in turns]}]
    rows = evaluate("all", suite=suite, scorer=lambda *_: [])
    if not all(row["storage"] for row in rows):
        raise AssertionError("API và snapshot SQLite không đồng nhất")
    return rows


def present(row):
    return {code for code, fact in row["facts"].items() if fact["state"] == "present"}


class AgeCorrectionTests(unittest.TestCase):
    def test_correction_without_the_age_unit(self):
        for text, expected in [("Tui mới 17 thôi", 17), ("À tui nhầm, tui mới 17 thôi", 17),
                               ("Thiệt ra tui có 16 à", 16), ("Lộn, tui 27 mới đúng", 27)]:
            with self.subTest(text=text):
                self.assertEqual(age_statement(text, {"age": 25}), {"age": expected})

    def test_other_numbers_are_not_an_age(self):
        for text in ["Tui mới 17 ngày", "Sốt 39 thôi", "Tui uống 12 viên rồi", "Tui ho 10 ngày thôi",
                     "Mẹ tui mới 50 thôi", "Tui nặng 45 thôi", "Tui mới 17 thôi?"]:
            with self.subTest(text=text):
                self.assertNotIn("age", age_statement(text, {"age": 25}))

    def test_minor_correction_removes_adult_result(self):
        first, second = chat("Tui 25 tuổi, ho với sổ mũi", "Tui mới 17 thôi")
        self.assertIn("Cảm lạnh", first["reply"])
        self.assertEqual(second["profile"]["age"], 17)
        self.assertNotIn("Cảm lạnh", second["reply"])


class SafetyWordingTests(unittest.TestCase):
    def test_regional_breathing_difficulty(self):
        self.assertIn("shortness_of_breath", present(chat("Tui bị ớn lạnh, ngộp thở")[0]))

    def test_seizure_alerts_for_relative_and_self(self):
        for text in ["Con tui 3 tuổi sốt cao co giật", "Tui sốt rồi co giật"]:
            with self.subTest(text=text):
                self.assertTrue(chat(text)[0]["safety"]["urgent"])

    def test_twitch_and_negation_do_not_alert(self):
        for text in ["Mắt tui bị co giật mấy bữa nay", "Tui không co giật, chỉ sốt",
                     "Con tui không co giật, chỉ sốt"]:
            with self.subTest(text=text):
                self.assertFalse(chat(text)[0]["safety"]["urgent"])


class RegionalSymptomTests(unittest.TestCase):
    def test_everyday_wording_is_recorded(self):
        for text, code in [("Tui bị Tào Tháo rượt", "diarrhea"), ("Tui bị ỉa chảy", "diarrhea"),
                           ("Mấy nay tui mất ngủ", "restlessness"), ("Tui mỏi người quá", "muscle_pain"),
                           ("Tui ê ẩm khắp mình", "muscle_pain"),
                           ("Bụng tui nó cứ lâm râm khó chịu", "abdominal_discomfort")]:
            with self.subTest(text=text):
                self.assertIn(code, present(chat(text)[0]))

    def test_throat_itch_is_not_skin_itch(self):
        first, second = chat("Cổ họng tui ngứa ngáy", "Trong họng á")
        self.assertNotIn("itching", first["facts"])
        self.assertIn("họng", second["reply"])
        self.assertTrue(second["profile"].get("throat_itch"))
        self.assertIn("itching", present(chat("Cổ tui ngứa ngoài da")[0]))


class ReplyTests(unittest.TestCase):
    def test_medicine_questions_get_a_clear_limit(self):
        rows = chat("Tui bị sốt 3 ngày rồi", "Thuốc đó uống được không?", "Uống paracetamol được hông?")
        for row in rows[1:]:
            self.assertIn("không hướng dẫn chọn thuốc", row["reply"])
        self.assertIn("không hướng dẫn chọn thuốc", chat("Vậy tui uống thuốc gì được?")[0]["reply"])

    def test_frequent_bowel_movement_asks_for_detail(self):
        row = chat("Tui đi cầu hoài từ sáng giờ")[0]
        self.assertIn("Phân có lỏng", row["reply"])
        self.assertNotIn("diarrhea", row["facts"])

    def test_unknown_onset_is_accepted(self):
        for text in ["Không nhớ từ khi nào nữa", "Chắc cũng lâu rồi, không rõ"]:
            with self.subTest(text=text):
                self.assertIn("thời điểm bắt đầu", chat("Tui bị đau bụng", text)[1]["reply"])

    def test_headache_guidance_mentions_dizziness_only_when_reported(self):
        self.assertNotIn("choáng", chat("Tui bị sốt với nhức đầu")[0]["reply"])
        self.assertIn("choáng", chat("Tui bị nhức đầu với chóng mặt")[0]["reply"])


if __name__ == "__main__":
    unittest.main()
