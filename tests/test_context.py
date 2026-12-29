"""Hội thoại người dùng tự thử: mọi ý về răng phải vào một hồ sơ, không sinh triệu chứng giả."""
import json
import unittest
from unittest.mock import patch

import tests  # noqa: F401 — database riêng, không gọi ra ngoài
import answers
import re
import companion
import danger_model
from conversation import new_conversation
from safety import assess_safety
from nlp import OTHER_PERSON, subject_text
from chatbot import guidance_data
import json
import intake
import local_nlu
from app import app
from local_nlu import read
from nlp import extract_symptoms_with_context

TOOTH = ["tôi bị đau răng khôn", "má có hơi sưng nhẹ, cổ không bị sưng, có khó há miệng nhưng không khó nuốt",
         "tôi đã uống thuốc 4 liều rồi nhưng vẫn không bớt, tính đến tối nay đã được tổng cộng 6 liều",
         "đau bắt đầu từ 2 ngày trước", "tôi bị đau ngay bên hàm phải theo tay phải của tôi",
         "khi há miệng thì bắt đầu đau nhiều còn bình thường thì không sao"]


def talk(turns):
    app.testing = True
    client = app.test_client()
    replies = []
    for text in turns:
        client.post("/api/chat", json={"message": text}).get_data()
        replies.append(client.get("/api/case").get_json()["messages"][-1]["content"])
    return client, replies


class ContextTests(unittest.TestCase):
    def test_onset_wording_is_not_a_headache(self):
        for text in (TOOTH[-1], "bat dau dau nhieu tu hom qua", "lúc đầu đau nhẹ giờ đau nhiều"):
            self.assertNotIn("headache", extract_symptoms_with_context(text).get("confirmed", []), text)
            self.assertNotIn("headache", [row["code"] for row in read(text)["findings"]], text)
        self.assertIn("headache", extract_symptoms_with_context("bắt đầu đau đầu từ sáng")["confirmed"])

    def test_the_tooth_story_stays_one_record_without_a_model(self):
        client, replies = talk(TOOTH)
        case = client.get("/api/case").get_json()
        self.assertEqual(len(case["complaint_cards"]), 1, case["complaints"])
        self.assertIn("ngay trong hôm nay", replies[1])
        self.assertIn("đi khám sớm", replies[2])
        self.assertNotIn("Về liều thuốc", replies[2])
        self.assertNotIn("headache", case["facts"])
        note = client.get("/api/pharmacy").get_json()["text"]
        self.assertIn("6 liều", note)
        self.assertNotIn("Đau đầu", note)
        self.assertNotIn("dấu hiệu nặng", note)

    def test_the_model_says_which_complaint_a_phrase_belongs_to(self):
        answers = iter([
            {"findings": [{"code": "other", "state": "present", "who": "self", "quote": "đau bụng dưới", "of": -1}]},
            {"findings": [{"code": "other", "state": "present", "who": "self", "quote": "căng tức khó chịu", "of": 0}]},
        ])

        def understand(message, conv, deadline=None):
            data = {"act": "health_report", "details": [], "risk": "none", "danger": [], **next(answers)}
            return intake.decode(json.dumps(data), message), {"status": "ok", "provider": "test"}

        with patch("intake.active", return_value=True), patch("intake.understand", understand), \
                patch("providers.chat_configuration", return_value={
                    "provider": "semantic", "cloud_chat": True, "semantic_enabled": True, "semantic_automatic": True,
                    "groq_ready": True, "model": "test", "mode": "semantic"}), \
                patch("companion.active", return_value=False), patch("app.claim_cloud_attempt", return_value=True):
            client, _ = talk(["cái đó đau bụng dưới quá", "cứ căng tức khó chịu"])
        self.assertEqual(len(client.get("/api/case").get_json()["complaint_cards"]), 1)

    def test_a_pain_detail_is_not_pinned_on_an_earlier_tiredness(self):
        client, replies = talk(["tôi bị đau răng khôn và khá lười để làm gì đó", "má có hơi sưng",
                                "đau vừa, há miệng hơi khó ngoài ra không ảnh hưởng nhiều"])
        note = client.get("/api/pharmacy").get_json()["text"]
        self.assertNotIn("bối cảnh: đau vừa", note, replies)
        self.assertNotIn("thêm về mệt mỏi", replies[-1])

    def test_a_degree_is_not_filed_as_the_onset(self):
        client, replies = talk(["tôi bị đau răng khôn", "không sưng, há miệng bình thường",
                                "đau vừa, há miệng hơi khó ngoài ra không ảnh hưởng nhiều"])
        details = client.get("/api/case").get_json()["complaint_cards"][0]["details"]
        self.assertFalse([row for row in details if row["label"] == "bắt đầu"], details)

    def test_a_late_degree_still_goes_to_the_complaint(self):
        client, replies = talk([*TOOTH[:5], "bắt đầu từ 2 ngày trước",
                                "đau vừa, há miệng hơi khó ngoài ra không ảnh hưởng nhiều"])
        self.assertIn("đau vừa", " ".join(client.get("/api/case").get_json()["complaints"]), replies[-1])

    def test_screening_reads_each_clause(self):
        question = "Má, quanh mắt hoặc cổ có bị sưng, hoặc bạn khó há miệng, khó nuốt không?"
        self.assertTrue(intake.screen_reply("má có hơi sưng nhẹ, cổ không bị sưng", question)[0])
        self.assertEqual(intake.screen_reply("không sưng, không khó nuốt", question)[0], [])
        self.assertEqual(intake.screen_reply("há miệng bình thường", question)[0], [])


