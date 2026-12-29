"""Hội thoại gõ tự do, chạy ngoại tuyến: câu hỏi không thành triệu chứng, câu lành không bị báo động, ca nguy hiểm không bị bỏ."""

import threading
import json
import unittest

import tests  # noqa: F401 — database riêng, không gọi ra ngoài
import danger_model
import intake
import local_nlu
import safety
from app import app
from chatbot import detail_duration
from safety import red_flags


def talk(*turns):
    app.testing = True
    client = app.test_client()
    replies = []
    for text in turns:
        client.post("/api/chat", json={"message": text}).get_data()
        replies.append(client.get("/api/case").get_json()["messages"][-1]["content"])
    return client.get("/api/case").get_json(), replies


class EmergencyTests(unittest.TestCase):
    def test_denied_swelling_is_not_anaphylaxis(self):
        self.assertFalse(red_flags("nổi mề đay khắp người, môi không sưng, không khó thở"))
        self.assertTrue(red_flags("ăn tôm xong nổi mề đay, môi sưng lên rồi, khó thở"))

    def test_an_elder_who_cannot_rise_after_a_fall(self):
        _, replies = talk("má tui 72 tuổi té trong nhà tắm sáng nay, đau hông không đứng dậy được",
                          "bả tỉnh, nói chuyện bình thường", "tui đỡ bả lên giường được không")
        for reply in replies:
            self.assertIn("115", reply)
        self.assertIn("đừng tự nâng", replies[0])
        self.assertIn("Không nên tự nâng", replies[2])
        self.assertNotIn("bắt đầu phiên mới", " ".join(replies))

    def test_a_relative_whose_warning_sign_went_away(self):
        _, replies = talk("ông nội em 80 tuổi sáng giờ nói lắp bắp, méo miệng", "giờ hết méo rồi", "vậy khỏi đi viện hả")
        for reply in replies:
            self.assertIn("115", reply)

    def test_an_own_complaint_after_a_relative_alert_is_heard(self):
        case, replies = talk("ông nội em sáng giờ nói lắp bắp, méo miệng", "còn tôi thì bị đau lưng 2 hôm nay")
        self.assertEqual(case["facts"].get("back_pain", {}).get("state"), "present")

    def test_asking_again_after_a_warning_gets_a_plain_yes(self):
        _, replies = talk("tôi đau thắt ngực lan ra tay trái, vã mồ hôi", "giờ đỡ rồi, có cần đi viện không")
        self.assertIn("Vẫn cần gọi 115", replies[1])

    def test_danger_question_needs_the_words_of_its_situation(self):
        for text in ("mình hay lo lắng vô cớ, tim đập nhanh, khó ngủ", "đau tai phải với chảy mủ",
                     "ngón chân cái em sưng đỏ, đau dữ lắm từ đêm qua"):
            self.assertNotIn("Mình hỏi để chắc", talk(text)[1][0], text)
        found = danger_model.suspect("bắp chân trái tự nhiên sưng đau nóng")
        self.assertTrue(found is None or found["id"] == "T45")


    def test_pain_that_moved_to_the_lower_right(self):
        _, replies = talk("đau bụng quanh rốn từ tối qua, giờ chạy xuống bên phải dưới", "hơi sốt, buồn nôn", "uống thuốc đau bụng được không")
        self.assertIn("đi khám ngay trong ngày", replies[0])
        for reply in replies[1:]:
            self.assertIn("ruột thừa", reply)
        self.assertNotIn("ruột thừa", talk("đau lưng dưới bên phải")[1][0])

    def test_a_faint_that_passed_still_needs_a_check(self):
        _, replies = talk("hồi trưa đứng chào cờ em bị xỉu mấy giây", "giờ em khỏe rồi", "em có sao không")
        self.assertIn("conditions/fainting", replies[0])
        self.assertIn("conditions/fainting", replies[2])
        self.assertNotIn("conditions/fainting", talk("mệt muốn xỉu")[1][0])


    def test_a_small_cut_is_first_aid_and_a_bad_one_is_an_emergency(self):
        found = {"danger": [{"kind": "injury", "who": "self", "quote": "đứt tay do dao"}]}
        self.assertEqual(intake.danger_flags("em bị đứt tay do dao, chảy máu", found)[0], set())
        self.assertTrue(intake.danger_flags("em bị đứt tay do dao, máu không cầm", found)[0])
        _, replies = talk("em bị đứt tay do dao, chảy máu", "ép khăn 10 phút thì cầm rồi", "vết sâu hơi hở miệng", "có cần chích uốn ván không")
        self.assertIn("ép chặt", replies[0])
        self.assertIn("khâu", replies[2])
        self.assertIn("uốn ván", replies[3])
        case, _ = talk("đứt tay chảy máu nhiều không cầm")
        self.assertIn("severe_bleeding", case["safety"]["flags"])


    def test_a_relative_with_stroke_signs_keeps_the_emergency(self):
        _, replies = talk("má tui tự nhiên nói đớ, tay phải yếu", "mới bị 10 phút trước", "cho bà uống nước được không")
        self.assertIn("Gọi 115 ngay", replies[1])
        self.assertIn("Đừng tự cho", replies[2])


