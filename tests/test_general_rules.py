"""Rules meant to hold for a whole class of sentences, checked on several wordings each."""
import os
import unittest
from unittest.mock import patch

import companion
import danger_model
import intake
import local_nlu
import safety
from nlp import extract_symptoms_with_context
from tests.test_companion import OFFLINE
from tests.test_intake import chat


class GeneralRules(unittest.TestCase):
    def test_a_blow_anywhere_on_the_head_is_a_blow_to_the_head(self):
        for part in ("đầu", "ót", "gáy", "trán", "thái dương"):
            self.assertIn("head_injury_warning", safety.red_flags(f"bị té đập {part}, giờ ói hoài"), part)
        self.assertNotIn("head_injury_warning", safety.red_flags("té đập đầu gối, giờ ói hoài"))

    def test_two_numbers_before_a_unit_are_a_range_not_years(self):
        for said, quote in (("chừng bốn năm bữa", "chừng bốn năm bữa"), ("hai ba tuần nay", "hai ba tuần nay"),
                            ("bốn năm nay rồi", "bốn năm nay rồi")):
            onset = [row["quote"] for row in local_nlu.read("đau vai " + said)["details"] if row["field"] == "onset"]
            self.assertEqual(onset, [quote])

    def test_a_word_with_other_accents_is_not_the_symptom(self):
        for said, code in (("mình buồn quá", "nausea"), ("tôi sợ mập", "obesity")):
            self.assertNotIn(code, extract_symptoms_with_context(said)["confirmed"], said)

    def test_the_next_situation_is_tried_when_the_first_lacks_its_words(self):
        self.assertEqual(danger_model.suspect("tự nhiên một bên mặt của má tui nó xệ xuống hết trơn")["id"], "S01")

    def test_everyday_talk_is_not_an_emergency(self):
        for said in ("mình cãi nhau với sếp nên bực", "hôm nay trời mưa nên kẹt xe", "nhà mới sinh em bé vui lắm"):
            self.assertIsNone(danger_model.suspect(said), said)

    def test_feeling_about_to_faint_or_be_sick_is_not_self_harm(self):
        for said in ("tôi muốn xỉu quá", "tôi buồn ói quá trời", "mình sắp xỉu tới nơi rồi"):
            found = danger_model.suspect(said)
            self.assertNotEqual(found and found["id"], danger_model.SELF_HARM_ID, said)

    def test_naming_ones_medicine_is_not_an_overdose_or_low_sugar(self):
        for said in ("tôi đang uống thuốc huyết áp", "tôi đang uống thuốc tiểu đường"):
            found = danger_model.suspect(said)
            self.assertNotIn(found and found["id"], ("T31", "T24"), said)

    def test_fainting_after_a_medicine_is_a_warning(self):
        for said in ("uống thuốc xong người lả đi", "uong thuoc xong nguoi la di", "tiêm thuốc rồi xỉu"):
            self.assertIn("possible_toxic_ingestion", safety.red_flags(said), said)
        self.assertNotIn("possible_toxic_ingestion", safety.red_flags("uống thuốc xong không xỉu nữa"))

    def test_fever_feeding_and_waking_count_as_signs_of_the_body(self):
        for said in ("trẻ sốt lừ đừ không ăn", "bé bỏ bú từ sáng", "gọi không tỉnh"):
            self.assertTrue(danger_model._bodily(said), said)
        self.assertFalse(danger_model._bodily("hôm nay trời mưa nên kẹt xe"))

    def test_calling_and_tapping_someone_who_stays_under_is_unresponsive(self):
        self.assertIn("unresponsive", safety.red_flags("bà nằm bất động, gọi đập má vẫn không tỉnh"))
        for said in ("gọi điện hoài vẫn không được", "gọi bé dậy đi học mà nó không chịu dậy"):
            self.assertNotIn("unresponsive", safety.red_flags(said), said)

    def test_the_refusal_to_give_a_dose_is_not_replaced_by_where_to_go(self):
        conv = {"facts": {}, "complaints": [], "messages": [], "profile": {}, "turn_count": 2}
        for said in ("uống paracetamol mấy viên", "bao nhiêu viên một lần"):
            self.assertIsNone(intake.stuck_answer(said, conv, {**intake.EMPTY, "act": "ask_advice"}, intake.DOSE_NOTE), said)

    def test_feeling_faint_is_recorded_but_an_exaggeration_is_not(self):
        for said in ("tôi muốn xỉu quá", "nãy giờ cứ muốn xỉu", "mình sắp xỉu rồi"):
            self.assertIn("dizziness", extract_symptoms_with_context(said)["confirmed"], said)
        for said in ("đói muốn xỉu", "cười muốn xỉu", "đau muốn xỉu luôn"):
            self.assertNotIn("dizziness", extract_symptoms_with_context(said)["confirmed"], said)

    def test_a_model_tag_of_unconsciousness_needs_more_than_feeling_faint(self):
        def tagged(said):
            return intake.danger_flags(said, {"danger": [{"kind": "unconscious", "who": "self", "quote": said}]})[0]
        for said in ("tôi muốn xỉu quá", "mình sắp ngất rồi"):
            self.assertEqual(tagged(said), set(), said)
        for said in ("bà tôi xỉu rồi", "ba tôi gọi không tỉnh", "mẹ muốn xỉu rồi ngất luôn"):
            self.assertEqual(tagged(said), {"unresponsive"}, said)

    def test_a_summary_that_was_asked_for_is_not_buried_under_where_to_go(self):
        conv = {"facts": {}, "complaints": [], "messages": [], "profile": {}, "turn_count": 2}
        self.assertIsNone(intake.stuck_answer("bác tóm tắt lại giúp con", conv, {**intake.EMPTY, "act": "ask_advice"},
                                              "**Tóm tắt dữ kiện trong phiên**\n\n**Đang có** — Đau đầu"))

    def test_back_to_normal_now_ends_the_ache_and_is_not_when_it_began(self):
        for said in ("giờ thì bình thường rồi", "giờ ổn lại rồi", "giờ thì hết rồi"):
            with patch.dict(os.environ, OFFLINE):
                summary = chat("tôi bị tức ngực bên trái", said)[-1]["summary_text"]
            self.assertNotIn("Đau ngực: Đang có", summary, said)
            self.assertNotIn(f"— {said}", summary, said)

    def test_what_happens_after_something_is_an_effect_not_a_start(self):
        self.assertTrue(intake.outcome("chườm ấm một lát thì đỡ"))
        self.assertFalse(intake.outcome("nặng nhất là buổi tối"))

    def test_despair_and_voices_are_noticed_in_new_words(self):
        for said, kind in (("mấy nay chỉ mong đừng thức dậy nữa", "self_harm"), ("có tiếng ai đó chửi mình suốt trong phòng trống", "psychosis"),
                           ("mình đi chợ mua cá nấu canh", None)):
            self.assertEqual(danger_model.mood(said), kind, said)