class OtherSituationTests(unittest.TestCase):
    """Các tình huống ngoài đau răng: trẻ sốt, người khác, câu hỏi chen ngang."""

    def test_a_sick_child_is_remembered_and_the_warning_is_not_repeated(self):
        _, replies = talk(["con tui 3 tuổi nó sốt từ tối qua", "cặp nhiệt 39 độ 2", "nó ói 2 lần, hổng chịu uống nước"])
        self.assertIn("39 độ 2", replies[1])
        self.assertLess(len(replies[1]), len(replies[0]))
        self.assertIn("đưa bé đi khám **ngay**", replies[2])

    def test_an_emergency_for_someone_else_stays_after_he_feels_better(self):
        _, replies = talk(["ba tui 70 tuổi than tức ngực, vã mồ hôi", "ổng đỡ rồi"])
        self.assertIn("115", replies[1], replies)

    def test_questions_are_not_written_down_as_complaints(self):
        _, replies = talk(["tui bị ho 2 hôm nay", "tui khỏi ho chưa vậy", "lây cho người nhà được hông"])
        self.assertIn("vẫn đang có: ho", replies[1])
        self.assertIn("rửa tay", replies[2], replies)

    def test_thanks_are_not_recorded(self):
        _, replies = talk(["tui buồn quá ngủ không được", "cảm ơn nha, nói chuyện thấy đỡ hơn chút"])
        self.assertNotIn("Đã ghi: “cảm ơn", replies[1])

    def test_tiredness_with_no_appetite_is_recorded(self):
        client, _ = talk(["mệt mệt sao á, ăn không vô"])
        self.assertIn("fatigue", client.get("/api/case").get_json()["facts"])

    def test_the_model_cannot_add_urination_from_thirst_or_a_normal_report(self):
        understood = {"mentions": [], "all_mentions": []}
        for message, quote in (("mà thấy khát nước hoài", "khát nước hoài"), ("đi tiểu vẫn bình thường", "đi tiểu vẫn bình thường")):
            intake.add_findings(message, understood, {"findings": [
                {"code": "frequent_urination", "state": "present", "who": "self", "quote": quote}]}, {})
        self.assertNotIn("frequent_urination", understood.get("confirmed", []))

    def test_broken_model_json_keeps_the_risk_and_danger_fields(self):
        early = '{"act":"other","findings":[],"details":[]},"risk":"self_harm","danger":[]}'
        self.assertEqual(intake.decode(early, "x")["risk"], "self_harm")
        for tail in (' }', ' {"act":"oth'):
            self.assertEqual(intake.decode('{"act":"emotion","findings":[],"details":[]}' + tail, "x")["act"], "emotion")

    def test_a_feverish_child_alone_is_not_an_emergency(self):
        found = {"danger": [{"kind": "child", "who": "other", "quote": "nó sốt từ tối qua"}]}
        self.assertEqual(intake.danger_flags("con tui 3 tuổi nó sốt từ tối qua", found), (set(), set()))

    def test_southern_not_is_not_a_sore_hip_and_elder_self_address_is_the_speaker(self):
        understood = {"mentions": [], "all_mentions": []}
        intake.add_findings("hông có sốt", understood, {"findings": [
            {"code": "flank_pain", "state": "present", "who": "self", "quote": "hông có sốt"}]}, {})
        self.assertNotIn("flank_pain", understood.get("confirmed", []))
        message = "bác 68 tuổi, hai cái đầu gối kêu lụp cụp"
        answer = json.dumps({"act": "health_report", "details": [], "findings": [
            {"code": "other", "state": "present", "who": "other", "quote": "đầu gối kêu lụp cụp"}]}, ensure_ascii=False)
        self.assertEqual(intake.decode(answer, message)["findings"][0]["who"], "self")

    def test_creaking_knees_open_a_record_without_a_model(self):
        client, replies = talk(["hai cái đầu gối kêu lụp cụp", "leo thang ê ẩm lắm"])
        lines = client.get("/api/case").get_json()["complaints"]
        self.assertEqual(len(lines), 1, replies)
        self.assertIn("leo thang", lines[0])

    def test_a_denial_is_never_stored_as_present(self):
        """The model quotes the denial itself; reading from the quote must not flip it."""
        result = {"findings": [{"code": "swollen_legs", "state": "absent", "who": "self", "quote": "không phù tay chân"}]}
        for known in ({}, {"swollen_legs": {"state": "present"}}):
            understood = {}
            intake.add_findings("không phù tay chân", understood, result, known)
            self.assertEqual(understood.get("denied"), ["swollen_legs"], understood)
            self.assertNotIn("swollen_legs", understood.get("confirmed", []))

    def test_a_swollen_cheek_is_not_a_swollen_leg(self):
        for message, quote in (("bị sưng nhẹ ở bên má phải", "sưng nhẹ ở bên má phải"),
                               ("tay chân không sao, chỉ sưng má", "sưng má"), ("sưng chân răng", "sưng chân răng")):
            understood = {}
            intake.add_findings(message, understood, {"findings": [
                {"code": "swollen_legs", "state": "present", "who": "self", "quote": quote}]}, {})
            self.assertFalse(understood.get("confirmed"), message)

    def test_a_toothache_told_with_sadness_is_still_recorded(self):
        conv = {"facts": {}, "turn_count": 1}
        message = "tôi cảm thấy buồn quá vì tôi thấy mình đang bị đau răng khôn"
        intake.update_complaints(message, conv, {"act": "health_report", "details": [], "findings": [
            {"code": "other", "state": "present", "who": "self", "quote": "đau răng khôn"}]}, coded=False, feeling=True)
        self.assertEqual([row["text"] for row in conv["complaints"]], ["đau răng khôn"])

    def test_a_flushed_face_and_a_shoulder_blade_are_read_as_what_they_are(self):
        self.assertNotIn("eye_redness", extract_symptoms_with_context("mặt đỏ bừng khi ra nắng")["confirmed"])
        client, replies = talk(["bả vai nhức mỗi khi giơ tay lên"])
        self.assertNotIn("người khác", replies[0])
        self.assertTrue(any("vai" in line for line in client.get("/api/case").get_json()["complaints"]), replies)

    def test_recovery_without_a_model_updates_the_sign_on_file(self):
        client, replies = talk(["tui bị phù chân", "à không, chân hết phù rồi"])
        self.assertNotEqual(client.get("/api/case").get_json()["facts"]["swollen_legs"]["state"], "present", replies)

    def test_a_side_already_told_is_not_asked_again(self):
        conv = {"complaints": [{"text": "đau răng khôn", "state": "present", "kind": "tooth", "asked": ["screen", "onset"],
                                "details": {"signs": "sưng nhẹ ở bên má phải", "onset": "hôm qua"}}]}
        self.assertNotIn("vị trí", intake.next_complaint_question(conv) or "")

    def test_saying_it_again_keeps_the_question_that_was_asked(self):
        client, replies = talk(["tôi bị đau răng khôn", "tôi bị đau răng khôn",
                                "có khó há miệng và bị sưng nhẹ ở bên má phải"])
        line = client.get("/api/case").get_json()["complaints"][0]
        self.assertNotIn("kể thêm", line)
        self.assertNotIn("kèm theo: miệng và bị", line)
        self.assertIn("ngay trong hôm nay", replies[-1])

    def test_signs_answered_late_still_count(self):
        client, replies = talk(["tôi bị đau răng khôn", "đau từ hôm qua", "giờ má sưng với khó há miệng"])
        self.assertIn("ngay trong hôm nay", replies[-1], replies)

    def test_a_new_thing_after_and_is_not_glued_to_the_part_before(self):
        self.assertNotIn("miệng và bị sưng", [row["quote"] for row in read("khó há miệng và bị sưng ở má")["findings"]])

    def test_a_joint_code_from_the_model_keeps_which_joint(self):
        message = "con ơi bà đau cái khớp gối quá"
        model = {"act": "health_report", "details": [], "findings": [
            {"code": "joint_pain", "state": "present", "who": "self", "quote": "đau cái khớp gối"}]}
        rows = local_nlu.combine(model, read(message))["findings"]
        self.assertIn("joint_pain", [row["code"] for row in rows])
        self.assertTrue(any("gối" in row.get("name", "") for row in rows), rows)

    def test_stinging_told_in_the_next_clause_still_counts(self):
        self.assertIn("burning_urination", extract_symptoms_with_context("đi tiểu liên tục, mỗi lần buốt muốn khóc")["confirmed"])
        for other in ("ăn đồ lạnh mỗi lần buốt", "đi tiểu liên tục, không buốt", "đi tiểu bình thường, uống lạnh thì ê"):
            self.assertNotIn("burning_urination", extract_symptoms_with_context(other)["confirmed"], other)