class QuestionTests(unittest.TestCase):
    def test_directions_that_depend_on_the_whole_story(self):
        for talked, words in (
                (("dạo này em hay bị đau bụng dưới mỗi khi tới tháng", "24 tuổi", "vậy có bình thường không"), "có kinh"),
                (("tôi không sốt, không ho, chỉ sổ mũi với hắt hơi", "sáng dậy là bị, 3 tháng nay", "31 tuổi"), "viêm mũi dị ứng"),
                (("em mệt mỏi, không muốn làm gì hết", "cũng 3 tuần rồi, đêm khó ngủ", "em thấy mình vô dụng"), "trầm cảm"),
                (("ăn xong là ợ chua, nóng rát ngực", "có phải trào ngược không"), "có thể gặp trong trào ngược"),
                (("mắt phải đỏ, có ghèn, hơi cộm", "nghỉ làm không"), "không cần nghỉ làm"),
                (("tôi ho 3 tuần rồi, sụt cân, đổ mồ hôi ban đêm", "47 tuổi", "có phải lao phổi không"), "ho trên 3 tuần"),
                (("em bị ngứa vùng kín, ra khí hư trắng", "ngại quá không dám đi khám"), "Ngại là chuyện bình thường"),
                (("chồng tôi ngủ ngáy to, có lúc ngưng thở", "ổng 48 tuổi, hơi mập", "có nguy hiểm không"), "Có thể nguy hiểm"),
                (("ngồi lâu là tê chân, đứng lên đi thì hết", "44 tuổi", "có phải thoát vị không"), "tê chân"),
                (("em bị nổi mụn nước ở môi, rát",), "herpes môi"),
                (("tôi thử bạn thôi chứ không bệnh gì",), "bạn cứ thử"),
                (("giả sử tôi bị ho ra máu thì sao",), "Gọi 115"),
                (("tôi hồi hộp, tay run, sụt 5 ký dù ăn nhiều", "36 tuổi nữ", "có nguy hiểm không"), "cường giáp"),
                (("tôi thấy đau ở bụng, chỗ gần sườn phải", "ăn đồ béo vô là đau", "48 tuổi nữ", "theo bạn là bệnh gì"), "sỏi mật"),
                (("tôi bị ho", "theo bạn là bệnh gì"), "Ho"),
                (("cứ tới mùa lạnh là khớp ngón tay tôi cứng, sáng khó nắm", "cỡ 1 tiếng mới đỡ", "có chữa hết không"), "hơn 30 phút"),
                (("tôi không ngủ được vì lo thi", "tim đập nhanh khi nghĩ tới thi", "cho tôi lời khuyên"), "hít vào"),
                (("huyết áp tôi 135/85 có cao không", "50 tuổi", "vậy ăn uống sao"), "thêm muối"),
                (("bà ngoại em 80 tuổi quên trước quên sau", "có phải lẫn không"), "sa sút trí tuệ"),
                (("tôi thấy buồn vì mới chia tay", "cảm ơn bạn nghe tôi nói"), "Không có chi"),
                (("tui bị nhức răng hàm dưới bên trái", "3 bữa rồi, nhai là đau"), "bắt đầu: 3 bữa"),
                (("tự nhiên một mắt tối sầm không thấy gì", "giờ thấy lại rồi", "vậy khỏi đi khám hả"), "Vẫn cần gọi 115")):
            with self.subTest(talked[0]):
                self.assertIn(words, talk(*talked)[1][-1])
        self.assertNotIn("dị ứng", talk("tôi sổ mũi với hắt hơi 2 ngày nay", "31 tuổi")[1][-1])

    def test_a_squeezing_headache_gets_a_direction(self):
        _, replies = talk("tôi bị đau đầu", "ở thái dương hai bên, kiểu siết lại", "40 tuổi nam", "bạn nghĩ tôi bị gì")
        self.assertIn("đau đầu do căng thẳng", replies[3])

    def test_a_supposed_case_is_answered_and_not_recorded(self):
        case, replies = talk("giả sử tôi đau ngực thì sao")
        self.assertEqual(case["facts"], {})
        self.assertFalse(case["safety"]["flags"])
        self.assertIn("giả định", replies[0])

    def test_where_the_content_comes_from_and_short_spelling(self):
        self.assertIn("NHS", talk("dữ liệu lấy ở đâu")[1][0])
        self.assertIn("Tóm lại", talk("tôi bị đau bụng", "co pai viem da day k")[1][1])

    def test_blisters_on_one_side(self):
        _, replies = talk("tui nổi mụn nước thành chùm bên hông, đau rát", "62 tuổi", "có phải giời leo không", "có lây cho cháu nhỏ không")
        self.assertIn("conditions/shingles", replies[0])
        self.assertIn("zona", replies[2].lower())
        self.assertIn("thủy đậu", replies[3])

    def test_heart_question_with_chest_pain(self):
        _, replies = talk("thỉnh thoảng ngực em nhói một cái bên trái rồi hết", "có phải bệnh tim không", "khi nào thì nguy hiểm")
        for reply in replies[1:]:
            self.assertIn("Gọi 115 ngay", reply)

    def test_mouth_ulcer_care(self):
        _, replies = talk("trong miệng nổi nhiệt đau quá", "bôi gì cho mau lành")
        self.assertNotIn("Mình hỏi để chắc", replies[0])
        self.assertIn("nước muối", replies[1])

    def test_low_mood_and_depression_question(self):
        _, replies = talk("dạo này em chán lắm, không muốn làm gì hết", "em mất ngủ với bỏ ăn luôn", "2 tuần rồi", "em có bị trầm cảm không")
        self.assertIn("mất ngủ", replies[1])
        self.assertIn("quá 2 tuần", replies[3])

    def test_cancer_question_with_weight_loss(self):
        _, replies = talk("tôi mệt với chán ăn", "sụt 5kg trong 1 tháng", "có phải ung thư không")
        self.assertIn("đi khám sớm", replies[2])

    def test_a_parent_stays_the_subject(self):
        case, _ = talk("mẹ tôi 60 tuổi đau hai đầu gối", "sáng dậy cứng khớp chừng 10 phút", "nên cho mẹ đi khám ở đâu")
        self.assertEqual((case["facts"], case["complaints"]), ({}, []))

    def test_questions_are_not_filed_as_details(self):
        case, replies = talk("cả tuần nay mình không đi cầu được, bụng căng", "29 tuổi", "bao lâu thì phải đi khám")
        self.assertNotIn("bao lâu", " ".join(case["complaints"]))
        self.assertIn("đi khám khi", replies[2])
        case, replies = talk("em trễ kinh 10 ngày, sáng nào cũng buồn nôn", "em có thai hả")
        self.assertNotIn("em có thai", " ".join(case["complaints"]))
        self.assertIn("thử thai", replies[1])

    def test_pink_urine_is_sent_to_be_checked(self):
        _, replies = talk("sáng nay tôi đi tiểu thấy nước tiểu màu hồng hồng", "không đau rát gì", "có đáng lo không")
        for reply in (replies[0], replies[2]):
            self.assertIn("blood-in-urine", reply)
        self.assertNotIn("blood-in-urine", talk("nước tiểu vàng, đau hông")[1][0])

    def test_fever_near_a_dengue_case(self):
        _, replies = talk("hôm qua tới giờ em sốt 38 rưỡi, lạnh run", "xóm em đang có người bị sốt xuất huyết", "vậy em phải làm sao")
        for reply in replies[1:]:
            self.assertIn("trong ngày", reply)
            self.assertIn("aspirin", reply)

    def test_child_drink(self):
        _, replies = talk("bé nhà mình 14 tháng tiêu chảy 6 lần hôm nay, hơi sốt", "cho uống gì được")
        self.assertIn("từng ngụm nhỏ", replies[1])

    def test_gout_is_compared_not_diagnosed(self):
        _, replies = talk("ngón chân cái em sưng đỏ, đau dữ lắm từ đêm qua", "có phải gout không", "kiêng ăn gì")
        self.assertIn("không xác định được có phải gout", replies[1])
        self.assertIn("rượu bia", replies[2])


