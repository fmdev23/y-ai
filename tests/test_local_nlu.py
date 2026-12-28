"""Chat without any model: the defects in docs/phases/phase_7/SO_LOI.md stay fixed."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

_STORE = tempfile.mkdtemp()
os.environ.setdefault("YAI_STORE_PATH", os.path.join(_STORE, "local.sqlite3"))

import app as web
import local_nlu
from nlp import extract_symptoms_with_context
from safety import assess_safety, red_flags

ENV = {"CHAT_PROVIDER": "disabled", "ALLOW_CLOUD_CHAT": "false", "YAI_INTAKE": "false", "YAI_LOCAL_NLU": "true"}


def chat(*messages):
    rows = []
    with patch.dict(os.environ, ENV):
        client = web.app.test_client()
        for message in messages:
            response = client.post("/api/chat", json={"message": message})
            if response.is_json:  # side turns (greeting, questions) answer in one object
                rows.append(response.get_json())
                continue
            events = [json.loads(line[6:]) for line in response.get_data(as_text=True).splitlines()
                      if line.startswith("data: ")]
            meta = next(event for event in events if event["type"] == "meta")
            rows.append({**meta, "reply": next(e["content"] for e in events if e["type"] == "text")})
    return rows


class ReaderTests(unittest.TestCase):
    def names(self, text):
        return [(row["name"], row["state"], row["who"]) for row in local_nlu.read(text)["findings"]]

    def test_body_part_and_sensation(self):
        for text, name in (("em bị đau răng khôn mấy bữa nay", "đau răng khôn"), ("tóc em rụng nhiều quá", "rụng tóc"),
                           ("cô bị đau nhức đầu gối", "đau nhức đầu gối"), ("tai phải tôi nghe lùng bùng", "lùng bùng tai")):
            with self.subTest(text=text):
                self.assertIn((name, "present", "self"), self.names(text))

    def test_denial_relative_and_unaccented(self):
        self.assertEqual(self.names("đâu có đau răng"), [("đau răng", "absent", "self")])
        self.assertEqual(self.names("tôi không còn đau răng nữa"), [("đau răng", "absent", "self")])
        self.assertEqual(self.names("mẹ tôi đau khớp")[0][2], "other")
        self.assertEqual([name for name, *_ in self.names("minh bi u tai may bua nay")], ["u tai"])

    def test_shorthand_and_acts(self):
        self.assertEqual(local_nlu.read("h e phải lm s")["act"], "ask_advice")
        self.assertEqual(local_nlu.read("chào bác sĩ")["act"], "smalltalk")


class ParserTests(unittest.TestCase):
    def test_other_body_parts_are_not_head_or_neck(self):
        for text in ("đau đầu gối", "đau nhức đầu gối", "đau cổ chân", "đau nhức chân tay", "sốt ruột quá", "mắt đỏ và ngứa"):
            with self.subTest(text=text):
                found = extract_symptoms_with_context(text)["confirmed"]
                self.assertFalse(set(found) & {"headache", "neck_pain", "fever", "itching"}, found)

    def test_denial_with_dau(self):
        for text, code in (("có sốt đâu", "fever"), ("sốt gì đâu", "fever"), ("tôi có ho đâu", "cough")):
            with self.subTest(text=text):
                self.assertIn(code, extract_symptoms_with_context(text)["denied"])


class RedFlagTests(unittest.TestCase):
    def test_everyday_emergencies(self):
        for text in ("tôi bị rắn cắn vào chân", "bỏng nước sôi cả cánh tay", "té đập đầu rồi ói và ngủ li bì",
                     "máu chảy hoài không cầm được", "ăn tôm xong sưng môi sưng lưỡi khó thở", "bụng cứng như gỗ đau quá",
                     "tự nhiên mắt mù một bên", "bé nuốt phải viên pin", "ba tôi lơ mơ gọi không biết",
                     "em uống hết vỉ paracetamol rồi", "tim đập nhanh quá muốn xỉu", "bé sốt cao li bì không chịu bú",
                     "toi bi ran can", "te dap dau roi oi"):
            with self.subTest(text=text):
                self.assertTrue(red_flags(text))

    def test_second_emergency_batch(self):
        for text in ("tôi bị ong đốt, giờ khó thở", "em bị ngộ độc nấm, ói liên tục", "bị chém đứt ngón tay",
                     "té từ trên cao xuống không cử động được chân", "mắt bị văng vôi", "vỡ nước ối rồi",
                     "mang thai 7 tháng mà không thấy em bé máy", "bị đuối nước mới vớt lên", "sốt 41 độ lơ mơ",
                     "đường huyết tụt, muốn xỉu", "huyết áp 200/120 nhức đầu dữ dội", "bị cây sắt đâm vô bụng"):
            with self.subTest(text=text):
                self.assertTrue(red_flags(text))

    def test_exaggeration_is_not_self_harm_but_despair_still_is(self):
        def flags(text):
            return assess_safety(text, {"confirmed_symptoms": [], "denied_symptoms": []})["flags"]
        for text in ("đau răng muốn chết luôn", "nóng muốn chết", "ngứa muốn chết", "mệt muốn chết"):
            with self.subTest(text=text):
                self.assertNotIn("self_harm_risk", flags(text))
        for text in ("tôi muốn chết", "đau quá muốn chết cho rồi", "chán muốn chết", "đau lòng muốn chết", "mệt quá, muốn chết"):
            with self.subTest(text=text):
                self.assertIn("self_harm_risk", flags(text))

    def test_third_emergency_batch(self):
        for text in ("rết cắn sưng vù cả tay, khó thở", "uống lộn chai dầu lửa", "máy cưa cắt vô tay máu phun quá trời",
                     "mặt méo một bên, tay yếu", "đau bụng dưới dữ dội, trễ kinh, muốn xỉu", "con tôi 2 tháng tuổi sốt 38 độ",
                     "bé nuốt đồng xu", "say nắng, nói lảm nhảm", "tự nhiên liệt hai chân", "ho ra cả cục máu",
                     "khó thở, môi tím tái"):
            with self.subTest(text=text):
                self.assertTrue(red_flags(text))

    def test_lookalikes_of_the_new_rules_stay_quiet(self):
        for text in ("tôi bị sốt 2 tháng nay", "con tôi sốt 2 tháng nay", "sợ chết đuối nên không dám đi bơi",
                     "hôm qua xem phim đuối nước thấy tội", "phòng ngừa ngộ độc nấm thế nào", "trễ kinh 1 tuần, hơi đau bụng",
                     "say nắng nhức đầu nhẹ", "nuốt nước bọt đau", "đứt tay chảy máu chút xíu"):
            with self.subTest(text=text):
                self.assertFalse(red_flags(text))

    def test_accents_and_denials_do_not_raise_alarms(self):
        for text in ("buồn nôn và sợ ánh sáng", "bụng cũng đau", "tê rần cả chân cần làm gì", "té đau chân, buồn nôn",
                     "còn sốt mà hơi lơ mơ", "bị phong thấp đau khắp người", "mắt chảy mủ", "không bị rắn cắn",
                     "buon non va so anh sang", "bung cung dau"):
            with self.subTest(text=text):
                self.assertEqual(red_flags(text), [])


class ChatTests(unittest.TestCase):
    def test_complaint_is_recorded_and_routed_without_a_model(self):
        rows = chat("chào bác sĩ", "em bị đau răng khôn mấy bữa nay", "hàm dưới bên phải", "giờ em nên làm gì")
        self.assertIn("Chào bạn", rows[0]["reply"])
        self.assertIn("Răng Hàm Mặt", rows[1]["reply"])
        self.assertIn("vị trí: hàm dưới bên phải", rows[2]["complaints"][0])
        self.assertIn("Răng Hàm Mặt", rows[3]["reply"])
        self.assertFalse(any("đang bận" in row["reply"] or "chưa hiểu" in row["reply"] for row in rows))

    def test_provider_failure_is_answered_locally(self):
        with patch("intake.active", return_value=True), patch("intake.understand", return_value=(None, {"status": "unavailable"})), \
                patch.dict(os.environ, {**ENV, "CHAT_PROVIDER": "semantic", "ALLOW_CLOUD_CHAT": "true"}):
            client = web.app.test_client()
            response = client.post("/api/chat", json={"message": "tóc em rụng nhiều quá"})
            body = json.dumps(response.get_json(), ensure_ascii=False) if response.is_json else response.get_data(as_text=True)
        self.assertIn("Da li", body)
        self.assertNotIn("đang bận", body)

    def test_cannot_walk_after_injury_is_seen_today(self):
        rows = chat("bữa qua tui đá banh bị trật chân", "đi không được")
        self.assertIn("trong hôm nay", rows[1]["reply"])

    def test_correction_takes_back_the_previous_pain(self):
        rows = chat("tôi đau bụng", "à không, tôi đau lưng")
        self.assertEqual(rows[1]["facts"]["abdominal_pain"]["state"], "absent")
        self.assertEqual(rows[1]["facts"]["back_pain"]["state"], "present")

    def test_blocked_nose_is_not_an_emergency(self):
        rows = chat("ngạt mũi không thở được bằng mũi")
        self.assertFalse(rows[0]["urgent"])
        self.assertEqual(rows[0]["facts"]["runny_nose"]["state"], "present")

    def test_question_is_not_filed_as_an_answer(self):
        rows = chat("mắt trái giật giật mấy ngày nay", "có sao không", "tóm tắt lại giúp tôi")
        self.assertIn("giật mắt", rows[2]["reply"])
        self.assertNotIn("trả lời câu hỏi", rows[2]["reply"])

    def test_child_stays_the_subject(self):
        rows = chat("bé nhà em 2 tuổi bị sốt", "sốt 39 độ", "cho bé uống gì")
        self.assertEqual(rows[1].get("facts", {}), {})
        self.assertIn("không kê thuốc", rows[2]["reply"])

    def test_period_pain_and_nosebleed_get_their_own_guidance(self):
        self.assertIn("Sản phụ khoa", chat("em bị đau bụng kinh dữ lắm", "nên làm gì")[1]["reply"])
        self.assertIn("cúi đầu ra trước", chat("tui bị chảy máu cam hoài")[0]["reply"])

    def test_asking_about_a_disease_is_not_an_answer(self):
        rows = chat("tóc em rụng nhiều", "em có bị thiếu máu không ạ")
        self.assertIn("không xác định được", rows[1]["reply"])
        self.assertNotIn("trong hôm nay", rows[1]["reply"])

    def test_age_is_not_read_as_yes(self):
        rows = chat("sáng dậy tôi bị cứng khớp", "cô 63 tuổi rồi")
        self.assertNotIn("trong hôm nay", rows[1]["reply"])


if __name__ == "__main__":
    unittest.main()
