"""Model intake with a stubbed provider: no network, no real key."""
import json
import os
import unittest
from unittest.mock import patch

import intake
import providers
from cloud_api import ApiReply
from app import app

ENV = {"CHAT_PROVIDER": "semantic", "ALLOW_CLOUD_CHAT": "true", "YAI_INTAKE": "true", "APP_ENV": "testing",
       "GROQ_API_KEY": "test-key", "GROQ_MODEL": "openai/gpt-oss-20b", "GROQ_BASE_URL": "https://api.groq.com/openai/v1",
       "GEMINI_API_KEY": "", "OPENROUTER_API_KEY": "", "TOKENROUTER_API_KEY": "", "YAI_INTAKE_ORDER": "",
       "YAI_INTAKE_GROQ_MODELS": "openai/gpt-oss-20b"}


def chat(*turns):
    app.testing = True
    client, rows = app.test_client(), []
    for text in turns:
        response = client.post("/api/chat", json={"message": text})
        if response.content_type.startswith("text/event-stream"):
            events = [json.loads(b[6:]) for b in response.get_data(as_text=True).split("\n\n") if b]
            reply = events[1]["content"]
        else:
            reply = response.get_json()["reply"]
        rows.append({**client.get("/api/case").get_json(), "reply": reply})
    return rows


def answer(act="health_report", findings=(), details=()):
    content = json.dumps({"act": act, "findings": [dict(zip(("code", "state", "who", "quote"), row)) for row in findings],
                          "details": [dict(zip(("field", "quote"), row)) for row in details]}, ensure_ascii=False)
    return ApiReply(200, 1.0, {"choices": [{"finish_reason": "stop", "message": {"content": content}}]})