class DetailTests(unittest.TestCase):
    def test_turning_to_a_feverish_child_mid_talk(self):
        case, replies = talk("tôi bị đau khớp gối phải", "mà thôi, con tôi 2 tuổi đang sốt 39 độ", "nó vẫn bú")
        self.assertIn("Mình đã ghi cho bé", replies[1])
        self.assertNotIn("bú", json.dumps(case.get("complaints", []), ensure_ascii=False))

    def test_feeling_hot_inside_is_not_heatstroke(self):
        _, replies = talk("tôi sốt cao", "thật ra không sốt, chỉ thấy nóng trong người", "35 tuổi")
        self.assertNotIn("Say nắng", replies[1])

    def test_a_child_of_a_given_age_is_not_the_speaker(self):
        for text in ("con gái 5 tuổi của mình ho với sổ mũi 2 ngày nay", "con trai 3 tuổi của em sốt", "con gái 5 tuổi ho sổ mũi"):
            self.assertEqual(talk(text)[0]["facts"], {}, text)
        self.assertIn("cough", talk("con 22 tuổi bị ho")[0]["facts"])

    def test_a_speaker_called_em_goes_back_to_their_own_story(self):
        case, _ = talk("Em 15 tuổi, còn má em ho.", "Em đau đầu với chóng mặt.")
        self.assertIn("headache", case["facts"])
        case, _ = talk("má tôi ho ra máu", "Tôi không bị ho ra máu, chỉ ho bình thường.")
        self.assertEqual(case["facts"]["cough"]["state"], "present")

    def test_only_tired_after_the_headache_went(self):
        case, _ = talk("hôm qua tôi đau đầu, nay hết rồi", "giờ chỉ còn mệt")
        self.assertEqual(case["facts"].get("fatigue", {}).get("state"), "present")

    def test_hours_of_sleep_are_not_an_onset(self):
        case, replies = talk("sắp bảo vệ đồ án em lo quá, tim đập nhanh, tay lạnh", "đêm qua ngủ có 2 tiếng", "làm sao cho bớt run")
        self.assertNotEqual(case["facts"]["palpitations"].get("duration"), "2 tiếng")
        self.assertIn("hít vào", replies[2])

    def test_a_corrected_temperature_replaces_the_fever(self):
        case, replies = talk("tôi bị sốt 39 độ", "à không, 37 độ thôi")
        self.assertEqual(case["facts"]["fever"]["state"], "absent")
        self.assertEqual(case["facts"]["high_fever"]["state"], "absent")
        case, _ = talk("tôi bị sốt 39 độ", "à nhầm, 38,5 độ")
        self.assertEqual(case["facts"]["fever"]["state"], "present")

    def test_after_work_is_not_six_hours(self):
        self.assertIsNone(detail_duration("đau đầu mỗi chiều sau giờ làm"))
        self.assertEqual(detail_duration("đau sáu giờ rồi"), "sáu giờ")

    def test_age_with_the_complaint_keeps_both(self):
        case, _ = talk("tôi 35 tuổi, bị ợ chua mấy hôm nay")
        self.assertIn("acidity", case["facts"])

    def test_age_is_not_an_onset(self):
        case, _ = talk("chị bị cứng cổ sau khi ngủ dậy", "39 tuổi")
        self.assertNotIn("39", str(case["facts"]["stiff_neck"].get("duration")))

    def test_working_hours_are_not_an_onset(self):
        case, _ = talk("tôi bị đau lưng dưới cả tháng", "ngồi văn phòng 8 tiếng")
        self.assertEqual(case["facts"]["back_pain"].get("duration"), "cả tháng")

    def test_one_onset_answer_covers_both_signs(self):
        case, _ = talk("mình hay lo lắng vô cớ, tim đập nhanh, khó ngủ", "chắc 3 tháng rồi")
        self.assertEqual({case["facts"][code].get("duration") for code in ("palpitations", "restlessness")}, {"3 tháng"})

    def test_a_slip_of_the_side_is_corrected(self):
        case, _ = talk("đau tai phải với chảy mủ", "à nhầm, tai trái")
        self.assertIn("tai trái", " ".join(case["complaints"]))
        self.assertNotIn("tai phải", " ".join(case["complaints"]))

    def test_the_speaker_is_the_one_who_is_ill(self):
        _, replies = talk("vợ tôi bị nhức đầu mấy hôm nay", "à không phải, tôi mới là người bị")
        self.assertIn("bạn bị chứ không phải người khác", replies[1])

    def test_first_requests_at_the_same_time(self):
        app.testing, codes = True, []
        threads = [threading.Thread(target=lambda: codes.append(
            app.test_client().post("/api/chat", json={"message": "tôi bị ho"}).status_code)) for _ in range(5)]
        [thread.start() for thread in threads]
        [thread.join() for thread in threads]
        self.assertEqual(codes, [200] * 5)