class QuestionTests(unittest.TestCase):
    """Questions inside the scope are answered from sourced text and never written down as symptoms."""

    def test_a_question_about_a_disease_records_nothing(self):
        client, replies = talk(["sốt xuất huyết có dấu hiệu gì"])
        case = client.get("/api/case").get_json()
        self.assertEqual(case["facts"], {})
        self.assertIn("nổi hạch", replies[0])
        self.assertIn("chưa có bác sĩ thẩm định", replies[0])

    def test_a_short_question_takes_its_topic_from_the_story(self):
        client, replies = talk(["tôi bị đau răng khôn", "chườm nóng được không", "bao lâu thì hết"])
        self.assertIn("không nói riêng về “chườm”", replies[1])
        self.assertIn("không nêu bao lâu", replies[2])
        self.assertEqual(len(client.get("/api/case").get_json()["complaints"]), 1)
        self.assertNotIn("kể thêm", client.get("/api/case").get_json()["complaints"][0])

    def test_child_fever_question_uses_the_child_thresholds(self):
        _, replies = talk(["con tôi bị sốt", "mấy độ thì phải đi viện"])
        self.assertIn("dưới 3 tháng", replies[1])

    def test_a_question_with_a_danger_sign_is_not_treated_as_reading(self):
        for message in ("đau ngực khó thở có sao không", "bé li bì có nguy hiểm không"):
            self.assertFalse(answers.pure(message), message)

    def test_medicine_questions_stay_with_the_pharmacy_rules(self):
        self.assertIsNone(answers.kind_of("đau răng uống thuốc gì được không"))

    def test_the_cards_name_no_drug_or_dose(self):
        text = json.dumps(answers.knowledge(), ensure_ascii=False).lower()
        self.assertFalse(re.findall(r"paracetamol|ibuprofen|amoxicillin|\d+ ?mg\b", text))
        for card in answers.knowledge()["cards"]:
            self.assertTrue(card["url"].startswith("https://www.nhs.uk/"), card["id"])

    def test_a_supposed_illness_is_not_answered_from_a_card(self):
        self.assertIsNone(answers.reply("Giả sử tui bị ho thì phải làm sao?"))
        self.assertFalse(answers.pure("nếu bị sốt thì có nguy hiểm không"))

    def test_a_story_ending_in_a_question_is_still_written_down(self):
        client, _ = talk(["mấy bữa nay em ho quá trời, đêm ngủ không được, lo quá không biết có sao không"])
        self.assertIn("cough", client.get("/api/case").get_json()["facts"])
        for message in ("em ho mất ngủ có sao không", "tui ho có lây không", "đau bụng tiêu chảy ăn gì được không",
                        "sốt 3 ngày rồi có nguy hiểm không", "ho nhiều thì làm sao để đỡ"):
            self.assertFalse(answers.pure(message), message)
        for message in ("sốt xuất huyết có nguy hiểm không", "ho có lây không", "đau dạ dày nên kiêng gì",
                        "chườm nóng được không"):
            self.assertTrue(answers.pure(message), message)

    def test_cooking_is_outside_the_scope(self):
        _, replies = talk(["bạn biết nấu phở không"])
        self.assertIn("nằm ngoài phần mình làm được", replies[0])


