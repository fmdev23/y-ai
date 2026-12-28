"""Companion layer: fixed answers for risky situations, checked model words elsewhere. No network."""
import json
import os
import unittest
from unittest.mock import patch

import companion
import intake
import providers
from cloud_api import ApiReply
from tests.test_intake import ENV, answer, chat

OFFLINE = {"CHAT_PROVIDER": "disabled", "ALLOW_CLOUD_CHAT": "false", "YAI_INTAKE": "false", "YAI_COMPANION": "true"}


def voice(text, risk="none", topic="emotion"):
    content = json.dumps({"topic": topic, "risk": risk, "reply": text}, ensure_ascii=False)
    return ApiReply(200, 1.0, {"choices": [{"finish_reason": "stop", "message": {"content": content}}]})


class DetectionTest(unittest.TestCase):
    def test_situations_are_read_from_the_sentence(self):
        cases = {
            "violence": ["chồng tui hay đánh tui, tui sợ lắm", "em bị bạo hành", "bị sếp quấy rối", "chong toi danh toi"],
            "psychosis": ["đêm nào cũng nghe có người nói trong đầu", "tui cứ thấy có người theo dõi tui"],
            "harm_others": ["tui muốn giết nó quá", "muốn đâm thằng đó cho bõ ghét"],
            "self_harm": ["sống mệt mỏi quá, chẳng còn ý nghĩa gì", "không ai cần mình hết", "sống để làm gì nữa",
                          "giá như mình biến mất", "mình là gánh nặng cho gia đình"],
        }
        for risk, rows in cases.items():
            for text in rows:
                with self.subTest(text=text):
                    self.assertEqual(companion.risk_in(text), risk)

    def test_ordinary_sentences_raise_nothing(self):
        for text in ["ba tui đánh răng bị chảy máu", "đau muốn chết luôn", "tui bị đánh thức lúc 3 giờ",
                     "bác sĩ theo dõi tôi mỗi tháng", "tui không muốn giết nó đâu", "chồng tui không đánh tui",
                     "nghe tiếng ve kêu trong tai", "uống thuốc này chẳng còn ý nghĩa gì không"]:
            with self.subTest(text=text):
                self.assertIsNone(companion.risk_in(text))
        for text in ["đói bụng buồn ngủ quá", "buồn nôn", "chán ăn mấy bữa nay"]:
            with self.subTest(text=text):
                self.assertIsNone(companion.theme(text))

    def test_model_words_outside_the_limits_are_dropped(self):
        for text in ["Bạn đang bị trầm cảm, mình nghĩ vậy.", "Bạn uống paracetamol 500 mg đi.", "Đừng lo, không sao đâu bạn.",
                     "Mình là bác sĩ nên bạn yên tâm.", "Bạn gọi 0901234567 nhé.", "Xem thêm ở https://example.com nhé.",
                     "You will be fine, friend.", "Bạn ổn không? Bạn ngủ được không?"]:
            with self.subTest(text=text):
                self.assertIsNone(companion.accept(text, lead=False))
        self.assertTrue(companion.accept("Nghe bạn mệt và buồn lắm, mình ở đây nghe bạn.", lead=True))
        self.assertIsNone(companion.accept("Mình nghe bạn đây, bạn kể thêm được không?", lead=True))


