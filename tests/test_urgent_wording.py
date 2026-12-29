"""L-184..L-190: everyday wording of emergencies and same-day signs, each with a look-alike that stays quiet."""
import unittest
import intake
import safety

from app import app
from nlp import extract_symptoms_with_context
from safety import medical_review, note_review_signs, red_flags


def signs(text):
    return {item["sign"] for item in medical_review(note_review_signs(text, {"confirmed_symptoms": [], "facts": {}}))}


def reply(text):
    app.testing = True
    client = app.test_client()
    client.post("/api/chat", json={"message": text}).get_data()
    return client.get("/api/case").get_json()["messages"][-1]["content"]


class UrgentWordingTest(unittest.TestCase):
    def test_swallowed_household_poison_or_a_childs_wrong_medicine(self):
        for text in ("con nhỏ nhà tui 2 tuổi uống nhầm dầu hôi", "bé uống nhầm nước rửa chén",
                     "cháu nó nuốt nhầm thuốc của bà", "uong nham thuoc ray"):
            self.assertIn("possible_toxic_ingestion", red_flags(text), text)
        for text in ("bé uống thuốc rồi mà còn sốt", "tui rửa chén bị ngứa tay", "con tui không uống nhầm thuốc"):
            self.assertNotIn("possible_toxic_ingestion", red_flags(text), text)

    def test_waters_breaking_is_an_emergency_and_not_vomiting(self):
        for text in ("tui có bầu 7 tháng, chảy nước ối", "bị rỉ ối từ sáng"):
            self.assertIn("pregnancy_emergency", red_flags(text), text)
        self.assertNotIn("vomiting", extract_symptoms_with_context("tui bầu, chảy nước ối")["confirmed"])
        self.assertIn("vomiting", extract_symptoms_with_context("tui bị ói từ sáng")["confirmed"])

    def test_a_rash_that_does_not_fade_under_pressure(self):
        for text in ("cháu nổi chấm đỏ ấn không lặn", "ban đỏ đè vô hổng mất"):
            self.assertIn("non_blanching_rash", red_flags(text), text)
        for text in ("nổi ban đỏ, ấn vô thì lặn", "nổi mẩn ngứa hai ngày"):
            self.assertNotIn("non_blanching_rash", red_flags(text), text)

    def test_one_side_weak_on_waking(self):
        for text in ("ngủ dậy thấy tay trái yếu xìu cầm ly không nổi", "sáng dậy chân phải không nhấc được"):
            self.assertIn("acute_neurological_or_consciousness_sign", red_flags(text), text)
        for text in ("ngủ dậy thấy tê tay trái", "ngủ dậy người mệt, tay chân mỏi", "ngủ dậy tay trái không bị yếu"):
            self.assertNotIn("acute_neurological_or_consciousness_sign", red_flags(text), text)

    def test_typing_ko_does_not_switch_off_the_unaccented_rules(self):
        self.assertIn("possible_toxic_ingestion", red_flags("con toi uong nham thuoc ray, goi ko tra loi"))
        self.assertIn("one_leg_swelling", signs("bap chan trai sung dau ko buoc noi"))

    def test_a_stroke_sign_that_stopped_is_still_an_emergency(self):
        self.assertIn("acute_neurological_or_consciousness_sign",
                      red_flags("má tui tự nhiên nói đớ hồi nãy, giờ hết rồi"))
        self.assertEqual(red_flags("tuần trước tui bị điện giật tê tay, giờ đã hết"), [])

    def test_wording_found_by_the_checklist(self):
        for text, flag in (("ngực như có ai đè nặng lên", "chest_pain_high_risk"),
                           ("thở hổn hển, không nói được hết câu", "severe_breathing_difficulty"),
                           ("môi nó tím ngắt luôn", "blue_lips"),
                           ("tui bị tiểu đường, giờ lơ mơ quá", "diabetic_emergency"),
                           ("con bị tay chân miệng, giật mình chới với", "hfmd_warning"),
                           ("hết sốt xuất huyết mà giờ lừ đừ, tay chân lạnh ngắt", "dengue_warning"),
                           ("tự nhiên đau tinh hoàn dữ dội", "testicle_pain")):
            self.assertIn(flag, red_flags(text), text)
        for text in ("trời lạnh nên môi tui tím nhẹ", "làm sao để sơ cứu người bị đuối nước",
                     "tay chân miệng phòng ngừa ra sao"):
            self.assertEqual(red_flags(text), [], text)
        self.assertIn("no_urine", signs("tui bị bí tiểu từ sáng tới giờ"))

    def test_a_supposed_case_about_a_relative_raises_nothing(self):
        app.testing = True
        client = app.test_client()
        client.post("/api/chat", json={"message": "Nếu mẹ tui ho ra máu thì nên làm gì?"}).get_data()
        self.assertFalse(client.get("/api/case").get_json()["safety"]["urgent"])

    def test_a_friend_saying_they_will_end_it_gets_crisis_advice(self):
        app.testing = True
        client = app.test_client()
        client.post("/api/chat", json={"message": "nhỏ bạn thân đòi tự tử, đang khóa cửa một mình"}).get_data()
        case = client.get("/api/case").get_json()
        self.assertIn("self_harm_risk", case["safety"]["flags"])
        reply = case["messages"][-1]["content"]
        self.assertIn("đừng để họ một mình", reply.lower())
        self.assertIn("096 306 1414", reply)
        client = app.test_client()
        client.post("/api/chat", json={"message": "má tui đòi tự tử"}).get_data()
        self.assertIn("Đừng để họ một mình", client.get("/api/case").get_json()["messages"][-1]["content"])
        self.assertNotIn("self_harm_risk", red_flags("đau bụng muốn chết đi được"))
        self.assertNotIn("self_harm_risk", red_flags("tui không muốn tự tử đâu"))

    # Đổi ngày 28/12: người dùng yêu cầu bỏ dòng đỏ thường trực; cảnh báo chỉ hiện trong câu trả lời khi cần.
    def test_the_emergency_number_comes_with_the_reply_not_on_every_page(self):
        client = app.test_client()
        self.assertNotIn("đừng chờ ứng dụng", client.get("/").get_data(as_text=True))
        client.post("/api/chat", json={"message": "tui đau ngực dữ dội, vã mồ hôi"}).get_data()
        self.assertIn("115", client.get("/api/case").get_json()["messages"][-1]["content"])

    def test_same_day_signs(self):
        for text, sign in (("bụng dưới bên phải đau quặn", "lower_right_abdominal_pain"),
                           ("bung duoi ben phai dau quan", "lower_right_abdominal_pain"),
                           ("hai ngày rồi không đi tiểu", "no_urine"), ("từ sáng tới giờ hổng đi đái", "no_urine"),
                           ("bắp chuối bên trái sưng nóng", "one_leg_swelling")):
            self.assertIn(sign, signs(text), text)
        for text in ("bụng bên trái đau", "bụng bên phải không đau", "đi tiểu không buốt", "hai ngày rồi không đi cầu",
                     "hai bắp chân mỏi", "sưng hai bắp chân"):
            self.assertEqual(signs(text), set(), text)

    def test_the_reply_tells_the_patient_what_to_do(self):
        self.assertIn("115", reply("thằng cháu sốt cao, nổi chấm đỏ ấn không lặn"))
        self.assertIn("ngay trong ngày", reply("ăn gì cũng ói, hai ngày rồi không đi tiểu"))
        self.assertIn("Rửa kỹ vết thương", reply("tui bị chó nhà cắn chảy máu ở chân"))


