"""Lớp hiểu hội thoại (dialogue.py) với model giả lập: gắn đúng chuyện, không bịa, không che cảnh báo."""
import json
import os
import threading
import time
import unittest
from unittest.mock import patch

import dialogue
import intake
import providers
from app import app
from cloud_api import ApiReply
from tests.test_intake import ENV

ON = {**ENV, "YAI_DIALOGUE": "true"}


def said(intent="report", new=(), details=(), say="", ask=None, topic="", warning="none", risk="none", danger=(), changed=()):
    content = {"meaning": "", "intent": intent,
               "new": [{"state": "present", "who": "self", **dict(zip(("ref", "code", "kind", "quote", "state"), row))} for row in new],
               "details": [dict(zip(("problem", "field", "quote"), row)) for row in details], "changed": [dict(zip(("problem", "state", "quote"), row)) for row in changed],
               "warning_answer": warning, "topic": topic, "say": say,
               "ask": dict(zip(("problem", "field", "text"), ask or ("", "none", ""))), "risk": risk, "danger": list(danger)}
    return ApiReply(200, 1.0, {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(content, ensure_ascii=False)}}]})


class DialogueTest(unittest.TestCase):
    def setUp(self):
        providers._failures.clear()
        intake._slow.clear()
        app.testing = True  # without it the chat limit (60 a minute) refuses the later tests
        self.client = app.test_client()

    def turn(self, text, reply, env=ON):
        providers._failures.clear()  # a model another test left hanging must not put this one on cooldown
        with patch.dict(os.environ, env), patch.object(intake, "api_request", side_effect=reply if callable(reply) else [reply] * 4):
            response = self.client.post("/api/chat", json={"message": text})
        if response.content_type.startswith("text/event-stream"):
            rows = [json.loads(b[6:]) for b in response.get_data(as_text=True).split("\n\n") if b]
            return {**rows[0], "reply": rows[1]["content"]}
        return response.get_json()

    def card(self, case, name):
        return {d["label"]: d["value"] for row in case["complaint_cards"] if name in row["name"] for d in row["details"]}

    def test_a_new_ache_the_model_folds_into_the_old_one_is_still_its_own(self):
        self.turn("hai hôm nay tôi đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        data = self.turn("toi con bi dau lung ben trai tu sang nay", said(
            intent="answer", details=[("s:headache", "location", "lung ben trai"), ("s:headache", "onset", "tu sang nay")]))
        self.assertIn("đau lưng", data["reply"])
        facts = self.client.get("/api/case").get_json()["summary_text"]
        self.assertIn("Đau lưng: Đang có", facts)
        self.assertNotIn("Vị trí đau đầu", facts)
        self.assertIn("Khởi phát đau lưng", facts)

    def test_a_spread_of_the_same_ache_does_not_open_a_second_one(self):
        self.turn("hai hôm nay tôi đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        self.turn("nó lan xuống lưng", said(intent="answer", details=[("s:headache", "associated", "lan xuống lưng")]))
        self.assertNotIn("Đau lưng", self.client.get("/api/case").get_json()["summary_text"])

    def test_what_is_told_about_a_matter_that_comes_back_is_kept(self):
        self.turn("tôi thấy tức ngực rồi hết", said(new=[("n1", "chest_pain", "chest", "tức ngực")]))
        self.turn("giờ thì bình thường rồi", said(intent="correct", changed=[("s:chest_pain", "resolved", "bình thường rồi")]))
        self.turn("lâu lâu cũng bị vậy, cả tháng nay rồi", said(
            intent="answer", changed=[("s:chest_pain", "present", "cũng bị vậy")],
            details=[("s:chest_pain", "onset", "cả tháng nay rồi")]))
        self.assertIn("cả tháng nay", self.client.get("/api/case").get_json()["summary_text"])

    def test_a_long_standing_illness_is_not_filed_as_a_sign_of_the_ache(self):
        self.turn("tôi bị đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        self.turn("tôi 60 tuổi, có cao huyết áp", said(intent="answer", details=[("s:headache", "associated", "cao huyết áp")]))
        summary = self.client.get("/api/case").get_json()["summary_text"]
        self.assertIn("Bệnh nền bạn cho biết: cao huyết áp", summary)
        self.assertNotIn("kèm theo", summary.lower())

    def test_a_bare_time_goes_to_the_matter_just_asked_about(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        self.turn("tôi bị đau bụng", said(new=[("n1", "abdominal_pain", "stomach", "đau bụng")],
                                           ask=("n1", "onset", "Bạn đau bụng từ lúc nào?")))
        case = self.turn("từ sáng nay", said("answer", details=[("s:abdominal_pain", "onset", "từ sáng nay")]))
        self.assertEqual(case["facts"]["abdominal_pain"]["duration"], "từ sáng nay")
        self.assertNotIn("bắt đầu", self.card(case, "răng"))

    def test_nothing_the_patient_did_not_say_is_written(self):
        case = self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")],
                                                        details=[("n1", "onset", "ba ngày nay"), ("c:9", "location", "răng")]))
        self.assertNotIn("bắt đầu", self.card(case, "răng"))

    def test_advice_the_model_makes_up_is_not_shown(self):
        row = self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")],
                                                       say="Bạn uống paracetamol 500 mg là khỏi."))
        self.assertNotIn("paracetamol", row["reply"])
        self.assertIn("Răng Hàm Mặt", row["reply"])

    def test_a_yes_to_the_warning_signs_is_advised_the_same_day(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        row = self.turn("má bên trái sưng, cổ thì không", said("answer", warning="none"))
        self.assertIn("ngay trong hôm nay", row["reply"])

    def test_a_model_warning_still_takes_the_rules_route(self):
        row = self.turn("tự nhiên cái người nó kỳ lắm", said(danger=[{"kind": "stroke", "who": "self",
                                                                      "quote": "cái người nó kỳ lắm"}]))
        self.assertTrue(row["urgent"])
        self.assertIn("115", row["reply"])

    def test_when_no_model_answers_a_short_detail_stays_with_the_question(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        self.turn("không sưng gì", said("answer", warning="no"))
        self.turn("tôi bị đau bụng", said(new=[("n1", "abdominal_pain", "stomach", "đau bụng")],
                                           ask=("n1", "onset", "Bạn đau bụng từ lúc nào?")))
        case = self.turn("từ hồi tối qua", ApiReply(429, 1.0, failure="http_429"))
        self.assertIn("tối qua", case["facts"]["abdominal_pain"].get("duration", ""))
        self.assertNotIn("bắt đầu", self.card(case, "răng"))

    def test_hung_models_do_not_outlast_the_reply_budget(self):
        release = threading.Event()

        def hang(*args, **kwargs):
            release.wait(15)
            return ApiReply(None, 15000, failure="timeout")

        self.turn("chào bạn", hang)
        started = time.monotonic()
        row = self.turn("tui bị ho từ sáng", hang, {**ON, "YAI_REPLY_SECONDS": "2"})
        self.assertLess(time.monotonic() - started, 3.5)
        release.set()
        time.sleep(0.5)  # let the abandoned calls finish before the next test
        self.assertLess(time.monotonic() - started, 3.5)
        self.assertEqual(row["facts"]["cough"]["state"], "present")

    def test_mentioning_a_relative_in_passing_is_not_a_report_about_them_nor_a_crisis(self):
        self.turn("chân em bị sưng", said(new=[("n1", "swollen_legs", "swelling", "chân em bị sưng")]))
        row = self.turn("hổm rày đi nhiều, cũng chẳng để ý, chắc từ bữa đám cưới chị em tới giờ",
                        said("answer", details=[("s:swollen_legs", "onset", "từ bữa đám cưới chị em tới giờ")]))
        self.assertNotIn("tự làm đau", row["reply"])
        self.assertIn("swollen_legs", row["facts"], row["reply"])
        self.assertIn("đám cưới", row["facts"]["swollen_legs"].get("duration", ""))

    def test_a_loose_description_is_not_filed_as_a_new_complaint(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        case = self.turn("bên trái thôi, bên kia bình thường",
                         said("answer", new=[("n1", "other", "general", "bên trái thôi, bên kia bình thường")]))
        self.assertEqual(len(case["complaint_cards"]), 1)

    def test_what_eases_and_what_worsens_land_in_their_own_places(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        case = self.turn("ngậm nước muối thì đỡ", said("answer", details=[("c:0", "kind_of_feeling", "ngậm nước muối")]))
        self.assertIn("thì đỡ", self.card(case, "răng").get("tăng/giảm khi", ""))
        case = self.turn("từ hôm qua, ăn đồ lạnh là nhức hơn", said("answer", details=[
            ("c:0", "onset", "từ hôm qua"), ("c:0", "associated", "ăn đồ lạnh là nhức hơn")]))
        self.assertIn("hôm qua", self.card(case, "răng").get("bắt đầu", ""))
        self.assertIn("đồ lạnh", self.card(case, "răng").get("tăng/giảm khi", ""))

    def test_con_is_the_patient_unless_a_relative_is_named(self):
        content = said(new=[("n1", "other", "stomach", "bao tử nó cồn cào")])
        body = content.data["choices"][0]["message"]
        body["content"] = body["content"].replace('"who": "self"', '"who": "other"')
        case = self.turn("con thấy bao tử nó cồn cào", content)
        self.assertEqual(len(case["complaint_cards"]), 1)

    def test_questions_about_the_app_are_answered_from_the_record_without_a_model(self):
        self.turn("tôi bị đau răng khôn từ tối qua", said(new=[("n1", "other", "tooth", "đau răng khôn")],
                                                          details=[("n1", "onset", "từ tối qua")]))
        calls = []
        for asked, expected in (("máy này làm được gì vậy", "không phải bác sĩ"), ("bạn vừa ghi gì vậy", "răng khôn"),
                                ("nãy tôi nói đau từ khi nào ấy nhỉ", "từ tối qua")):
            self.assertIn(expected, self.turn(asked, lambda *a, **k: calls.append(1))["reply"])
        self.assertFalse(calls)
        for told in ("mấy nay làm gì cũng mệt", "may nay lam gi cung met", "nãy tôi bảo vợ mua thuốc mà không đỡ"):
            self.assertIsNone(dialogue.quick_answer(told, {}))

    def test_a_new_complaint_is_not_a_yes_to_the_warning_question_and_a_bare_time_is_not_a_complaint(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")]))
        case = self.turn("tôi còn bị đau bụng nữa", said(new=[("n1", "abdominal_pain", "abdomen", "đau bụng")], warning="yes",
                                                         say="Bạn có đau bụng được rồi."))
        self.assertNotIn("ngay trong hôm nay", case["reply"])
        self.assertNotIn("được rồi", case["reply"])
        case = self.turn("đau từ sáng nay", said("answer", new=[("n1", "other", "general", "đau từ sáng nay")]))
        self.assertEqual(len(case["complaint_cards"]), 1)
        self.assertEqual(self.card(case, "răng"), {})
        self.assertIn("đau bụng (bắt đầu: từ sáng nay)", case["reply"].lower())

    def test_a_question_is_answered_not_filed_and_a_restatement_is_not_a_place(self):
        self.turn("tôi bị đau răng khôn", said(new=[("n1", "other", "tooth", "đau răng khôn")],
                                               details=[("n1", "location", "tôi bị đau răng khôn")]))
        case = self.turn("có thể nhổ không", said("answer", details=[("c:0", "associated", "có thể nhổ không")]))
        self.assertEqual(self.card(case, "răng"), {})
        self.assertIn("Răng Hàm Mặt", case["reply"])

    def test_a_time_alone_is_kept_medicine_is_filed_and_no_warning_is_the_models_own(self):
        self.turn("tôi thấy người ê ẩm", said(new=[("n1", "other", "general", "người ê ẩm")]))
        case = self.turn("từ hôm qua tới giờ", said("answer"))
        self.assertIn("bắt đầu: từ hôm qua", case["reply"])
        case = self.turn("có uống panadol rồi mà chưa đỡ", said("answer", details=[("c:0", "associated", "có uống panadol rồi mà chưa đỡ")],
                                                                say="Nếu méo miệng thì gọi cấp cứu ngay."))
        self.assertIn("đã dùng: có uống panadol", case["reply"])
        self.assertNotIn("méo miệng", case["reply"])
        case = self.turn("thôi, tôi không muốn kể nữa", said())
        self.assertIn("không hỏi nữa", case["reply"])

    def test_nothing_is_asked_about_a_matter_that_is_over_and_a_vivid_word_stays_in_the_name(self):
        case = self.turn("đầu cứ ong ong", said(new=[("n1", "other", "head", "đầu cứ ong ong")]))
        self.assertIn("ong ong", case["complaint_cards"][0]["name"])
        case = self.turn("giờ hết rồi", said("answer", changed=[("c:0", "resolved", "hết rồi")], topic="c:0",
                                             ask=("c:0", "onset", "Đầu ong ong từ khi nào?")))
        self.assertNotIn("?", case["reply"])

    def test_what_changes_a_matter_is_not_a_new_one_and_a_place_is_kept(self):
        case = self.turn("cổ tay phải tôi đau mấy nay", said(new=[("n1", "joint_pain", "joint", "cổ tay phải tôi đau")]))
        self.assertIn("cổ tay phải", case["reply"])
        case = self.turn("nam nghi thi do", said("answer", new=[("n1", "painful_urination", "urine", "nam nghi thi do")]))
        self.assertNotIn("tiểu", case["reply"])
        self.assertIn("đỡ khi: nam nghi thi do", case["reply"])
        case = self.turn("đói là đau nhiều hơn", lambda *a, **k: ApiReply(429, 1.0, None, failure="http_429"))
        self.assertIn("tăng khi: đói là đau nhiều hơn", case["reply"])

    def test_without_a_model_what_is_told_mid_conversation_still_finds_its_matter(self):
        down = lambda *a, **k: ApiReply(429, 1.0, None, failure="http_429")
        self.turn("tôi bị đau bụng, ói hai lần", said(new=[("n1", "abdominal_pain", "abdomen", "đau bụng"),
                                                          ("n2", "vomiting", "gi", "ói hai lần")]))
        for told, expected in (("ói ra toàn đồ ăn", "nôn mửa (kèm theo: ói ra toàn đồ ăn)"),
                               ("chắc do hôm qua ăn hải sản", "chắc do hôm qua ăn hải sản")):
            self.assertIn(expected, self.turn(told, down)["reply"].lower())
        self.assertIsNone(dialogue.local_reading("mẹ tôi cũng bị đau bụng", {"complaints": [], "facts": {}, "turn_count": 1}, {}))

    def test_a_condition_is_not_a_medicine_and_pain_on_swallowing_stays_with_the_throat(self):
        self.turn("tôi bị đau họng", said(new=[("n1", "sore_throat", "throat", "đau họng")]))
        case = self.turn("tôi có cao huyết áp", said("answer", details=[("s:sore_throat", "medicine", "cao huyết áp")]))
        self.assertIn("kèm theo: cao huyết áp", case["reply"])
        case = self.turn("nuốt nước bọt thấy rát", said("answer", new=[("n1", "difficulty_swallowing", "throat", "nuốt nước bọt thấy rát")]))
        self.assertNotIn("khó nuốt", case["reply"].split("Đã ghi:")[-1].split("\n")[0])
        self.assertIn("tăng khi: nuốt nước bọt thấy rát", case["reply"])
        self.assertIn("đau họng", self.turn("bác nhớ con kể gì nãy giờ không", lambda *a, **k: self.fail())["reply"].lower())

    def test_the_time_and_place_the_model_left_out_are_read_by_the_rules(self):
        case = self.turn("toi bi dau lung ben trai tu sang nay", said(new=[("n1", "back_pain", "back", "dau lung")]))
        fact = case["facts"]["back_pain"]
        self.assertIn("sang nay", fact.get("duration", ""))
        self.assertIn("ben trai", fact.get("location", ""))

    def test_with_two_new_matters_no_time_is_guessed_for_either(self):
        case = self.turn("tôi đau bụng và bị ho từ sáng nay", said(new=[("n1", "abdominal_pain", "stomach", "đau bụng"),
                                                                       ("n2", "cough", "resp", "bị ho")]))
        self.assertFalse(any(case["facts"][code].get("duration") for code in ("abdominal_pain", "cough")))

    def test_without_accents_a_body_part_needs_a_word_beside_it(self):
        for text, parts in (("toi bi dau bung", {"bụng"}), ("dau nua dau ben trai", {"đầu"}), ("rang dau qua", {"răng"}),
                            ("da duoc vai ngay, co sot khong", set()), ("dau co tay", {"cổ", "tay"}),
                            ("đau đầu và cổ", {"đầu", "cổ"})):
            self.assertEqual(dialogue._body_parts(text), parts, text)

    def test_accents_put_back_by_the_model_do_not_lose_the_matter(self):
        self.turn("tôi bị đau họng", said(new=[("n1", "sore_throat", "throat", "đau họng")]))
        case = self.turn("toi con bi dau lung ben trai tu sang nay",
                         said(new=[("n1", "back_pain", "back", "đau lưng bên trái tu sang nay")],
                              details=[("n1", "onset", "tu sang nay")]))
        self.assertIn("sang nay", case["facts"]["back_pain"].get("duration", ""))
        self.assertFalse(case["facts"]["sore_throat"].get("duration"))

    def test_details_of_a_matter_that_was_not_taken_go_nowhere_else(self):
        self.turn("tôi bị đau họng", said(new=[("n1", "sore_throat", "throat", "đau họng")]))
        case = self.turn("từ sáng nay tôi mệt", said(new=[("n1", "fatigue", "general", "không ai nói câu này")],
                                                     details=[("n1", "onset", "từ sáng nay")]))
        self.assertFalse(case["facts"]["sore_throat"].get("duration"))

    def test_a_time_copied_with_the_whole_sentence_is_trimmed_to_the_time(self):
        case = self.turn("hai hôm nay tôi đau đầu", said(new=[("n1", "headache", "head", "đau đầu")],
                                                        details=[("n1", "onset", "hai hôm nay tôi đau đầu")]))
        self.assertEqual(case["facts"]["headache"]["duration"], "hai hôm nay")

    def test_a_matter_the_model_missed_still_gets_its_time_and_place(self):
        self.turn("tôi bị đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        case = self.turn("toi con bi dau lung ben trai tu sang nay", said())
        fact = case["facts"]["back_pain"]
        self.assertIn("sang nay", fact.get("duration", ""))
        self.assertIn("ben trai", fact.get("location", ""))
        self.assertFalse(case["facts"]["headache"].get("duration"))

    def test_words_about_the_new_matter_are_not_filed_under_the_old_one(self):
        self.turn("tôi bị đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        case = self.turn("thêm đau họng, nuốt nước bọt thấy rát",
                         said(new=[("n1", "sore_throat", "throat", "thêm đau họng, nuốt nước bọt thấy rát")],
                              details=[("s:headache", "associated", "đau họng, nuốt nước bọt thấy rát")]))
        self.assertFalse(case["facts"]["headache"].get("associated"))
        self.assertIn("nuốt", str(case["facts"]["sore_throat"]))

    def test_a_denial_the_model_lists_as_a_matter_is_noted_and_not_copied_elsewhere(self):
        self.turn("tôi bị đau đầu", said(new=[("n1", "headache", "head", "đau đầu")]))
        case = self.turn("ko sot", said(new=[("n1", "fever", "general", "ko sot", "absent")]))
        self.assertEqual(case["facts"]["fever"]["state"], "absent")
        self.assertFalse(case["facts"]["headache"].get("associated"))
        self.assertIn("không có", case["reply"])

    def test_a_denial_of_something_else_is_not_a_yes_to_the_warning_question(self):
        asked = "Mắt có nhìn mờ đi, đau nhiều, sợ ánh sáng, hoặc có vật hay hóa chất bắn vào không?"
        self.assertFalse(intake._model_yes("ko sot", asked, "nhìn đèn là chói mắt"))
        # Said with "không" and still a yes: it is a sign the patient has, not one denied.
        self.assertTrue(intake._model_yes("không nuốt được nước miếng", "Có khó nuốt hay chảy nước dãi không?", "đau họng"))

    def test_a_long_standing_illness_is_kept_for_the_summary_not_filed_under_an_ache(self):
        self.turn("tôi bị đau lưng", said(new=[("n1", "back_pain", "back", "đau lưng")]))
        case = self.turn("tôi 60 tuổi, có cao huyết áp",
                         said(details=[("s:back_pain", "associated", "tôi 60 tuổi, có cao huyết áp")]))
        self.assertFalse(case["facts"]["back_pain"].get("associated"))
        self.assertIn("cao huyết áp", self.client.get("/api/case").get_json()["summary_text"])

    def test_a_named_illness_is_recorded_when_the_model_is_on(self):
        case = self.turn("tôi bị viêm phế quản", said())
        self.assertIn("viêm phế quản", str(case["reported_conditions"]).lower())

    def test_an_amount_alone_is_not_something_that_comes_with_the_matter(self):
        case = self.turn("con cũng sụt mấy ký", said(new=[("n1", "weight_loss", "general", "sụt mấy ký")],
                                                     details=[("n1", "associated", "mấy ký")]))
        self.assertFalse(case["facts"]["weight_loss"].get("associated"))

    def test_questions_with_a_sourced_answer_are_not_taken_over(self):
        for text, expected in (("uống paracetamol mấy viên", "không chỉ định thuốc"),
                               ("uống thuốc gì được", "không hướng dẫn chọn thuốc"), ("viêm họng là gì", "nhs.uk"),
                               ("huyết áp đo được 160/100", "ngưỡng")):
            self.client = app.test_client()
            self.assertIn(expected, self.turn(text, said())["reply"], text)

    def test_off_switch_keeps_the_older_route(self):
        with patch.dict(os.environ, {**ENV, "YAI_DIALOGUE": "false"}):
            self.assertFalse(dialogue.active())


if __name__ == "__main__":
    unittest.main()