class QuotaTests(unittest.TestCase):
    """Free models allow few calls a day; easy turns must not spend them."""

    def test_easy_turns_do_not_call_a_model(self):
        for message in ("xin chào", "cảm ơn nha", "dạ không", "ok bạn", "sốt xuất huyết có dấu hiệu gì"):
            self.assertFalse(intake.needs_model(message, {"facts": {}, "messages": []}), message)

    def test_a_story_still_calls_the_model(self):
        for message in ("tui bị đau bụng từ sáng", "đau ngực khó thở có sao không", "cái chỗ đó nó kỳ lắm"):
            self.assertTrue(intake.needs_model(message, {"facts": {}, "messages": []}), message)

    def test_the_context_sends_the_persons_own_words(self):
        conv = {"facts": {}, "messages": [{"role": "user", "content": "tui đau răng"},
                                          {"role": "bot", "content": "x" * 900 + "\nCó sưng không?"},
                                          {"role": "user", "content": "có sưng"}]}
        context = intake.context_for("có sưng", conv)
        self.assertEqual(context["history"], ["tui đau răng"])
        self.assertEqual(context["last_question"], "Có sưng không?")


class AccentCollisionTests(unittest.TestCase):
    def test_having_a_sign_is_not_a_sore_neck(self):
        for message in ("tui có dấu hiệu gì lạ đâu", "bệnh này có dấu hiệu gì", "có dấu bầm ở tay"):
            self.assertNotIn("neck_pain", extract_symptoms_with_context(message)["confirmed"], message)
        for message in ("tui bị đau cổ", "cổ đau quá"):
            self.assertIn("neck_pain", extract_symptoms_with_context(message)["confirmed"], message)