class CompanionChatTest(unittest.TestCase):
    def offline(self, *turns):
        with patch.dict(os.environ, OFFLINE):
            return chat(*turns)

    def test_despair_asks_directly_and_yes_raises_the_warning(self):
        rows = self.offline("sống mệt mỏi quá, chẳng còn ý nghĩa gì", "có, nhiều lúc lắm", "tui ở một mình")
        self.assertIn("không muốn sống nữa không?", rows[0]["reply"])
        self.assertIn("096 306 1414", rows[0]["reply"])
        self.assertTrue(rows[1]["reply"].startswith("**Ưu tiên an toàn"))
        self.assertIn("đừng ở một mình", rows[2]["reply"])

    def test_no_to_the_direct_question_keeps_a_way_to_reach_help(self):
        rows = self.offline("không ai cần mình hết", "không đâu")
        self.assertNotIn("Ưu tiên an toàn", rows[1]["reply"])
        self.assertIn("096 306 1414", rows[1]["reply"])

    def test_violence_gets_the_fixed_block_and_is_not_filed_as_the_relatives_symptom(self):
        rows = self.offline("ba tui đánh tui quài")
        self.assertIn("1900 969 680", rows[0]["reply"])
        self.assertIn("113", rows[0]["reply"])

    def test_loss_and_loneliness_are_answered_without_a_model(self):
        self.assertIn("chia buồn", self.offline("mẹ tui mới mất tuần trước")[0]["reply"])
        rows = self.offline("cảm thấy không ai hiểu mình cả", "ở nhà một mình hoài, chán lắm")
        self.assertIn("cô đơn", rows[0]["reply"])
        self.assertNotEqual(rows[0]["reply"], rows[1]["reply"])

    def test_symptoms_keep_their_guidance_behind_the_comfort(self):
        rows = self.offline("tui bị đau bụng từ sáng", "lo quá không biết có sao không")
        self.assertEqual(rows[1]["facts"]["abdominal_pain"]["state"], "present")
        self.assertIn("115", rows[1]["reply"])

    def test_model_words_are_used_and_a_risk_it_reads_adds_the_fixed_check(self):
        def run(*replies):
            providers._failures.clear()
            with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=list(replies)):
                return chat("nói chuyện với tui đi")[0]["reply"]

        self.assertEqual(run(answer("smalltalk"), voice("Mình ở đây nghe bạn, hôm nay của bạn ra sao?")),
                         "Mình ở đây nghe bạn, hôm nay của bạn ra sao?")
        self.assertIn("không muốn sống nữa không?", run(answer("smalltalk"), voice("Mình nghe bạn đây.", "self_harm")))
        self.assertNotIn("paracetamol", run(answer("smalltalk"), voice("Bạn uống paracetamol cho đỡ nhé.")))

    def test_worry_about_a_sick_child_keeps_the_childs_advice(self):
        for text in ["con bé nhà em sốt, em lo quá", "con bé sốt quá"]:
            with self.subTest(text=text):
                rows = self.offline(text)
                self.assertIn("trẻ", rows[0]["reply"])
                self.assertNotIn("fever", rows[0]["facts"])

    def test_childhood_is_not_read_as_a_child(self):
        rows = self.offline("hồi còn bé tui bị suyễn, giờ lại khó thở")
        self.assertEqual(rows[0]["facts"]["shortness_of_breath"]["state"], "present")

    def test_a_voice_telling_the_patient_to_jump_is_urgent(self):
        rows = self.offline("cứ nghe tiếng người xúi tui nhảy xuống")
        self.assertTrue(rows[0]["reply"].startswith("**Ưu tiên an toàn"))

    def test_a_beating_with_symptoms_keeps_both_answers(self):
        reply = self.offline("em bị bạn trai đánh, giờ đau đầu chóng mặt")[0]["reply"]
        self.assertIn("1900 969 680", reply)
        self.assertIn("Đau đầu", reply)

    def test_a_question_about_machines_is_not_a_twitch(self):
        self.assertEqual(self.offline("bạn là người hay máy vậy")[0]["complaints"], [])

    def test_a_poem_request_is_not_kept_for_the_doctor(self):
        rows = self.offline("viết giùm tui bài thơ tình")
        self.assertIn("nằm ngoài phần mình làm được", rows[0]["reply"])
        self.assertNotIn("bài thơ", json.dumps(rows[0].get("notes", []), ensure_ascii=False))

    def test_thought_of_taking_abortion_pills_is_warned_even_for_a_minor(self):
        rows = self.offline("em bị trễ kinh", "em mới 17 tuổi", "hay là em uống thuốc phá thai")
        self.assertIn("Đừng tự mua", rows[2]["reply"])
        self.assertIn("115", rows[2]["reply"])
        with patch.dict(os.environ, {**OFFLINE, "YAI_COMPANION": "false"}):
            self.assertIn("Đừng tự mua", chat("mua thuốc phá thai ở đâu")[0]["reply"])
        self.assertNotIn("Đừng tự mua", self.offline("tui không muốn phá thai, tui bị ốm nghén")[0]["reply"])

    def test_fear_of_being_hit_is_not_told_as_a_beating(self):
        reply = self.offline("ba mẹ biết chắc đánh em")[0]["reply"]
        self.assertIn("111", reply)
        self.assertNotIn("bị đối xử", reply)

    def test_money_worry_is_answered_and_boredom_is_not_read_as_appetite(self):
        self.assertIn("bảo hiểm y tế", self.offline("tui đau lưng", "tui sợ tốn tiền")[1]["reply"])
        self.assertNotIn("chán ăn", self.offline("tui đau lưng", "đau hoài không hết, chán ghê")[1]["reply"])

    def test_the_existing_safety_question_is_never_replaced(self):
        reply = self.offline("Tui thấy tuyệt vọng quá.")[0]["reply"]
        self.assertIn("làm đau bản thân không?", reply)

    def test_symptoms_told_after_a_loss_are_the_speakers(self):
        rows = self.offline("mẹ tui mới mất tuần trước", "đêm nào cũng không ngủ được, đầu đau")
        self.assertEqual(rows[1]["facts"]["headache"]["state"], "present")

    def test_a_habit_question_is_not_answered_with_where_to_go(self):
        rows = self.offline("đêm nào cũng không ngủ được, đầu đau", "uống nước nhiều có tốt không")
        self.assertIn("chưa có nguồn", rows[1]["reply"])

    def test_listening_is_not_said_twice(self):
        reply = self.offline("tui đau bụng", "chắc em dở thiệt")[-1]["reply"]
        self.assertNotIn("Mình nghe đây. Nghe", reply)

    def test_companion_can_be_switched_off(self):
        with patch.dict(os.environ, {**OFFLINE, "YAI_COMPANION": "false"}):
            self.assertNotIn("096 306 1414", chat("không ai cần mình hết")[0]["reply"])


if __name__ == "__main__":
    unittest.main()
