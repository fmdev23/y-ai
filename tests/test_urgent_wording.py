"""L-184..L-190: everyday wording of emergencies and same-day signs, each with a look-alike that stays quiet."""
import unittest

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


if __name__ == "__main__":
    unittest.main()
