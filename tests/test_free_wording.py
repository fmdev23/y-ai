"""Lỗi L-204..L-206: câu nói tự do không được rơi vào trả lời lạc đề hay bị bỏ mất triệu chứng."""
import unittest

import companion
import intake
import local_nlu
from app import app
from conversation import new_conversation
import tests  # noqa: F401 — database riêng, không gọi ra ngoài
from nlp import extract_symptoms_with_context


class FreeWordingTests(unittest.TestCase):
    def reply(self, text):
        app.testing = True
        client = app.test_client()
        client.post("/api/chat", json={"message": text}).get_data()
        return client.get("/api/case").get_json()["messages"][-1]["content"]

    def test_a_crying_baby_is_not_the_writer_being_sad(self):
        self.assertIsNone(companion.theme("thằng nhỏ nhà tui nó ọc sữa hoài, khóc ngằn ngặt"))
        self.assertEqual(companion.theme("tối nào tui cũng khóc"), "sad")
        reply = self.reply("thằng nhỏ nhà tui nó ọc sữa hoài, khóc ngằn ngặt")
        self.assertIn("kể về bé", reply)
        self.assertIn("115", reply)

    def test_a_named_place_with_unread_wording_is_asked_about(self):
        text = "cái lưng già này khom xuống là đứng lên hổng nổi"
        self.assertEqual(local_nlu.body_word(text), "lưng")
        self.assertIn("lưng", self.reply(text))
        self.assertNotIn("đang bị sao", self.reply("tui siêu âm bụng là đang hỏi thôi, siêu âm là gì?"))
        knee = self.reply("hai cái đầu gối nó kêu lụp cụp, leo thang lầu ê ẩm")
        self.assertIn("đầu gối", knee)
        self.assertNotIn("đau cơ", knee)

    def test_southern_wording_is_read_without_a_model(self):
        for text, code in (("đi đái mà nó rát như xát ớt", "burning_urination"),
                           ("ăn gì cũng thấy lợm lợm trong cuống họng", "nausea"),
                           ("người cứ ớn ớn gai gai", "chills"),
                           ("tối nằm xuống là trong ngực nó khò khè", "shortness_of_breath")):
            self.assertIn(code, extract_symptoms_with_context(text).get("confirmed", []), text)
        self.assertNotIn("burning_urination", extract_symptoms_with_context("đi đại tiện bị rát").get("confirmed", []))
        self.assertEqual(local_nlu.body_word("người cứ ớn ớn"), "")

    def test_a_stomach_story_is_followed_without_a_model(self):
        for text, code in (("đi ngoài ba bốn bận, toàn nước không à", "diarrhea"),
                           ("hổng có sốt, mà người rã rời hết trơn", "fatigue"),
                           ("cái bụng tui nó cứ réo rồi quặn từng hồi", "abdominal_pain")):
            self.assertIn(code, extract_symptoms_with_context(text).get("confirmed", []), text)
        self.assertNotIn("diarrhea", extract_symptoms_with_context("tui đi ngoài đường bị mưa").get("confirmed", []))
        self.assertNotIn("fatigue", extract_symptoms_with_context("có người ra rồi").get("confirmed", []))
        app.testing = True
        client = app.test_client()
        for text in ("cái lưng già này khom xuống là đứng lên hổng nổi", "kiểu nó cứ sao sao á"):
            client.post("/api/chat", json={"message": text}).get_data()
        self.assertNotIn("trong lòng", client.get("/api/case").get_json()["messages"][-1]["content"])

    def test_the_place_may_be_named_earlier_in_the_sentence(self):
        message = "cái bụng tui nó cứ réo rồi thắt từng hồi"
        understood = extract_symptoms_with_context(message)
        found = {"findings": [{"code": "abdominal_pain", "state": "present", "who": "self", "quote": "thắt từng hồi",
                               "intensity": 1.0}]}
        self.assertEqual(intake.add_findings(message, understood, found, new_conversation()["facts"]), ["abdominal_pain"])
        elsewhere = "chân tui thắt từng hồi"
        self.assertEqual(intake.add_findings(elsewhere, extract_symptoms_with_context(elsewhere), found, {}), [])


if __name__ == "__main__":
    unittest.main()