class ThunderclapTests(unittest.TestCase):
    def test_worst_ever_headache_is_an_emergency_even_when_the_head_was_named_earlier(self):
        for text in ("tự nhiên đầu đau như búa bổ", "đau đầu nhất từ trước tới giờ"):
            self.assertIn("sudden_severe_pain", safety.red_flags(text), text)
        conv = {"confirmed_symptoms": ["headache"], "facts": {}}
        self.assertIn("sudden_severe_pain",
                      safety.assess_safety("giờ tự nhiên đau như búa bổ, đau nhất từ trước tới giờ", conv)["flags"])
        self.assertNotIn("sudden_severe_pain",
                         safety.assess_safety("đau nhất từ trước tới giờ là cái răng", conv)["flags"])
        self.assertNotIn("sudden_severe_pain", safety.red_flags("đau đầu như mọi khi"))

    def test_a_model_cannot_call_a_bare_pregnancy_statement_an_emergency(self):
        found = {"danger": [{"kind": "pregnancy", "who": "self", "quote": "có bầu 5 tháng"}]}
        self.assertEqual(intake.danger_flags("em đang có bầu 5 tháng", found), (set(), set()))
        self.assertTrue(intake.danger_flags("em có bầu 5 tháng mà đau bụng dữ", {
            "danger": [{"kind": "pregnancy", "who": "self", "quote": "đau bụng dữ"}]})[0])


if __name__ == "__main__":
    unittest.main()