class RoundFifteenTests(unittest.TestCase):
    """L-326 đến L-333."""

    def test_asking_whether_it_is_fine_is_not_written_down(self):
        _, replies = talk("giờ chỉ còn mệt", "39 tuổi", "vậy ổn chưa")
        self.assertIn("không thể nói chắc", replies[2])
        self.assertNotIn("Đã ghi: “", replies[2])
        for said in ("ổn rồi", "tui thấy ổn hơn"):
            self.assertFalse(intake._OK_YET.search(said), said)

    def test_dry_skin_on_the_hands_goes_to_the_skin_doctor(self):
        _, replies = talk("da tay tôi khô nứt nẻ, ngứa", "rửa chén nhiều", "45 tuổi", "có lây không")
        self.assertNotIn("Cơ Xương Khớp", " ".join(replies))
        self.assertNotIn("mề đay", replies[3])
        self.assertIn("không lây", replies[3])

    def test_a_rove_beetle_burn_has_first_aid(self):
        _, replies = talk("bị kiến ba khoang đốt, da đỏ rát phồng nước", "bôi gì", "có lây không")
        self.assertIn("xà phòng", replies[0])
        self.assertIn("xà phòng", replies[1])
        self.assertIn("không nói bệnh này lây", replies[2])
        _, later = talk("bị kiến ba khoang đốt", "tôi còn bị đau đầu nữa thì làm sao")
        self.assertNotIn("kiến", later[1])

    def test_pain_explains_an_arm_that_cannot_be_raised(self):
        self.assertIsNone(danger_model.suspect("tôi bị đau vai phải, giơ tay lên không nổi"))
        self.assertIsNotNone(danger_model.suspect("tay phải tự nhiên giơ lên không nổi"))
        self.assertIsNotNone(danger_model.suspect("tự nhiên đau vai rồi tay yếu hẳn"))

    def test_aching_all_over_with_a_cold_is_not_a_joint_matter(self):
        _, replies = talk("tôi bị cảm mấy hôm nay, người ê ẩm")
        self.assertNotIn("Cơ Xương Khớp", replies[0])

    def test_what_to_do_while_waiting_for_an_unresponsive_relative(self):
        _, replies = talk("anh hai tui xỉn té đập đầu, giờ kêu không dậy", "ổng còn thở")
        self.assertIn("gọi 115", replies[1])
        self.assertIn("giữ đầu, cổ, lưng thẳng", replies[1])
        self.assertNotIn("Dù người đó có đỡ", replies[1])
        _, replies = talk("ba tui đang nằm bất tỉnh", "ổng không thở nữa")
        self.assertIn("ép mạnh và nhanh", replies[1])

    def test_medicine_during_an_emergency_is_answered(self):
        _, replies = talk("tôi đau bụng dữ dội từ sáng, bụng cứng ngắc", "có uống thuốc giảm đau được không")
        self.assertIn("Đừng tự uống thuốc", replies[1])
        self.assertIn("115", replies[1])

    def test_one_genital_clinic_is_named_once(self):
        _, replies = talk("em bị ngứa vùng kín, ra khí hư trắng", "khám ở đâu")
        self.assertNotIn("**Vùng kín**", replies[1])


class RoundSixteenTests(unittest.TestCase):
    """L-334..L-345: found by the conversations of artifacts/phase_14/hoi-thoai-18.json."""

    def test_lips_then_breathing_after_a_medicine_is_an_emergency(self):
        _, replies = talk("em bị nổi mẩn khắp người sau khi uống thuốc", "môi hơi sưng", "giờ khó thở nhẹ")
        self.assertIn("115", replies[1])
        self.assertIn("115", replies[2])

    def test_a_swollen_lip_or_hip_with_no_trigger_is_not_anaphylaxis(self):
        for turns in (("môi em hơi sưng vì té",), ("uống thuốc xong hông bị sưng",), ("ăn tôm xong môi không sưng, không khó thở",)):
            case, _ = talk(*turns)
            self.assertNotIn("sudden_airway_related_swelling", case["safety"]["flags"], turns)

    def test_a_scald_gets_first_aid(self):
        _, replies = talk("tui bị đổ nước sôi vô tay", "nổi bọng nước cỡ bàn tay", "bôi kem đánh răng được không")
        self.assertIn("20 phút", replies[0])
        self.assertIn("ngay trong hôm nay", replies[1])
        self.assertIn("Không nên bôi", replies[2])

    def test_new_confusion_in_an_elder_is_an_emergency(self):
        for text in ("bà ngoại tui 80 tuổi mấy nay lú lẫn, ăn ít", "sáng nay bà không nhận ra tui"):
            self.assertIn("115", talk(text)[1][0], text)

    def test_sun_then_dizzy_gets_cooling_advice(self):
        _, replies = talk("đi nắng về tui choáng váng, nhức đầu, da nóng ran", "cần đi viện không")
        self.assertIn("chỗ mát", replies[0])
        self.assertIn("30 phút", replies[1])
        self.assertIn("115", talk("tui phơi nắng cả buổi, da nóng khô không ra mồ hôi")[1][0])

    def test_a_child_drinking_milk_is_not_poisoning(self):
        for text in ("bé chịu chơi, uống được sữa", "mấy đứa nhỏ uống sữa bình thường"):
            self.assertIsNone(danger_model.suspect(text), text)

    def test_a_bare_length_corrects_the_onset(self):
        case, _ = talk("tôi 45 tuổi, sốt 2 hôm", "à không, 3 hôm")
        self.assertEqual(case["facts"]["fever"]["duration"], "3 hôm")

    def test_short_questions_are_not_recorded_as_symptoms(self):
        case, replies = talk("uống cà phê vô là xót ruột", "nên kiêng cái gì", "vậy đủ chưa")
        self.assertNotIn("kể thêm: vậy đủ chưa", json.dumps(case["complaints"], ensure_ascii=False))
        self.assertNotIn("hiện vẫn còn", replies[2])
        case, replies = talk("tôi bị đau gối trái khi leo cầu thang", "giờ quay lại chuyện của tôi")
        self.assertIn("quay lại phần của bạn", replies[1])
        self.assertNotIn("kể thêm: giờ", json.dumps(case["complaints"], ensure_ascii=False))

    def test_resting_is_not_offered_for_a_warning(self):
        _, replies = talk("đau bụng bên phải dưới từ sáng, ăn không nổi", "nghỉ ngơi có hết không")
        self.assertIn("Đừng chỉ nghỉ ngơi", replies[1])
        _, replies = talk("tự nhiên tui nặng ngực, khó thở, đổ mồ hôi hột", "tui nằm nghỉ chút được không")
        self.assertIn("Đừng nằm chờ", replies[1])

    def test_a_missed_period_is_not_sent_to_the_stomach_clinic(self):
        _, replies = talk("em trễ kinh 2 tuần, hay buồn nôn buổi sáng")
        self.assertIn("Sản phụ khoa", replies[0])
        self.assertNotIn("Tiêu hóa", replies[0])