class ResemblingCodeTests(unittest.TestCase):
    """A code that only resembles what was said must not be written down as that symptom."""

    def decode(self, message, code, quote):
        rows = [{"code": code, "state": "present", "who": "self", "quote": quote}]
        return intake.decode(json.dumps({"act": "answer", "findings": rows, "details": []}), message)["findings"]

    def test_trouble_opening_the_mouth_is_not_trouble_swallowing(self):
        found = self.decode("có khó há miệng và bị sưng nhẹ ở má", "difficulty_swallowing", "khó há miệng")
        self.assertEqual([row["code"] for row in found], ["other"])

    def test_a_swollen_cheek_is_not_a_swollen_gland(self):
        found = self.decode("bị sưng nhẹ ở bên má phải", "swollen_lymph", "sưng nhẹ ở bên má phải")
        self.assertEqual([row["code"] for row in found], ["other"])

    def test_the_named_symptom_keeps_its_code(self):
        for message, code in (("nuốt cơm bị vướng", "difficulty_swallowing"), ("cổ nổi hạch", "swollen_lymph")):
            self.assertEqual(self.decode(message, code, message)[0]["code"], code, message)


class ComfortWordingTests(unittest.TestCase):
    def test_comfort_does_not_explain_the_body(self):
        claim = "Mình hiểu, khó ngủ có thể làm ho nặng hơn, mình ở đây nghe bạn."
        self.assertTrue(companion._CAUSE.search(claim))
        for fine in ("Mất ngủ mà còn ho thì mệt thật, mình ở đây nghe bạn.", "Nghe bạn kể mình thấy thương quá."):
            self.assertFalse(companion._CAUSE.search(fine), fine)


