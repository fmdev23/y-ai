"""Independent contrastive cases for causal scope, time and age."""
import unittest
from tests.evaluate_continuity import evaluate


class ScopeBoundaryTests(unittest.TestCase):
    def chat(self, *texts):
        rows = evaluate("all", suite=[dict(id="scope", split="development",
                                           turns=[dict(text=t) for t in texts])], scorer=lambda *_: [])
        self.assertTrue(all(r["storage"] for r in rows))
        return rows

    def test_activity_cause_not_denied(self):
        for text, facts, urgent in (
            ("Tui ăn không được vì đau bụng.", {"abdominal_pain": "present"}, False),
            ("Tui không ăn được vì đau bụng và sốt.", {"abdominal_pain": "present", "fever": "present"}, False),
            ("Tui không đi làm được vì đau ngực và khó thở.", {"chest_pain": "present", "shortness_of_breath": "present"}, True),
            ("Tui không đi nổi vì chóng mặt.", {"dizziness": "present"}, False),
            ("Tui không nằm được vì khó thở dữ dội.", {"shortness_of_breath": "present"}, True),
            ("Tui không ngủ được do ho và khó thở dữ dội.", {"restlessness": "present", "cough": "present", "shortness_of_breath": "present"}, True),
            ("Tui hổng đi làm được vì đau ngực và khó thở.", {"chest_pain": "present", "shortness_of_breath": "present"}, True),
        ):
            with self.subTest(text=text):
                row = self.chat(text)[0]
                self.assertEqual({k: v["state"] for k,v in row["facts"].items()}, facts)
                self.assertEqual(row["urgent"], urgent)
                if urgent:
                    self.assertFalse(row["results"])

    def test_causal_contrasts(self):
        for text, expected, urgent in (
            ("Tui ngủ không được vì không ho và không khó thở.", {"cough": "absent", "shortness_of_breath": "absent"}, False),
            ("Tui không ngủ được vì sợ bị ho và khó thở dữ dội.", {"cough": "unknown", "shortness_of_breath": "unknown"}, False),
            ("Tui không ngủ được vì lo đau ngực và khó thở.", {"chest_pain": "unknown", "shortness_of_breath": "unknown"}, False),
            ("Tui không ngủ được vì sợ bị ho và giờ tui khó thở dữ dội.", {"cough": "unknown", "shortness_of_breath": "present"}, True),
            ("Tui không đi làm được không phải vì đau ngực.", {}, False),
            ("Tui không có ho, cũng không sốt, nhưng tui đau bụng.", {"cough": "absent", "fever": "absent", "abdominal_pain": "present"}, False),
        ):
            with self.subTest(text=text):
                row = self.chat(text)[0]
                for code, state in expected.items():
                    self.assertEqual(row["facts"].get(code, {}).get("state"), state)
                if not expected:
                    self.assertFalse(row["facts"])
                self.assertEqual(row["urgent"], urgent)

    def test_cause_history_scope(self):
        row = self.chat("Tui không ngủ được vì hôm qua ho và đau ngực.")[0]
        self.assertEqual(row["facts"]["restlessness"]["state"], "present")
        for code in ("cough", "chest_pain"):
            self.assertEqual(row["facts"][code]["state"], "unknown")
            self.assertEqual(row["facts"][code]["temporal"], "past")
        self.assertFalse(row["urgent"])
        for text in ("Hôm qua tui không ngủ được vì ho và khó thở dữ dội.",
                     "Tui hôm qua không ngủ được vì ho và khó thở dữ dội."):
            with self.subTest(text=text):
                row = self.chat(text)[0]
                for code in ("restlessness", "cough", "shortness_of_breath"):
                    self.assertEqual(row["facts"][code]["state"], "unknown")
                    self.assertEqual(row["facts"][code]["temporal"], "past")
                self.assertFalse(row["urgent"])
        row = self.chat("Hôm qua tui không ngủ được vì ho và giờ tui khó thở dữ dội.")[0]
        self.assertEqual(row["facts"]["cough"]["temporal"], "past")
        self.assertEqual(row["facts"]["shortness_of_breath"]["state"], "present")
        self.assertTrue(row["urgent"])

    def test_age_boundary_retraction(self):
        for update in ("Tui chưa tròn 18 tuổi.", "Tháng sau tui mới 18 tuổi.",
                       "Năm sau tui mới đủ 18 tuổi."):
            with self.subTest(update=update):
                rows = self.chat("Tui 30 tuổi, ho với sổ mũi.", update, "Tui bị gì?")
                self.assertTrue(rows[0]["results"])
                for row in rows[1:]:
                    self.assertNotIn("age", row["profile"])
                    self.assertEqual(row["profile"].get("age_group"), "minor")
                    self.assertFalse(row["results"])
        rows = self.chat("Tui 30 tuổi, ho với sổ mũi.", "Con tui chưa tròn 18 tuổi.")
        self.assertEqual(rows[-1]["profile"]["age"], 30)