class RoundSeventeenTests(unittest.TestCase):
    """L-346..L-353: found by the conversations of artifacts/phase_14/hoi-thoai-19.json."""

    def test_a_dog_bite_is_seen_the_same_day(self):
        _, replies = talk("chó nhà hàng xóm cắn tui chảy máu ở bắp chân", "con chó đó chưa tiêm phòng",
                          "rửa rồi, chừng nào đi chích cũng được hả")
        self.assertIn("15 phút", replies[0])
        self.assertNotIn("Cơ Xương Khớp", replies[0])
        self.assertIn("hôm nay", replies[1])
        self.assertIn("Không nên để lâu", replies[2])

    def test_first_aid_follows_a_child_burn(self):
        _, replies = talk("con tui 4 tuổi bị dầu sôi văng trúng tay", "đỏ rát, có bóng nước nhỏ", "bôi mỡ trăn được không")
        for reply in replies:
            self.assertIn("20 phút", reply)
        self.assertNotIn("trong lòng", replies[1])

    def test_confusion_since_this_morning_is_an_emergency(self):
        self.assertIn("115", talk("ông nội sáng giờ nói nhảm, không biết ai hết")[1][0])

    def test_the_guesser_stays_quiet_on_a_bare_what_now(self):
        for text in ("làm sao bây giờ", "vậy giờ phải làm sao đây", "ổng đang ngồi đó"):
            found = danger_model.suspect(text)
            self.assertTrue(found is None or found["id"] not in {"T04", "T24"}, (text, found))

    def test_two_days_only_corrects_the_onset(self):
        case, _ = talk("tui đau họng từ 5 ngày nay", "nhầm, 2 ngày thôi")
        self.assertEqual(case["facts"]["sore_throat"]["duration"], "2 ngày")

    def test_sleepless_nights_are_heard_and_answered(self):
        case, replies = talk("tui thức trắng mấy đêm nay", "làm sao ngủ được")
        self.assertIn("khó ngủ", json.dumps(case["complaints"], ensure_ascii=False) + replies[0].lower())
        self.assertIn("Chăm sóc", replies[1])
        self.assertNotIn("kể thêm: làm sao", json.dumps(case["complaints"], ensure_ascii=False))

    def test_what_now_is_not_a_symptom(self):
        _, replies = talk("ho", "sút cân nữa", "sao đây")
        self.assertNotIn("Đã ghi: “sao đây”", replies[2])

    def test_medicine_during_an_allergy_emergency(self):
        _, replies = talk("ăn tôm hồi nãy giờ nổi mề đay", "giờ cái môi sưng vều lên", "uống thuốc dị ứng được không")
        self.assertIn("adrenaline", replies[2])
        self.assertIn("115", replies[2])


class RoundEighteenTests(unittest.TestCase):
    """L-354..L-357: found by the conversations of artifacts/phase_14/hoi-thoai-20.json."""

    def test_wishing_to_die_to_be_done_with_it_is_a_crisis(self):
        for text in ("nhiều lúc nghĩ chết cho xong", "thà chết cho rồi", "tui nghĩ đến cái chết hoài"):
            case, replies = talk(text)
            self.assertIn("self_harm_risk", case["safety"]["flags"], text)
            self.assertIn("096 306 1414", replies[0], text)
        for text in ("thôi chết rồi quên uống thuốc", "đau răng muốn chết"):
            self.assertNotIn("self_harm_risk", talk(text)[0]["safety"]["flags"], text)

    def test_pain_that_moves_to_the_lower_right_a_turn_later(self):
        _, replies = talk("tôi bị đau bụng từ sáng", "đau quanh rốn", "giờ chuyển xuống bên phải dưới rồi")
        self.assertIn("ruột thừa", replies[2])
        self.assertNotIn("chưa hiểu", replies[2])
        _, replies = talk("tôi bị đau bụng từ sáng", "chân bên phải dưới đầu gối cũng đau")
        self.assertNotIn("ruột thừa", replies[1])

    def test_how_long_a_burn_takes_is_a_question(self):
        case, replies = talk("phỏng bô xe máy ở bắp chân", "mấy bữa mới lành")
        self.assertIn("không nêu số ngày", replies[1])
        self.assertNotIn("bắt đầu: mấy bữa", json.dumps(case["complaints"], ensure_ascii=False))

    def test_a_house_cat_scratch_still_needs_a_look(self):
        _, replies = talk("bị mèo cào nhẹ ở tay, rướm máu", "mèo nhà nuôi")
        self.assertIn("vẫn nên đi khám", replies[1])