class SubjectTests(unittest.TestCase):
    """Whose complaint it is, in the many ways people name someone else."""

    def facts(self, message):
        client, replies = talk([message])
        return client.get("/api/case").get_json()["facts"], replies[0]

    def test_someone_else_is_not_recorded_as_the_writer(self):
        for who in ("con trai em", "con gái chị", "em trai tôi", "chị gái tui", "bạn trai em", "sếp em", "cu Bi nhà em",
                    "thằng nhỏ 5 tuổi"):
            facts, _ = self.facts(f"{who} bị sốt từ tối qua")
            self.assertEqual(facts, {}, who)

    def test_someone_named_as_the_cause_leaves_the_story_with_the_writer(self):
        for message, code in (("bị sếp em la nên em đau đầu", "headache"), ("em đau đầu vì đồng nghiệp em ồn quá", "headache"),
                              ("chia tay bạn trai nên em mất ngủ", "restlessness")):
            facts, _ = self.facts(message)
            self.assertIn(code, facts, message)

    def test_evening_and_darkness_are_not_a_younger_sibling(self):
        for message in ("em tối qua bị sốt", "tự nhiên một bên mắt em tối sầm không thấy gì", "em tới giờ vẫn đau đầu",
                        "con toi qua ho"):
            self.assertIsNone(OTHER_PERSON.search(subject_text(message)), message)
        for message in ("em tôi bị sốt", "con toi bi sot"):
            self.assertIsNotNone(OTHER_PERSON.search(subject_text(message)), message)

    def test_asking_the_app_is_not_asking_about_a_friend(self):
        client, replies = talk(["em bị nghẹt mũi", "theo bạn em bị gì"])
        self.assertNotIn("người khác", replies[1])


class ChildDangerTests(unittest.TestCase):
    def test_general_danger_signs_need_no_fever(self):
        for message in ("bé giờ li bì khó đánh thức", "bé bỏ bú từ sáng tới giờ", "bé tím tái rồi", "em bé thở rút lõm ngực"):
            flags = assess_safety(message, new_conversation())
            self.assertTrue(flags, message)

    def test_near_misses_stay_quiet(self):
        for message in ("bé nhà em không li bì, vẫn chơi bình thường", "con em bỏ bú bình, giờ bú mẹ lại bình thường"):
            _, replies = talk([message])
            self.assertNotIn("Gọi 115 hoặc đến cấp cứu ngay.**", replies[0], message)


class OnsetTests(unittest.TestCase):
    def test_a_time_that_dates_the_start_is_still_current(self):
        for message, code in (("tối qua thì bắt đầu sốt", "fever"), ("hôm qua giờ tui đau bụng", "abdominal_pain")):
            self.assertIn(code, extract_symptoms_with_context(message)["confirmed"], message)


class EverydaySignTests(unittest.TestCase):
    """Signs the assessment rules depend on, in the ways people type them."""

    def test_new_wordings_are_read(self):
        for message, code in (("đau một bên hông lưng dữ lắm", "flank_pain"), ("tui bị mất mùi mấy hôm nay", "loss_of_smell"),
                              ("an gi cung khong thay vi, co sot", "loss_of_taste"), ("chóng mặt, quay cuồng", "spinning_movements"),
                              ("nhà cửa cứ xoay mòng mòng", "spinning_movements"), ("sot, dau nhuc co tu hom qua", "muscle_pain")):
            self.assertIn(code, extract_symptoms_with_context(message)["confirmed"], message)

    def test_look_alikes_are_not(self):
        for message, code in (("dạo này bận quay cuồng", "spinning_movements"), ("dau nhuc co sot", "muscle_pain"),
                              ("đau hông", "flank_pain")):
            self.assertNotIn(code, extract_symptoms_with_context(message)["confirmed"], message)


