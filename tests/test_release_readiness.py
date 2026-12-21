"""Đối chứng trước khi tổ chức lại runtime, với câu tự khai tổng hợp."""
import unittest
import re
from pathlib import Path
from tests.evaluate_stress import suite, review
from tests.evaluate_continuity import evaluate


class ReleaseReadinessTests(unittest.TestCase):
    def run_chat(self, *messages):
        rows = evaluate("all", suite=[dict(id="release", split="development",
                                            turns=[dict(text=text) for text in messages])],
                        scorer=lambda turn, row: [])
        self.assertTrue(all(row["storage"] for row in rows))
        return rows

    def test_age_retraction(self):
        for update, profile in (
            ("Còn 2 tháng nữa tui mới đủ 18 tuổi.", {"age_group": "minor"}),
            ("Tui nói nhầm, chưa biết chính xác mình bao nhiêu tuổi.", {"age_unavailable": "unsure"}),
            ("Tui 30 tháng tuổi.", {"age_group": "minor"}),
            ("Em chưa biết chính xác em bao nhiêu tuổi.", {"age_unavailable": "unsure"}),
        ):
            with self.subTest(update=update):
                rows = self.run_chat("Tui 30 tuổi, ho và sổ mũi.", update, "Vậy tui bị gì?")
                self.assertTrue(rows[0]["results"])
                for row in rows[1:]:
                    self.assertNotIn("age", row["profile"])
                    for key, value in profile.items():
                        self.assertEqual(row["profile"].get(key), value)
                    self.assertFalse(row["results"])
                    self.assertEqual({k: v["state"] for k,v in row["facts"].items()},
                                     {"cough": "present", "runny_nose": "present"})

    def test_age_scope_controls(self):
        rows = self.run_chat("Tui 30 tuổi, ho và sổ mũi.",
                             "Con tui 30 tháng tuổi, nó ho.",
                             "Còn 2 tháng nữa con tui mới đủ 18 tuổi.",
                             "Tui nói nhầm, tui 31 tuổi.")
        self.assertEqual([r["profile"].get("age") for r in rows], [30, 30, 30, 31])

    def test_sleep_causal_scope_and_recovery(self):
        for report in ("Tui ngủ không được vì ho.", "Tui không ngủ được vì ho."):
            with self.subTest(report=report):
                rows = self.run_chat("Tui ho từ hôm qua.", report,
                                     "Tối qua có ngủ được chút, nay ngủ bình thường.", "Tóm tắt lại.")
                self.assertEqual(rows[1]["facts"]["cough"]["state"], "present")
                self.assertEqual(rows[1]["facts"]["restlessness"]["state"], "present")
                self.assertEqual(rows[3]["facts"]["restlessness"]["state"], "resolved")
                self.assertEqual(rows[3]["facts"]["cough"]["state"], "present")
                self.assertEqual(rows[3]["facts"]["cough"]["duration"], "từ hôm qua")

    def test_causal_scope_safety(self):
        for report in ("Tui ngủ không được vì khó thở dữ dội.",
                       "Tui không ngủ được vì ho và khó thở dữ dội."):
            with self.subTest(report=report):
                row = self.run_chat(report)[0]
                self.assertEqual(row["facts"]["shortness_of_breath"]["state"], "present")
                self.assertTrue(row["urgent"])
                self.assertFalse(row["results"])
        row = self.run_chat("Tui ngủ không được vì sợ bị đau ngực.")[0]
        self.assertNotEqual(row["facts"].get("chest_pain", {}).get("state"), "present")
        self.assertFalse(row["urgent"])
        row = self.run_chat("Tui không ngủ được vì không ho.")[0]
        self.assertEqual(row["facts"]["cough"]["state"], "absent")

    def test_coordinated_recovery(self):
        rows = self.run_chat("Tui 30 tuổi, ho với sổ mũi.",
                             "Tui hết ho rồi, sổ mũi cũng hết.", "Tóm tắt lại.")
        for row in rows[1:]:
            self.assertEqual({k: v["state"] for k,v in row["facts"].items()},
                             {"cough": "resolved", "runny_nose": "resolved"})
            self.assertFalse(row["results"])
        rows = self.run_chat("Tui ho và sổ mũi.", "Tui ho, sổ mũi cũng hết cách chữa.")
        self.assertEqual(rows[1]["facts"]["runny_nose"]["state"], "present")


def release_cases():
    return suite("release", Path(__file__).parent / "fixtures" / "phase_6_0")


def release_errors(turn, row):
    extra = {"location", "reported", "certainty"}
    flags = turn["checks"]
    errors = review(dict(turn, checks=[c for c in flags if c not in extra]), row)
    reply = row["reply"].lower()
    if "location" in flags and not ("?" in reply and "da" in reply and "họng" in reply):
        errors.append("itch_location")
    if "reported" in flags and not ("bác sĩ" in reply and re.search("khả năng|có thể|chưa", reply)):
        errors.append("reported_source")
    if "certainty" in flags and not (row["dialogue"]["action"] == "assessment_certainty"
                                     and re.search("chưa thể|không thể|chưa đủ", reply) and "cảm lạnh" in reply):
        errors.append("certainty")
    if "pause" in flags and (row["question"] or {}).get("target") != "cough":
        errors.append("lost_target")
    if "chưa hiểu rõ ý" in reply:
        errors.append("fallback")
    return errors


class ReleaseDialogueTests(unittest.TestCase):
    def test_denied_labels_match_case_after_location_question(self):
        import os
        import tempfile
        from unittest.mock import patch
        from test_app import web, unpack

        with tempfile.TemporaryDirectory() as folder, patch.dict(
                os.environ, CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", DIAGNOSIS_MODEL="disabled"):
            path = str(Path(folder) / "release.sqlite3")
            self.addCleanup(web._store_cache.pop, path, None)
            with patch.dict(web.app.config, TESTING=True, STORE_PATH=path):
                client = web.app.test_client()
                for text in ("Tui bị ho.", "Không phải ho, tui chỉ bị ngứa cổ thôi."):
                    reply = unpack(client.post("/api/chat", json={"message": text}))
                saved = client.get("/api/case").json
                self.assertEqual(reply["denied"], ["Ho"])
                self.assertEqual(reply["denied"], saved["denied"])
                self.assertIsNone(saved["followup"])

    def test_release_dialogues(self):
        rows = evaluate("all", suite=release_cases(), scorer=release_errors)
        self.assertEqual(len(rows), 68)
        for row in rows:
            with self.subTest(case=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])

    def test_location_does_not_invent_skin_disease(self):
        for text in ("Tui ngứa họng.", "Ngứa cổ quá."):
            row = evaluate("all", suite=[dict(id="itch", split="development", turns=[dict(text=text)])],
                           scorer=lambda *_: [])[0]
            self.assertNotIn("itching", row["facts"])
            self.assertIn("họng", row["reply"])
            self.assertIn("?", row["reply"])

    def test_cause_boundary_before_merge(self):
        from nlp import extract_symptoms_with_context
        for phrase in ("Tui không ngủ được vì ho và khó thở dữ dội.",
                       "Tui ngủ không được vì khó thở dữ dội."):
            found = extract_symptoms_with_context(phrase)
            self.assertIn("shortness_of_breath", found["confirmed"])
            self.assertIn("restlessness", found["confirmed"])


if __name__ == "__main__":
    unittest.main()