class RoundNineteenTests(unittest.TestCase):
    """L-358..L-362: found by replaying batches 19 and 20 with the free models."""

    def test_a_warning_keeps_the_first_aid(self):
        alert = safety.emergency_reply(("severe_bleeding",))
        conv = {"turn_count": 1, "messages": [{"role": "user", "content": "chó nhà hàng xóm cắn tui chảy máu ở bắp chân"}]}
        for text in ("chó nhà hàng xóm cắn tui chảy máu ở bắp chân", "rửa rồi, chừng nào đi chích cũng được hả"):
            reply = intake.with_first_aid(alert, text, conv)
            self.assertIn("xà phòng", reply, text)
            self.assertIn("Ưu tiên an toàn", reply, text)
        child = intake.with_first_aid(alert, "con tui 4 tuổi bị dầu sôi văng trúng tay", {"messages": [], "turn_count": 1})
        self.assertIn("20 phút", child)
        self.assertIsNone(intake.with_first_aid(alert, "tui đau ngực quá", {"messages": [], "turn_count": 1}))
        self.assertIsNone(intake.with_first_aid(alert, "tui bị chó cắn", {"messages": [], "turn_count": 1}, ("self_harm_risk",)))

    def test_asking_when_to_get_a_shot_is_not_asking_to_take_something(self):
        self.assertIsNone(safety.no_self_medicine("rửa rồi, chừng nào đi chích cũng được hả"))
        self.assertIsNone(safety.no_self_medicine("có cần tiêm ngừa không"))
        self.assertIsNotNone(safety.no_self_medicine("uống thuốc giảm đau được không"))

    def test_waiting_until_the_evening_is_answered_no(self):
        _, replies = talk("ông nội tui sáng giờ nói nhảm, không biết ai hết", "có nên đợi chiều rồi đưa đi không")
        self.assertIn("115", replies[1])
        conv = {"messages": [], "safety_flags": []}
        said = safety.still_urgent("có nên đợi chiều rồi đưa đi không", conv, safety.emergency_reply(("severe_bleeding",)))
        self.assertTrue(said.startswith("**Đừng đợi."), said)

    def test_a_model_cannot_read_food_into_loneliness(self):
        answer = json.dumps({"act": "emotion", "findings": [{"code": "loss_of_appetite", "state": "present", "who": "self",
                                                            "quote": "không muốn gặp ai"}]}, ensure_ascii=False)
        self.assertEqual(intake.decode(answer, "dạo này tui buồn lắm, không muốn gặp ai")["findings"], [])
        answer = json.dumps({"act": "symptom", "findings": [{"code": "loss_of_appetite", "state": "present", "who": "self",
                                                            "quote": "không muốn ăn"}]}, ensure_ascii=False)
        self.assertEqual(len(intake.decode(answer, "dạo này tui không muốn ăn")["findings"]), 1)

    def test_a_grandparent_is_someone_else(self):
        case, replies = talk("ông nội sáng giờ nói nhảm, không biết ai hết")
        self.assertIn("người bạn vừa nhắc", replies[0])
        self.assertFalse(case.get("urgent"))


class RoundTwentyTests(unittest.TestCase):
    """L-363..L-365: the second replay with the free models."""

    def test_a_fall_under_a_warning_keeps_do_not_lift(self):
        conv = {"messages": [], "turn_count": 1}
        reply = intake.with_first_aid(safety.emergency_reply(("head_injury_warning",), other_person=True),
                                      "bà ngoại tui té trong nhà tắm, không đứng dậy được", conv)
        self.assertIn("đừng tự nâng", reply)
        self.assertIsNone(intake.with_first_aid("cảnh báo", "ổng té, gọi không dậy mà còn thở", {"messages": [], "turn_count": 1},
                                                ("unresponsive",)))

    def test_sitting_there_is_not_getting_better(self):
        _, replies = talk("má tui tự nhiên nói đớ, tay phải yếu", "bả đang ngồi đó")
        self.assertNotIn("có đỡ", replies[1])
        _, replies = talk("má tui tự nhiên nói đớ, tay phải yếu", "bả đỡ rồi")
        self.assertIn("có đỡ", replies[1])
        _, replies = talk("má tui tự nhiên nói đớ, tay phải yếu", "có nên đợi chiều rồi đưa đi không")
        self.assertIn("Đừng đợi", replies[1])

    def test_a_sore_groin_is_not_asked_about_as_a_thunderclap_headache(self):
        found = danger_model.suspect("bả kêu đau háng")
        self.assertNotEqual((found or {}).get("id"), "S05")