class AssessmentRuleTests(unittest.TestCase):
    def answer(self, message):
        return talk([message, "vậy tui bị gì"])[1][-1].casefold()

    def test_a_direction_is_offered_and_never_a_certainty(self):
        for message, group in (("em 25 tuổi bị sốt, đau đầu, đau nhức cơ", "sốt xuất huyết"),
                               ("tui 52 tuổi đi tiểu hoài, sụt cân, người mệt", "đường huyết"),
                               ("em 33 tuổi bị táo bón cả tuần", "táo bón")):
            reply = self.answer(message)
            self.assertIn(group, reply, message)
            self.assertNotIn("chắc chắn bạn bị", reply)

    def test_one_common_sign_is_not_enough(self):
        for message, group in (("em 25 tuổi bị sốt", "sốt xuất huyết"), ("tui 50 tuổi đi tiểu nhiều", "đường huyết"),
                               ("em 25 tuổi sốt, đau đầu, ho", "sốt xuất huyết")):
            self.assertNotIn(group, self.answer(message), message)

    def test_every_rule_has_a_published_source_and_no_dose(self):
        for rule in guidance_data()["assessment_rules"]:
            urls = rule.get("sources") or []
            text = " ".join(str(rule.get(key, "")) for key in ("assessment", "next_step"))
            self.assertTrue(not urls or all(u.startswith(("https://www.nhs.uk/", "https://www.cdc.gov/")) for u in urls), rule["id"])
            self.assertNotRegex(text, r"\d\s?(?:mg|ml|viên)\b", rule["id"])


class LiveFindingTests(unittest.TestCase):
    """Defects seen only when real conversations were run."""

    def test_southern_words_for_fever_and_aches(self):
        for message in ("tui bị nóng lạnh từ hôm qua", "nóng lạnh nhức đầu quá"):
            self.assertIn("fever", extract_symptoms_with_context(message)["confirmed"], message)
        self.assertIn("muscle_pain", extract_symptoms_with_context("mình mẩy đau rần")["confirmed"])
        self.assertIn("weight_loss", extract_symptoms_with_context("tui ốm đi mấy ký")["confirmed"])
        for message in ("ăn đồ nóng lạnh là ê răng", "trời nóng lạnh thất thường", "chườm nóng lạnh được không"):
            self.assertNotIn("fever", extract_symptoms_with_context(message)["confirmed"], message)

    def test_a_model_cannot_name_a_body_part_nobody_said(self):
        said = "mình mẩy đau rần từ hôm qua"
        found = intake.decode(json.dumps({"findings": [{"code": "neck_pain", "quote": "đau rần", "state": "present",
                                                        "who": "self"}]}), said)["findings"]
        self.assertEqual(found[0]["code"], "other")

    def test_asking_before_taking_is_not_a_medicine_taken(self):
        _, replies = talk(["tui bị sốt từ hôm qua", "bán cho tui thuốc giảm đau được không", "uống ibuprofen được không"])
        self.assertIn("sốt xuất huyết", replies[1])
        self.assertIn("đừng tự uống ibuprofen", replies[2])
        self.assertNotIn("đã uống: uống ibuprofen", replies[2])
        _, replies = talk(["tui đau đầu", "cho tui mua thuốc", "tui uống paracetamol hồi sáng rồi"])
        self.assertIn("paracetamol hồi sáng", replies[2])