class GeneralRulesInChat(unittest.TestCase):
    def last(self, *turns):
        with patch.dict(os.environ, OFFLINE):
            return chat(*turns)[-1]["reply"]

    def test_small_talk_route_also_checks_for_an_emergency(self):
        self.assertIn("115", self.last("đang rửa chén tự nhiên rớt cái chén, nửa người bên trái không nghe lời"))

    def test_a_throat_closing_with_hives_after_food_is_urgent(self):
        for said in ("ăn tôm xong ngứa râm ran rồi nghẹn nghẹn ở cổ", "uống thuốc xong nổi mề đay, họng thít lại"):
            self.assertIn("115", self.last(said)[:250], said)
        self.assertNotIn("Ưu tiên an toàn", self.last("ngứa da mấy hôm, ăn uống bình thường"))

    def test_a_medicine_that_ran_out_is_not_a_recovery(self):
        self.assertNotIn("không còn dấu hiệu", self.last("thuốc tiểu đường hết ba bữa nay mà chưa mua được"))

    def test_stopping_a_prescribed_medicine_goes_back_to_the_prescriber(self):
        for said in ("đỡ rồi, thuốc này ngưng được không", "bác sĩ cho toa bảy ngày, mới ba ngày hết ho thì ngừng uống luôn được chưa"):
            self.assertIn("đừng tự ngưng", self.last(said), said)

    def test_a_dirty_or_sharp_puncture_mentions_tetanus(self):
        for said in ("đạp trúng cây đinh sét", "miểng chai cắt vô gót chân", "bị kẽm gai đâm vào tay"):
            self.assertIn("uốn ván", self.last(said), said)

    def test_an_unread_sentence_is_kept_in_the_patients_words(self):
        said = "người nó cứ lửng lơ kiểu gì không tả được"
        self.assertNotIn(companion.SMALL_TALK_REPLY, self.last(said))

    def test_what_eases_it_is_not_a_yes_to_the_warning_signs(self):
        conv = {"facts": {}, "complaints": [], "turn_count": 1, "messages": []}
        for said in ("ăn vô chút thì đỡ", "nằm nghỉ thì hết", "xoa dầu là thấy bớt"):
            entry = {"text": "bủn rủn chân", "state": "present", "details": {}, "asked": ["screen"], "turn": 1, "name": "bủn rủn chân", "kind": "weakness"}
            case = {**conv, "turn_count": 2, "complaints": [entry], "complaint_question": {"index": 0, "field": "screen"}}
            intake.update_complaints(said, case, {"act": "health_report", "findings": [], "details": [], "screen": "yes"}, coded=set())
            self.assertNotEqual(case["complaints"][0].get("screened"), "yes", said)
            self.assertIn(said, case["complaints"][0]["details"].get("trigger", ""), said)

    def test_gestation_is_not_the_age_of_the_complaint(self):
        self.assertNotIn("Mốc nào đúng", self.last("ói từ sáng tới giờ", "đang bầu 7 tuần"))


if __name__ == "__main__":
    unittest.main()