class RoundTwentyOneTests(unittest.TestCase):
    """L-367 trở đi: lô câu khó khi bật model, rồi chạy lại cả khi tắt."""

    def test_a_model_yes_needs_words_about_the_sign_asked(self):
        asked = "Gối có sưng nhiều, nóng đỏ kèm sốt, hoặc bạn không đứng chịu lực được không?"
        self.assertFalse(intake._model_yes("leo lầu là nhói", asked))
        for text in ("nó phồng lên một cục", "đứng dậy không nổi", "có, hơi nóng"):
            self.assertTrue(intake._model_yes(text, asked), text)

    def test_a_guess_is_answered_and_a_side_is_not_a_guess(self):
        _, replies = talk("dạo này đầu gối tui nó kêu lụp cụp", "bên trái á", "mà cái đó có phải thoái hóa hông")
        self.assertNotIn("Tóm lại", replies[1])
        self.assertIn("không thể biết có phải **thoái hóa**", replies[2])

    def test_thirst_beside_diarrhoea_is_fluid_loss_not_a_sore_mouth(self):
        case, replies = talk("sáng giờ tui đi cầu 5 lần, phân lỏng", "giờ khát nước quá trời, môi khô queo", "tui có cần đi viện chưa")
        self.assertIn("mất nước", replies[1])
        self.assertIn("ngay trong ngày", replies[2])
        self.assertNotIn("Răng Hàm Mặt", " ".join(replies))

    def test_taking_back_the_pain_keeps_fever_unsaid(self):
        case, _ = talk("tui đau họng mấy bữa nay", "không, ý tui là ngứa cổ chứ không đau")
        self.assertNotIn("fever", case["facts"])
        self.assertNotEqual(case["facts"].get("sore_throat", {}).get("state"), "present")

    def test_a_small_child_wheezing_or_not_eating(self):
        case, replies = talk("con bé nhà em 3 tuổi ho mấy hôm nay", "đêm nó thở khò khè", "còn em thì bị mất tiếng",
                             "bé ăn uống kém hẳn", "vậy giờ em đưa nó đi đâu khám")
        self.assertIn("khoa Nhi", replies[0])
        self.assertNotIn("bắt đầu phiên mới", replies[0])
        self.assertIn("ngay trong hôm nay", replies[1])
        self.assertIn("trong hôm nay", replies[3])
        self.assertIn("khoa Nhi", replies[4])
        self.assertNotIn("cough", case["facts"])

    def test_a_diabetic_foot_sore_is_seen_today(self):
        _, replies = talk("tui bị tiểu đường mấy năm nay, giờ vết xước ở bàn chân lâu lành quá", "nó hơi đỏ và nóng", "có sao không")
        self.assertIn("ngay trong hôm nay", replies[0])
        self.assertIn("gạc sạch", replies[0])
        self.assertIn("trong hôm nay", replies[2])

    def test_weight_going_with_night_sweats_late_period_and_a_breast_lump(self):
        self.assertIn("vài ngày tới", talk("mệt cả tháng rồi", "sụt mất mấy ký")[1][1])
        _, replies = talk("mấy nay tui đau bụng dưới", "trễ kinh mấy hôm rồi")
        self.assertIn("thử thai", replies[1])
        self.assertIn("tuyến vú", talk("em sờ thấy cục ở ngực, sợ quá")[1][0])
        self.assertNotIn("sụt cân", talk("tui đang ăn kiêng, giảm được mấy ký")[1][0].lower())

    def test_asking_whether_to_go_after_a_same_day_warning(self):
        conv = {"messages": [{"role": "bot", "content": "Hãy liên hệ cơ sở y tế để được đánh giá trong ngày."}], "facts": {}}
        self.assertIn("Có, bạn nên đi khám", intake.short_turns("có cần đi khám gấp không con", conv))

    def test_dizzy_words_and_both_and_are_read_right(self):
        case, _ = talk("kiểu như lâng lâng, đứng lên là tối sầm")
        self.assertEqual(case["facts"].get("dizziness", {}).get("state"), "present")
        case, _ = talk("tui vừa ê răng vừa nhức đầu")
        self.assertNotEqual(case["facts"].get("headache", {}).get("severity"), "low")


class RoundTwentyTwoTests(unittest.TestCase):
    def test_follow_ups_about_a_relatives_condition_use_its_page(self):
        _, replies = talk("mẹ em vừa được bác sĩ nói là cao huyết áp", "em lo quá, không biết chăm sao",
                          "mẹ ăn mặn lắm, nói hoài không nghe")
        self.assertIn("Chăm sóc người nhà", replies[1])
        self.assertIn("ăn mặn", replies[2])
        self.assertIn("nhs.uk/conditions/high-blood-pressure", replies[2])
        _, replies = talk("ba tui mới phát hiện bị gout", "ổng cứ nhậu hoài", "khi nào thì phải đi khám")
        self.assertIn("rượu bia", replies[1])
        self.assertIn("Người nhà bạn", replies[2])
        self.assertNotIn("bạn bị bệnh gì", replies[2])

    def test_own_symptoms_are_not_answered_from_the_relatives_page(self):
        case, replies = talk("mẹ em vừa được bác sĩ nói là cao huyết áp", "còn tui thì đang đau đầu")
        self.assertNotIn("người nhà", replies[1].lower())
        self.assertEqual(case["facts"].get("headache", {}).get("state"), "present")

    def test_a_grumble_about_family_is_not_sent_to_a_new_session(self):
        reply = talk("mẹ em ăn mặn lắm, nói hoài không nghe")[1][0]
        self.assertNotIn("bắt đầu phiên mới", reply)

    def test_hiccups_mouth_ulcer_causes_and_what_now(self):
        self.assertIn("nhs.uk/symptoms/hiccups", talk("nấc cụt hoài thì làm sao")[1][0])
        reply = talk("tui bị nhiệt miệng là thiếu gì")[1][0]
        self.assertIn("thiếu vi chất", reply)
        self.assertLess(reply.index("Vì sao"), reply.index("khoa Răng Hàm Mặt"))
        reply = talk("tui đau bụng", "giờ sao đây")[1][1]
        self.assertIn("khám ở", reply)
        self.assertIn("115", reply)

    def test_a_weight_on_the_chest_is_not_a_breast_lump(self):
        reply = talk("tui thấy như có cục đá đè lên ngực")[1][0]
        self.assertNotIn("tuyến vú", reply)

    def test_the_same_next_step_is_not_pasted_twice(self):
        _, replies = talk("bác 68 tuổi, dạo này đi bộ một đoạn là hụt hơi", "nằm xuống là khó thở, phải kê 2 cái gối")
        self.assertIn("vẫn như trên", replies[1])


