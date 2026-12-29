"""Answering what Y-AI itself asked: the talk has to hold together from one turn to the next (L-426 and on)."""
import json
import os
import tempfile
import unittest

os.environ.update(CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false", YAI_SKIP_DOTENV="1")

import app
import danger_model
import followup
import intake


class Talk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        previous = app.app.config.get("STORE_PATH")
        app.app.config.update(TESTING=True, STORE_PATH=os.path.join(folder.name, "t.sqlite3"))
        self.addCleanup(app.app.config.update, STORE_PATH=previous)

    def talk(self, *turns):
        client, replies = app.app.test_client(), []
        for message in turns:
            client.post("/api/chat", json={"message": message}).get_data()
            case = client.get("/api/case").get_json()
            replies.append(case["messages"][-1]["content"])
        return case, replies


class AnswerTests(Talk):
    def test_a_feeling_is_not_a_symptom(self):
        case, replies = self.talk("Tui bị đau đầu với sốt từ hôm qua", "thấy hơi buồn")
        self.assertNotIn("nausea", case["facts"])
        self.assertIn("buồn", replies[-1])

    def test_answers_are_filed_and_the_next_detail_asked(self):
        case, replies = self.talk("tui bị đau bụng từ sáng", "ở quanh rốn á", "quặn từng cơn",
                                  "khoảng mấy phút là hết rồi lại đau")
        fact = case["facts"]["abdominal_pain"]
        self.assertEqual(fact["location"], "quanh rốn")
        self.assertIn("quặn", fact["quality"])
        for reply in replies[1:]:
            self.assertNotIn("Đã ghi: “", reply)

    def test_nothing_more_does_not_mean_the_sickness_is_over(self):
        case, replies = self.talk("tôi mất ngủ mấy hôm nay", "chỉ vậy thôi", "hết rồi đó")
        self.assertEqual(case["facts"]["restlessness"]["state"], "present")
        self.assertNotIn("đã hết", replies[-1])

    def test_fillers_and_thanks_are_not_written_down(self):
        _, replies = self.talk("tui đau lưng dưới 3 ngày nay", "ờ", "nói sao giờ", "bạn hỏi tiếp đi", "ok cảm ơn bạn nhiều")
        for reply in replies[1:]:
            self.assertNotIn("Đã ghi: “", reply)
            self.assertNotIn("Mình chưa hiểu", reply)

    def test_a_habit_before_sleep_is_answered(self):
        _, replies = self.talk("Dạo này tui lo nghĩ nhiều, ngủ không được", "bắt đầu từ hôm qua",
                               "cảm thấy hơi khó vào giấc chỉ muốn xem điện thoại cho đến khi tự buồn ngủ")
        self.assertNotIn("đang buồn ngủ", replies[-1])
        self.assertIn("cất máy", replies[-1])
        self.assertNotIn("bắt đầu: bắt đầu", " ".join(replies))

    def test_the_worst_spot_is_a_place_not_a_degree(self):
        case, _ = self.talk("tui bị đau đầu từ hôm qua", "cả đầu, nặng nhất là hai bên thái dương")
        self.assertIn("thái dương", case["facts"]["headache"]["location"])
        self.assertNotEqual(case["facts"]["headache"].get("severity"), "high")

    def test_a_word_of_comfort_does_not_drop_the_question(self):
        case, replies = self.talk("Tui bị đau đầu với sốt từ hôm qua", "thấy hơi buồn",
                                  "cả đầu, nặng nhất là hai bên thái dương", "không biết nữa, cứ âm ỉ hoài")
        self.assertIn("thái dương", case["facts"]["headache"]["location"])
        self.assertIn("âm ỉ", case["facts"]["headache"]["quality"])
        self.assertNotIn("quality", case["facts"]["fever"])
        self.assertNotIn("Đã ghi: “", replies[-2] + replies[-1])

    def test_a_place_is_never_filed_as_the_time(self):
        case, replies = self.talk("tay tui nổi mẩn đỏ ngứa quá", "ở hai cánh tay", "gãi là lan ra")
        rash = case["facts"]["rash"]
        self.assertEqual(rash["location"], "hai cánh tay")
        self.assertNotIn("duration", rash)
        self.assertNotIn("ở **gãi", replies[-1])

    def test_habits_are_noted_not_echoed(self):
        _, replies = self.talk("tự nhiên tim đập nhanh hồi hộp", "lâu lâu mới bị", "tui uống trà sữa nhiều")
        self.assertIn("trà sữa", replies[-1])
        self.assertNotIn("Đã ghi: “", replies[-1])

    def test_talk_about_a_relative_stays_about_them(self):
        _, replies = self.talk("bà ngoại tui 78 tuổi dạo này hay quên", "mấy tháng nay", "quên tắt bếp")
        for reply in replies[1:]:
            self.assertNotIn("Hôm nay bạn thấy trong người", reply)

    def test_what_a_carer_did_stays_about_the_child(self):
        case, replies = self.talk("con tui 3 tuổi sốt từ tối qua", "tui cho uống hạ sốt rồi", "có cần đưa đi viện không")
        self.assertEqual(case["facts"], {})
        self.assertIn("khoa Nhi", replies[-1])
        self.assertIn("115", replies[-1])

    def test_medicine_taken_is_not_a_yes_to_the_severe_signs(self):
        _, replies = self.talk("toi bi dau lung 2 tuan roi", "cui xuong la dau hon", "co uong thuoc giam dau roi")
        self.assertNotIn("ngay trong hôm nay", replies[-1])
        self.assertNotIn("dau xuong", replies[1])

    def test_a_corrected_side_replaces_the_old_one(self):
        _, replies = self.talk("tui đau chân trái", "à không, chân phải chứ", "tóm tắt lại giúp tui")
        self.assertIn("chân phải", replies[1])
        self.assertIn("vị trí: chân phải", replies[-1])
        self.assertNotIn("chưa có dữ kiện", replies[-1])

    def test_a_cause_is_not_taken_for_feeling_better(self):
        _, replies = self.talk("ba má tui cãi nhau hoài, tui mệt", "chắc do căng thẳng")
        self.assertNotIn("dịu đi", replies[-1])

    def test_details_after_a_question_are_not_copied_back(self):
        for opening, told in (("tui bị ho", "hơi nhiều"), ("tui sốt từ hôm qua", "nghỉ thì đỡ"),
                              ("đau đầu gối quá", "nặng hơn rồi"), ("tui bị đau đầu", "vẫn ăn ngủ được")):
            _, replies = self.talk(opening, told)
            self.assertNotIn("Đã ghi: “", replies[-1], told)
            self.assertNotIn("Mình đã ghi thêm vào", replies[-1], told)

    def test_why_is_it_is_a_question_not_a_sign(self):
        case, replies = self.talk("đau đầu gối quá", "sao lại bị vậy")
        self.assertIn("chưa biết chắc vì sao", replies[-1])
        self.assertNotIn("sao lại", str(case.get("complaints")))

    def test_a_model_code_needs_a_word_of_its_own(self):
        def read(message, code, quote):
            row = {"code": code, "quote": quote, "state": "present", "who": "self"}
            found = intake.decode(json.dumps({"act": "health_report", "findings": [row], "details": []}), message)
            return [item["code"] for item in found["findings"]]

        self.assertEqual(read("có mủ trắng", "ulcers_on_tongue", "mủ trắng"), [])
        self.assertEqual(read("không muốn về nhà", "restlessness", "không muốn về nhà"), [])
        self.assertEqual(read("uống nước ít", "fatigue", "uống nước ít"), [])
        self.assertEqual(read("tê chân", "cold_hands_and_feets", "tê chân"), ["other"])
        self.assertEqual(read("tui bị ngứa mắt", "eye_redness", "ngứa mắt"), ["other"])
        self.assertEqual(read("tui thức trắng mấy đêm", "restlessness", "thức trắng"), ["restlessness"])
        self.assertEqual(read("người như hết pin", "fatigue", "như hết pin"), ["fatigue"])

    def test_a_model_detail_has_to_fit_its_field(self):
        def read(message, field):
            found = intake.decode(json.dumps({"act": "answer", "findings": [], "details": [{"field": field, "quote": message}]}), message)
            return [row["field"] for row in found["details"]]

        self.assertEqual(read("âm ỉ", "onset"), [])
        self.assertEqual(read("từ nãy", "location"), ["onset"])
        self.assertTrue(intake._says_nothing_new("em đau từ sáng ạ"))
        self.assertFalse(intake._says_nothing_new("đau dạ dày"))

    def test_when_it_hurts_more_is_not_a_new_complaint(self):
        self.assertTrue(intake._only_when_worse("cui xuong la dau hon"))
        self.assertFalse(intake._only_when_worse("răng đau hơn là đau nhức"))

    def test_the_name_drops_a_corrected_side(self):
        case, replies = self.talk("tui đau chân trái", "à không, chân phải chứ", "tóm tắt lại giúp tui")
        self.assertNotIn("trái", replies[-1])

    def test_not_having_measured_is_not_a_reading(self):
        self.assertFalse(intake._grounded("irregular_sugar_level", "đường huyết tui không đo"))
        self.assertTrue(intake._grounded("irregular_sugar_level", "đường huyết cao quá"))
        self.assertFalse(intake._grounded("muscle_pain", "đau khi đi"))

    def test_no_appetite_after_a_scolding_stays_in_that_talk(self):
        _, replies = self.talk("tui mới bị sếp mắng, buồn quá", "ừ, chắc tại tui làm dở", "tối cũng ăn không vô")
        self.assertIn("dễ hiểu", replies[-1])
        self.assertIn("115", replies[-1])


class BoundaryTests(Talk):
    def test_a_safety_question_is_never_talked_over(self):
        _, replies = self.talk("tôi tiểu buốt", "tôi chán sống quá", "ừ")
        self.assertIn("115", replies[-2])
        self.assertNotIn("từ hồi nào", replies[-1])

    def test_a_new_warning_still_goes_to_the_rules(self):
        case, replies = self.talk("tui bị đau đầu từ sáng", "giờ tự nhiên méo miệng, yếu một bên tay")
        self.assertTrue(case["safety"]["urgent"])
        self.assertIn("115", replies[-1])

    def test_a_low_mood_is_not_sudden_blindness(self):
        for message in ("tự nhiên thấy tủi thân ghê", "tự nhiên thấy chán quá", "tự nhiên thấy lo quá"):
            self.assertIsNone(danger_model.suspect(message), message)
        self.assertIsNotNone(danger_model.suspect("đột nhiên không nhìn thấy gì"))

    def test_a_model_cannot_read_sadness_as_feeling_sick(self):
        for message, code in (("thấy hơi buồn", "other"), ("tui buồn lắm trời ơi", "other"),
                              ("tui mắc ói quá", "nausea"), ("toi buon non", "nausea")):
            content = {"act": "report", "findings": [{"code": "nausea", "quote": message, "state": "present", "who": "self"}]}
            self.assertEqual(intake.decode(json.dumps(content), message)["findings"][0]["code"], code, message)

    def test_counting_days_is_not_a_headache_and_mình_mẩy_is_not_a_rash(self):
        for message, code, quote in (("ngày đầu là đau nhất", "headache", "đầu là đau"), ("đau mình mẩy", "rash", "mình mẩy")):
            content = {"act": "report", "findings": [{"code": code, "quote": quote, "state": "present", "who": "self"}]}
            self.assertNotIn(code, [row["code"] for row in intake.decode(json.dumps(content), message)["findings"]], message)

    def test_a_period_on_time_is_not_a_late_one(self):
        self.assertNotEqual((danger_model.suspect("tới tháng đau bụng dữ quá") or {}).get("id"), "T19")

    def test_hong_as_no_is_not_the_hip(self):
        self.assertNotIn("location", followup.read("Hông có gì đâu, hỏi chơi thôi."))
        self.assertIn("location", followup.read("đau bên hông trái"))

    def test_working_hours_are_not_how_long_an_attack_lasts(self):
        self.assertNotIn("episode", followup.read("ngồi văn phòng 8 tiếng"))


if __name__ == "__main__":
    unittest.main()