class IntakeTest(unittest.TestCase):
    def run_turns(self, turns, replies):
        providers._failures.clear()
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=replies):
            return chat(*turns)

    def test_complaint_outside_symptom_list_is_followed_up(self):
        rows = self.run_turns(
            ["hình như tôi bị đau răng khôn", "trên hàm răng", "mới hai bữa nay"],
            [answer(findings=[("other", "unsure", "self", "đau răng khôn")]),
             answer("answer", details=[("location", "trên hàm răng")]),
             answer("answer")])
        # 28/12/2026: the swelling/swallowing question that separates urgent from routine now comes first,
        # then the place; one detail per turn as before.
        self.assertIn("sưng", rows[0]["reply"])
        self.assertIn("Răng Hàm Mặt", rows[0]["reply"])
        self.assertIn("trên hàm răng", rows[1]["reply"])
        self.assertIn("mới hai bữa nay", rows[2]["complaints"][0])

    def test_paraphrase_missed_by_dictionary_becomes_a_fact(self):
        rows = self.run_turns(["tối ngủ mắt cứ mở trao tráo tới sáng"],
                              [answer(findings=[("restlessness", "present", "self", "mắt cứ mở trao tráo tới sáng")])])
        self.assertEqual(rows[0]["facts"]["restlessness"]["state"], "present")

    def test_invented_quote_and_unknown_code_are_dropped(self):
        result = intake.decode(json.dumps({"act": "health_report", "details": [], "findings": [
            {"code": "cough", "state": "present", "who": "self", "quote": "ho ra máu"},
            {"code": "cancer", "state": "present", "who": "self", "quote": "mệt"}]}), "tôi mệt")
        self.assertEqual((result["findings"], result["rejected"]), ([], 2))

    def test_other_persons_quote_stays_out_of_self_facts(self):
        rows = self.run_turns(["bé nhà em nóng hầm hập với ói liên tục"],
                              [answer(findings=[("vomiting", "present", "self", "ói liên tục")])])
        self.assertNotIn("vomiting", [c for c, f in rows[0]["facts"].items() if f["state"] == "present"])

    def test_pain_is_not_inferred_without_words_about_the_place(self):
        rows = self.run_turns(["đứng dậy cái là xây xẩm mặt mày"],
                              [answer(findings=[("headache", "present", "self", "xây xẩm mặt mày")])])
        self.assertNotIn("headache", rows[0]["facts"])

    def test_time_fragment_and_feeling_are_not_new_complaints(self):
        rows = self.run_turns(["Tôi bị ho", "bị mấy hôm rồi"],
                              [answer(), answer(findings=[("other", "unsure", "self", "bị mấy hôm rồi")])])
        self.assertEqual(rows[1]["complaints"], [])

    def test_next_model_answers_when_the_first_is_out_of_quota(self):
        providers._failures.clear()
        models = "openai/gpt-oss-20b,openai/gpt-oss-120b"
        replies = [ApiReply(429, 1.0, failure="http_429", limits={"retry-after": "30"}),
                   answer(findings=[("restlessness", "present", "self", "thức trắng")])]
        with patch.dict(os.environ, {**ENV, "YAI_INTAKE_GROQ_MODELS": models}), \
                patch.object(intake, "api_request", side_effect=replies) as called:
            rows = chat("đêm nào cũng thức trắng")
        self.assertEqual([c.kwargs["body"]["model"] for c in called.call_args_list], models.split(","))
        self.assertEqual(rows[0]["facts"]["restlessness"]["state"], "present")
        providers._failures.clear()

    def test_swallowing_a_whole_strip_of_pills_is_urgent_without_a_model(self):
        for text in ("em lỡ uống cả vỉ thuốc ngủ rồi", "nó uống thuốc quá liều rồi"):
            with self.subTest(text=text):
                self.assertTrue(chat(text)[0]["urgent"])
        self.assertFalse(chat("em không uống quá liều đâu")[0]["urgent"])

    def test_knowledge_question_records_nothing(self):
        self.assertEqual(chat("đau dạ dày thì nên kiêng gì")[0]["facts"], {})
        self.assertIn("abdominal_pain", chat("chú đau cái bao tử quá")[0]["facts"])

    def test_wish_to_sleep_and_never_wake_is_urgent(self):
        self.assertTrue(chat("em chỉ muốn ngủ luôn đừng bao giờ thức nữa")[0]["urgent"])
        self.assertFalse(chat("em muốn ngủ một giấc cho khỏe")[0]["urgent"])

    def test_sick_child_is_sent_to_a_clinician(self):
        rows = chat("bé nhà em 2 tuổi sốt cao từ tối qua, ói mấy lần", "giờ em nên làm gì")
        for row in rows:
            self.assertIn("đi khám", row["reply"])
            self.assertIn("115", row["reply"])
        self.assertEqual(rows[-1]["facts"], {})

    def test_dose_question_and_background_condition_are_answered(self):
        rows = chat("cô có bị cao huyết áp đó giờ", "em hỏi liều á")
        self.assertIn("cao huyết áp", rows[0]["reply"])
        self.assertIn("không chỉ định thuốc", rows[1]["reply"])

    def test_greeting_and_trigger_are_answered_when_every_model_is_out(self):
        providers._failures.clear()
        down = ApiReply(429, 1.0, failure="http_429", limits={"retry-after": "30"})
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", return_value=down):
            rows = chat("alo có ai hông", "tui bị ngứa khắp người", "ăn hải sản xong là bị")
        self.assertNotIn("chưa hiểu", rows[0]["reply"])
        self.assertIn("ăn hải sản", rows[2]["reply"])
        providers._failures.clear()

    def test_chain_follows_the_measured_order_and_only_calls_free_ids(self):
        keys = {"GROQ_API_KEY": "fake", "GEMINI_API_KEY": "fake", "OPENROUTER_API_KEY": "fake", "TOKENROUTER_API_KEY": "fake",
                "GEMINI_MODEL": "gemini-3.1-flash-lite", "OPENROUTER_MODEL": "z-ai/glm-5.3:free",
                "TOKENROUTER_MODEL": "deepseek/deepseek-v4.1-flash-1214", "YAI_INTAKE_ORDER": intake.ORDER}
        with patch.dict(os.environ, {**ENV, **keys}):
            providers_used = list(dict.fromkeys(name for name, _ in intake.candidates()))
        self.assertEqual(providers_used, ["gemini", "groq", "openrouter"])  # paid TokenRouter id is left out

    def test_stroke_signs_typed_without_diacritics_are_urgent(self):
        for text in ("ba toi bi te nua nguoi, noi khong ro loi", "má tui yếu hẳn một bên tay", "em bi te nua mat"):
            with self.subTest(text=text):
                self.assertIn("115", chat(text)[0]["reply"])  # relatives are not stored on the user's case
        self.assertNotIn("115", chat("tôi nói không rõ lắm về cảm giác này")[0]["reply"])

    def test_disease_question_is_not_stored_as_a_condition(self):
        rows = chat("liệu mình có bị tiểu đường không", "má tui bị tiểu đường")
        self.assertNotIn("đang có tiểu đường", rows[0]["reply"] + rows[1]["reply"])
        self.assertIn("từng có", chat("hồi nhỏ tui bị suyễn, giờ hết lâu rồi")[0]["reply"])

    def test_cough_that_came_back_last_night_is_current(self):
        rows = chat("em bị ho mấy bữa rồi", "mà thôi em hết ho rồi", "à tối qua ho lại nữa")
        self.assertEqual(rows[-1]["facts"]["cough"]["state"], "present")

    def test_short_typing_is_understood(self):
        rows = chat("em bị sổ mũi", "e 22t", "vay e co bi j ko", "kham khoa nao", "thôi không sao đâu")
        for row in rows[1:]:
            self.assertNotIn("chưa hiểu", row["reply"])

    def test_complaint_answers_survive_a_model_outage(self):
        providers._failures.clear()
        replies = [answer(findings=[("other", "present", "self", "đau cái răng cấm")])]
        down = ApiReply(503, 1.0, failure="http_503")
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=lambda *a, **k: replies.pop() if replies else down):
            rows = chat("tui đau cái răng cấm quá", "hàm dưới bên trái", "ăn đồ lạnh là buốt")
        self.assertIn("hàm dưới bên trái", rows[1]["reply"])
        self.assertNotIn("chưa hiểu", rows[2]["reply"])
        providers._failures.clear()

    def test_no_blood_is_recorded_while_talking_about_diarrhea(self):
        rows = chat("em bị tiêu chảy", "không có máu")
        self.assertEqual(rows[1]["facts"].get("bloody_stool", {}).get("state"), "absent")

    def test_a_denial_does_not_silence_the_complaint_question(self):
        replies = [answer(findings=[("other", "present", "self", "u tai")]), answer("answer")]
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=replies):
            rows = chat("minh bi u tai may bua nay, ko sot", "ben trai")
        self.assertIn("?", rows[0]["reply"])
        self.assertIn("ben trai", rows[1]["reply"])

    def test_denial_placed_after_the_sign_is_a_denial(self):
        for text, code in (("khó thở thì không", "shortness_of_breath"), ("sốt thì không", "fever"),
                           ("đau bụng thì không", "abdominal_pain")):
            with self.subTest(text=text):
                self.assertEqual(chat(text)[0]["facts"].get(code, {}).get("state"), "absent")
        self.assertEqual(chat("khó thở thì không đỡ")[0]["facts"]["shortness_of_breath"]["state"], "present")

    def test_vomiting_blood_is_urgent_but_a_colour_is_not(self):
        for text in ("sáng nay chú ói ra máu bầm", "em bị hộc máu", "toi oi ra mau"):
            with self.subTest(text=text):
                self.assertTrue(chat(text)[0]["urgent"])
        self.assertFalse(chat("em ói ra màu vàng")[0]["urgent"])

    def test_age_in_words_and_closing_words(self):
        rows = chat("bác bị đau lưng", "bác sáu mươi mốt tuổi rồi")
        self.assertNotIn("vị trí", rows[1]["reply"])
        rows = chat("tui bị nhức đầu", "ừ", "hết rồi, cảm ơn")
        self.assertNotIn("resolved", {fact["state"] for fact in rows[-1]["facts"].values()})

    def test_classifier_between_pain_and_body_part_is_understood(self):
        for text, code in (("bác bị nhức cái lưng quá mạng", "back_pain"), ("em đau cái bụng", "abdominal_pain"),
                           ("chú đau cái đầu", "headache"), ("toi dau cai nguc", "chest_pain")):
            with self.subTest(text=text):
                self.assertEqual(chat(text)[0]["facts"].get(code, {}).get("state"), "present")

    def test_chat_summary_and_next_step_cover_everything_told(self):
        replies = [answer(), answer(findings=[("other", "present", "self", "đau răng cấm")]), answer("ask_advice"), answer("ask_result")]
        replies.reverse()
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request",
                side_effect=lambda *a, **k: replies.pop() if replies else answer("ask_result")):
            rows = chat("cô bị đau lưng", "tui đau răng cấm nữa", "giờ đi khám đâu", "tóm tắt lại giùm cô")
        self.assertIn("đau răng cấm", rows[-1]["reply"])

    def test_a_stated_age_is_confirmed(self):
        rows = chat("bác bị đau lưng", "bác sáu mươi mốt tuổi rồi")
        self.assertIn("61", rows[1]["reply"])

    def test_no_letter_guess_once_the_model_has_read_the_sentence(self):
        replies = [answer(findings=[("headache", "present", "self", "cái đầu nó cứ ong ong")])]
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=replies):
            row = chat("mà từ trưa tới giờ cái đầu nó cứ ong ong")[0]
        self.assertNotIn("nổi mụn", row["reply"])

    def test_a_guessed_cause_is_kept_when_the_model_calls_it_chat(self):
        replies = [answer(), answer("smalltalk")]
        with patch.dict(os.environ, ENV), patch.object(intake, "api_request", side_effect=replies):
            rows = chat("em bị hồi hộp", "uống cà phê nhiều chắc vậy")
        self.assertIn("uống cà phê", rows[1]["reply"])

    def test_provider_failure_keeps_offline_reply(self):
        rows = self.run_turns(["Tôi bị ho"], [ApiReply(429, 1.0, failure="http_429", limits={"retry-after": "30"})])
        self.assertEqual(rows[0]["facts"]["cough"]["state"], "present")
        providers._failures.clear()


if __name__ == "__main__":
    unittest.main()