class RoundTwentyThreeTests(unittest.TestCase):
    def test_a_passed_stroke_sign_in_a_relative_is_still_urgent(self):
        _, replies = talk("ba tui 60 tuổi tự nhiên nói đớ, tay phải cầm không được đũa", "chừng 10 phút rồi hết",
                          "vậy khỏi đưa đi khám hả")
        for reply in replies[1:]:
            self.assertIn("115", reply)
            self.assertNotIn("trong lòng thế nào", reply)

    def test_a_sick_childs_thirst_and_sleep(self):
        _, replies = talk("con tui 3 tuổi ói từ tối qua", "bé cứ đòi uống nước hoài", "giờ bé ngủ rồi, có nên kêu dậy không")
        self.assertIn("thiếu nước", replies[1])
        self.assertIn("gọi bé dậy", replies[2])
        self.assertIn("115", replies[2])

    def test_where_a_pain_travels_is_kept(self):
        case, replies = talk("tui đau lưng từ hôm qua, lan xuống chân trái")
        self.assertIn("lan xuống chân trái", case["summary_text"])
        self.assertTrue(replies[0].rstrip().endswith("?"), replies[0][-120:])

    def test_fear_after_a_warning_is_heard_and_the_warning_stays(self):
        _, replies = talk("em đang có thai 3 tháng, bị ra chút máu", "em sợ quá")
        self.assertIn("bạn không một mình", replies[1])
        self.assertIn("115", replies[1])

    def test_a_named_condition_is_not_fronted_by_a_general_invitation(self):
        _, replies = talk("Tui bị COVID-19.", "giờ tui nên làm gì")
        self.assertTrue(replies[0].startswith("Mình ghi nhận"))
        self.assertIn("covid-19", replies[1])
        self.assertIn("COVID", replies[1])


class NamedJointTests(unittest.TestCase):
    def test_a_model_general_joint_code_keeps_which_joint(self):
        local = local_nlu.read("đau cổ chân khi đi")
        model = {"findings": [{"code": "joint_pain", "state": "present", "who": "self", "quote": "đau cổ chân"}],
                 "details": [], "act": "other"}
        rows = local_nlu.combine(model, local)["findings"]
        self.assertIn("joint_pain", [row["code"] for row in rows])
        self.assertIn("đau cổ chân", [row["quote"] for row in rows if row["code"] == "other"])


class RoundTwentyFourTests(unittest.TestCase):
    def test_another_complaint_gets_its_own_start(self):
        case, replies = talk("mấy bữa nay tui vừa ê răng vừa nhức nửa đầu", "còn đầu thì mới hôm qua")
        self.assertEqual(case["facts"]["headache"]["temporal"], "hôm qua")
        self.assertIn("hôm qua", replies[1])
        self.assertNotIn("còn đầu", " ".join(case.get("complaints") or []))

    def test_a_cut_model_quote_keeps_the_patients_words(self):
        local = local_nlu.read("nước tiểu đục và hôi")
        model = {"findings": [{"code": "other", "state": "present", "who": "self", "quote": "hôi"}], "details": [], "act": "other"}
        rows = local_nlu.combine(model, local)["findings"]
        self.assertIn("đục", " ".join(row["quote"] for row in rows))
        self.assertNotIn("hôi", [row["quote"] for row in rows])

    def test_a_frustrated_patient_is_offered_a_way_on(self):
        _, replies = talk("sao hỏi hoài một câu vậy", "bạn chẳng giúp được gì")
        self.assertIn("chưa đúng ý", replies[1])

    def test_what_to_eat_is_not_read_as_a_stomach_complaint(self):
        _, replies = talk("ăn gì để tốt cho dạ dày")
        self.assertNotIn("Chỗ đó đang bị sao", replies[0])


class MissedEmergencyTests(unittest.TestCase):
    def urgent(self, *turns):
        _, replies = talk(*turns)
        self.assertIn("115", replies[-1], turns)
        return replies[-1]

    def test_heart_like_pain_in_the_middle_of_the_chest(self):
        self.urgent("tui bị đau giữa ngực như đá đè, vã mồ hôi")

    def test_fever_gone_but_belly_pain_and_vomiting(self):
        self.urgent("tui sốt cao 3 ngày rồi, nhức mỏi khắp người", "giờ hết sốt mà đau bụng dữ, ói hoài")

    def test_a_child_jerking_with_eyes_rolled(self):
        self.urgent("bé nhà chị 8 tháng sốt 39 độ", "giờ người nó giật giật, mắt trợn")

    def test_wild_mushrooms_and_vomiting(self):
        self.urgent("cả nhà ăn nấm hái ngoài vườn, giờ ai cũng ói")

    def test_taking_the_whole_strip_to_end_it_brings_the_helpline(self):
        self.assertIn("096 306 1414", self.urgent("tui nghĩ hay là uống hết vỉ thuốc ngủ cho xong"))

    def test_a_confused_diabetic_may_need_sugar_but_only_if_able_to_swallow(self):
        reply = self.urgent("má tui 75 tuổi bữa nay tự nhiên lẫn lộn, không biết ai", "bả có tiểu đường",
                            "cho bả uống nước đường được hông")
        self.assertIn("nuốt an toàn", reply)
        self.assertIn("Đừng cho ăn uống gì", reply)

    def test_cannot_pee_with_a_tight_belly(self):
        self.urgent("hai ngày nay không đi tiểu được, bụng căng đau")
        self.assertIn("snake_bite", red_flags("tui sợ quá, bị rắn cắn rồi"))

    def test_more_everyday_emergencies(self):
        for message in ("ông ngoại tự nhiên nửa người bên trái yếu xìu", "bé ói hoài, lừ đừ, mắt trũng", "tui bị té xe đập đầu, giờ buồn ngủ quá",
                        "bụng đau dữ dội bên phải dưới, sốt", "má tui đổ mồ hôi lạnh, run tay, xỉu, bả bị tiểu đường"):
            self.assertTrue(red_flags(message), message)

    def test_look_alike_sentences_stay_calm(self):
        for message in ("uống thuốc hạ sốt rồi đau bụng dưới", "ổng trợn mắt nhìn tui", "tui đau bụng dưới, hết sốt rồi",
                        "tui sợ bị rắn cắn khi đi rừng"):
            self.assertEqual(red_flags(message), [], message)


if __name__ == "__main__":
    unittest.main()