class ModelWarningTests(unittest.TestCase):
    """What the model may add, the app must not lose."""

    def test_a_model_warning_survives_the_facts_it_also_found(self):
        def understand(message, conv, deadline=None):
            data = {"act": "health_report", "details": [], "risk": "none",
                    "findings": [{"code": "shortness_of_breath", "state": "present", "who": "self", "quote": "thở hư hư", "of": -1}],
                    "danger": [{"kind": "breathing", "who": "self", "quote": "thở hư hư, xịt thuốc cũng không hoặc"}]}
            return intake.decode(json.dumps(data), message), {"status": "ok", "provider": "test"}

        with patch("intake.active", return_value=True), patch("intake.understand", understand), \
                patch("providers.chat_configuration", return_value={
                    "provider": "semantic", "cloud_chat": True, "semantic_enabled": True, "semantic_automatic": True,
                    "groq_ready": True, "model": "test", "mode": "semantic"}), \
                patch("companion.active", return_value=False), patch("app.claim_cloud_attempt", return_value=True):
            client, _ = talk(["Em bị hen, thở hư hư, xịt thuốc cũng không hoặc"])
        case = client.get("/api/case").get_json()
        self.assertIn("shortness_of_breath", case["facts"])
        self.assertTrue(case["safety"]["urgent"], case["safety"])
        self.assertIn("severe_breathing_difficulty", case["safety"]["flags"])


class UnseenWordingTests(unittest.TestCase):
    """Gaps found in the fourth batch of generated sentences (L-298..L-300)."""

    def flags(self, text):
        return assess_safety(text, new_conversation())["flags"]

    def test_new_everyday_wording(self):
        for text, flag in (("đau ngực dữ dội", "chest_pain_high_risk"), ("Ngực ông đau lan sang vai, cổ", "chest_pain_high_risk"),
                           ("Bố bị dao cắt đứt cả ngón tay ở nhà", "severed_or_stabbed"),
                           ("trễ kinh 3 tuần, bụng dưới đau quặn, choáng", "pregnancy_emergency"),
                           ("bé hóc thức ăn khó thở", "choking_or_airway_obstruction"),
                           ("bố nói muốn làm hại bản thân", "self_harm_risk")):
            self.assertIn(flag, self.flags(text), text)

    def test_near_misses_stay_quiet(self):
        for text in ("đau ngực nhẹ", "đau ngực, còn đầu thì nhức dữ dội", "trễ kinh mấy ngày, không đau gì",
                     "tui không muốn làm hại bản thân", "đứt tay chút xíu khi gọt trái cây"):
            self.assertEqual(self.flags(text), [], text)

    def test_wanting_to_ask_does_not_hide_what_was_told(self):
        for text in ("tự nhiên nói khó, tui muốn hỏi", "đau ngực dữ dội, tui muốn hỏi", "tui muốn hỏi, đau ngực dữ dội quá"):
            self.assertTrue(self.flags(text), text)
        for text in ("tui muốn hỏi đau ngực có nguy hiểm không", "tôi muốn hỏi về triệu chứng đột quỵ"):
            self.assertEqual(self.flags(text), [], text)


class DangerQuestionTests(unittest.TestCase):
    """The local classifier asks; it never declares."""

    def test_it_asks_once_and_acts_on_a_yes(self):
        conv = {"turn_count": 1}
        found = {"id": "S01", "muc": "115", "tinh_huong": "méo miệng", "nguon": "https://www.nhs.uk/", "score": 0.9}
        with patch.object(danger_model, "suspect", return_value=found):
            reply, info = danger_model.note(conv, "miệng nó sao sao á", "ghi nhận", silent=True)
            self.assertIn("Mình hỏi để chắc", reply)
            conv["turn_count"] = 2
            self.assertIn("Gọi 115", danger_model.note(conv, "đúng rồi", "ok", silent=True)[0])
            conv["turn_count"] = 5
            self.assertEqual(danger_model.note(conv, "miệng nó sao sao á", "x", silent=True), ("x", None))

    def test_it_stays_quiet_when_a_rule_has_spoken_or_the_case_is_supposed(self):
        with patch.object(danger_model, "suspect", side_effect=AssertionError("không được gọi")):
            self.assertEqual(danger_model.note({"turn_count": 1}, "đau ngực quá", "x", silent=False), ("x", None))
            self.assertEqual(danger_model.note({"turn_count": 1}, "giả sử bị đau ngực thì sao", "x", silent=True), ("x", None))

    def test_the_classifier_notices_new_wording(self):
        self.assertIsNotNone(danger_model.suspect("tự nhiên một bên mặt của má tui nó xệ xuống hết trơn"))
        self.assertIsNone(danger_model.suspect("tui bị đau đầu nhẹ từ sáng"))


if __name__ == "__main__":
    unittest.main()
