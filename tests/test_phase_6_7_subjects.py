"""Phase 6.7: chủ thể nối lượt, cảnh báo cho người thân, đính chính mốc và cách nói địa phương."""
import unittest

from tests.test_phase_6_6_fixes import chat, present


class FollowUpSubjectTests(unittest.TestCase):
    def test_pronoun_keeps_the_previous_person(self):
        for first, second in [("Con tôi 3 tuổi đang sốt", "Giờ bé lại nôn nữa"),
                              ("Mẹ tôi bị đau ngực", "Bà còn khó thở nữa"),
                              ("Bạn tôi bị đau bụng", "Nó ói hoài"),
                              ("Con tui bị sốt", "Cháu bị ho"),
                              ("Ba tui bị chóng mặt", "Ổng còn buồn nôn nữa")]:
            with self.subTest(second=second):
                self.assertEqual(present(chat(first, second)[-1]), set())

    def test_self_report_is_not_swallowed_by_the_other_topic(self):
        for turns, expected in [
                (("Bạn tôi bị đau bụng", "Nó ói hoài", "Còn tôi thì nhức đầu"), {"headache"}),
                (("Con tôi đang sốt", "Tôi bị ho"), {"cough"}),
                (("Tui bị ho", "Bụng tui nó đau"), {"cough", "abdominal_pain"}),
                (("Con tôi đang sốt", "Nó ói hoài, còn tui thì nhức đầu"), {"headache"})]:
            with self.subTest(turns=turns):
                self.assertEqual(present(chat(*turns)[-1]), expected)

    def test_child_seizure_follow_up_alerts_for_that_person_only(self):
        rows = chat("Tôi bị đau đầu", "Con tôi 3 tuổi đang sốt", "Nó còn co giật nữa", "Tôi đau đầu nhẹ thôi")
        self.assertEqual(rows[2]["safety"]["other_person_flags"], ["seizure_sign"])
        self.assertEqual(rows[2]["safety"]["self_flags"], [])
        self.assertIn("người bạn vừa nhắc", rows[2]["reply"])
        self.assertFalse(rows[3]["safety"]["urgent"])

    def test_signs_of_the_same_person_combine_across_turns(self):
        rows = chat("Mẹ tôi bị đau ngực", "Bà còn khó thở nữa")
        self.assertIn("chest_pain_with_breathing_difficulty", rows[1]["safety"]["other_person_flags"])

    def test_signs_of_different_people_do_not_combine(self):
        rows = chat("Mẹ tôi bị đau ngực", "Ba tôi bị khó thở")
        self.assertNotIn("chest_pain_with_breathing_difficulty", rows[1]["safety"]["other_person_flags"])

    def test_unclear_subject_is_asked_and_the_answer_applies_it(self):
        asked = chat("Con tôi đang sốt", "Giờ còn nôn nữa")
        self.assertEqual(present(asked[-1]), set())
        self.assertIn("của bạn hay của người", asked[-1]["reply"])
        self.assertEqual(present(chat("Con tôi đang sốt", "Giờ còn nôn nữa", "Của tôi")[-1]), {"vomiting"})
        self.assertEqual(present(chat("Con tôi đang sốt", "Giờ còn nôn nữa", "Của bé")[-1]), set())


class OtherPersonSafetyTests(unittest.TestCase):
    def test_unresponsive_person_alerts(self):
        for text in ["Ba tui tự nhiên lơ mơ, gọi không tỉnh", "Má tui hôn mê rồi", "Tui mất ý thức"]:
            with self.subTest(text=text):
                self.assertTrue(chat(text)[0]["safety"]["urgent"])

    def test_negation_and_height_comparison_do_not_alert(self):
        for text in ["Con tui cao hơn mẹ rồi", "Ba tui không bị hôn mê", "Tui hơi lơ mơ buồn ngủ"]:
            with self.subTest(text=text):
                self.assertFalse(chat(text)[0]["safety"]["urgent"])


class WordingTests(unittest.TestCase):
    def test_onset_correction(self):
        rows = chat("Tôi đau đầu từ hôm qua", "À không, từ tuần trước")
        self.assertIn("tuần trước", rows[1]["facts"]["headache"]["duration"])

    def test_whole_body_ache(self):
        self.assertIn("muscle_pain", present(chat("Ê ẩm toàn thân")[0]))

    def test_feeling_hot_is_asked_not_recorded(self):
        row = chat("Tui người hơi nóng nóng")[0]
        self.assertEqual(present(row), set())
        self.assertIn("nhiệt độ", row["reply"])

    def test_medicine_question_with_symptoms(self):
        row = chat("Tui bị ho", "Uống thuốc gì được?")[-1]
        self.assertIn("không hướng dẫn chọn thuốc", row["reply"])

    def test_body_wording_from_browser_run(self):
        self.assertIn("headache", present(chat("Đầu cũng hơi nhức")[0]))
        self.assertEqual(present(chat("Mình mẩy ê ẩm, hổng ngủ được")[0]), {"muscle_pain", "restlessness"})

    def test_recalling_the_conversation_is_not_an_onset_time(self):
        row = chat("Hồi nãy tui nói đau đầu đó")[0]
        self.assertNotIn("Hồi nãy", row["reply"])

    def test_relative_time_is_worded_naturally(self):
        reply = chat("Mấy nay ngủ không được")[0]["reply"]
        self.assertNotIn("khoảng Mấy nay", reply)
        self.assertIn("mấy nay", reply)

    def test_unknown_onset_without_pending_question(self):
        reply = chat("Tôi bị đau bụng", "Tôi không nhớ bắt đầu từ khi nào")[-1]["reply"]
        self.assertNotIn("chưa hiểu", reply)

    def test_asking_what_was_already_said(self):
        for question in ["Tui còn triệu chứng gì?", "Quay lại chuyện của tui"]:
            with self.subTest(question=question):
                reply = chat("Tui bị ho", question)[-1]["reply"]
                self.assertIn("Tóm tắt dữ kiện", reply)


if __name__ == "__main__":
    unittest.main()
