"""Phiếu đưa dược sĩ và các lỗi L-095..L-132 tìm được khi chạy thật (dữ liệu giả lập)."""
import unittest

from safety import assess_safety
import intake
from tests.test_local_nlu import chat


def flags(text, **case):
    return assess_safety(text, {"confirmed_symptoms": [], "denied_symptoms": [], **case})["flags"]


class PharmacyNoteTests(unittest.TestCase):
    def test_note_restates_patient_and_asks_once(self):
        first, second = chat("Tôi bị đau họng ho khan 2 ngày nay, không có thời gian đi bác sĩ, muốn ra tiệm mua thuốc",
                             "22 tuổi, không dị ứng, không bệnh nền, chưa uống gì")
        self.assertIn("Đang bị: đau họng", first["reply"])
        self.assertIn("2 ngày nay", first["reply"])
        self.assertIn("không chọn thuốc hay liều", first["reply"])
        for line in ("Tuổi: 22", "Dị ứng thuốc: không", "Bệnh nền: không", "chưa dùng gì"):
            self.assertIn(line, second["reply"])

    def test_medicine_already_taken_is_listed_and_does_not_date_the_symptom(self):
        rows = chat("Em bị nhức đầu sổ mũi từ chiều qua", "mua thuốc gì uống cho mau khỏi", "sáng nay uống một viên panadol rồi")
        self.assertIn("đã uống: sáng nay uống một viên panadol", rows[-1]["reply"])
        self.assertIn("từ chiều qua", rows[-1]["reply"])
        self.assertNotIn("thời gian: sáng nay", rows[-1]["reply"])

    def test_buying_for_a_child_does_not_give_the_buyer_the_fever(self):
        row = chat("Bé nhà tôi 8 tháng bị sốt, tôi ra mua thuốc hạ sốt cho bé")[0]
        self.assertIn("người nhà", row["reply"])
        self.assertNotIn("fever", row["facts"])

    def test_relative_without_possessive_gets_a_relative_note(self):
        row = chat("Mua thuốc cho bà ngoại 80 tuổi bị chóng mặt mất ngủ")[0]
        self.assertIn("người nhà", row["reply"])
        self.assertEqual(row["facts"], {})

    def test_cancelling_stops_the_note(self):
        rows = chat("Tui bị đau bụng, muốn mua thuốc", "thôi khỏi mua, để mai đi khám")
        self.assertIn("dừng phiếu", rows[1]["reply"])
        self.assertNotIn("Đang bị", rows[1]["reply"])

    def test_late_period_asks_for_a_pregnancy_test_first(self):
        row = chat("Em bị trễ kinh 2 tuần, đau bụng dưới, có nên mua thuốc uống không")[0]
        self.assertIn("thử thai", row["reply"])

    def test_age_said_beside_a_medicine_phrase_reaches_the_note(self):
        for said in ("tôi 35 tuổi, dị ứng penicillin, chưa uống thuốc gì", "tôi 35 tuổi, uống thuốc gì được"):
            with self.subTest(said=said):
                reply = chat("tôi bị đau họng", said, "soạn phiếu cho dược sĩ")[-1]["reply"]
                self.assertIn("Tuổi: 35", reply)

    def test_rat_is_not_read_as_rat_very(self):
        reply = chat("tôi bị đau họng rát", "soạn phiếu cho dược sĩ")[-1]["reply"]
        self.assertNotIn("rõ hoặc nặng", reply)

    def test_complaint_is_kept_when_the_sentence_asks_what_to_buy(self):
        for said, word in (("đau răng quá ra tiệm mua thuốc gì được", "đau răng"),
                           ("nhức cái vai ghê, mua miếng dán gì được", "nhức vai")):
            with self.subTest(said=said):
                self.assertIn(word, chat(said)[0]["reply"])

    def test_bare_feeling_is_not_a_second_complaint(self):
        conv = {"facts": {}, "turn_count": 1}
        read = {"act": "health_report", "details": [],
                "findings": [{"code": "other", "state": "present", "who": "self", "quote": "rát"}]}
        intake.update_complaints("đau họng rát", conv, read, coded=True)
        self.assertEqual(conv["complaints"], [])

    def test_no_note_for_self_harm_or_past_purchase(self):
        self.assertNotIn("Đọc hoặc đưa đoạn này", chat("Chán sống quá muốn mua thuốc ngủ uống cho chết")[0]["reply"])
        self.assertNotIn("Đọc hoặc đưa đoạn này", chat("Tôi mới mua thuốc uống rồi mà vẫn ho")[0]["reply"])

    def test_emergency_never_sends_the_patient_to_a_pharmacy(self):
        row = chat("Đau ngực khó thở vã mồ hôi, bán cho tôi thuốc đi")[0]
        self.assertTrue(row["urgent"])
        self.assertIn("Đừng ra nhà thuốc", row["reply"])


class LiveRoundSafetyTests(unittest.TestCase):
    def test_emergencies_found_in_live_conversations(self):
        for text in ("giờ tự nhiên khó thở quá, tím môi rồi", "giờ thấy môi với lưỡi sưng lên, khó nuốt",
                     "tôi bị sốt 3 ngày, chảy máu chân răng"):
            with self.subTest(text=text):
                self.assertTrue(flags(text))
        self.assertIn("fever_with_bleeding", flags("chảy máu cam nữa", resolved_symptoms=["fever"]))

    def test_common_lookalikes_stay_quiet(self):
        for text in ("cổ họng sưng đau, khó nuốt", "đánh răng hay chảy máu chân răng", "không sốt, chỉ chảy máu cam"):
            with self.subTest(text=text):
                self.assertEqual(flags(text), [])


if __name__ == "__main__":
    unittest.main()
