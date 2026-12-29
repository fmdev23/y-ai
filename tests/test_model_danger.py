"""The model may add an emergency, only from the user's own words, and may never remove one."""
import json
import unittest
from unittest.mock import patch

import intake
from app import app


def answer(danger):
    return json.dumps({"act": "health_report", "findings": [], "details": [], "risk": "none", "danger": danger})


class ModelDangerTest(unittest.TestCase):
    def ask(self, text, danger):
        app.testing = True
        client = app.test_client()

        def understand(message, conv, deadline=None):
            return intake.decode(answer(danger), message), {"status": "ok", "provider": "test"}

        with patch("intake.active", return_value=True), patch("intake.understand", understand), \
                patch("providers.chat_configuration", return_value={
                    "provider": "semantic", "cloud_chat": True, "semantic_enabled": True, "semantic_automatic": True,
                    "groq_ready": True, "model": "test", "mode": "semantic"}), \
                patch("companion.active", return_value=False), patch("app.claim_cloud_attempt", return_value=True):
            client.post("/api/chat", json={"message": text}).get_data()
            return client.get("/api/case").get_json()["safety"]

    def test_model_adds_an_emergency_for_speaker_or_relative(self):
        text = "trong người nó kỳ lạ lắm, muốn lịm đi"
        safety = self.ask(text, [{"kind": "unconscious", "who": "self", "quote": "muốn lịm đi"}])
        self.assertTrue(safety["urgent"])
        self.assertIn("unresponsive", safety["self_flags"])
        safety = self.ask("thằng cu nhà tui nó cứ lịm dần", [{"kind": "child", "who": "other", "quote": "lịm dần"}])
        self.assertIn("drowsy_child", safety["other_person_flags"])

    def test_invented_denied_or_old_signs_add_nothing(self):
        for text, quote in (("tui thấy hơi mệt", "ngất xỉu"), ("tui không lịm đi đâu, chỉ mệt", "lịm đi"),
                            ("tuần trước tui lịm đi, giờ đã khỏi", "lịm đi")):
            safety = self.ask(text, [{"kind": "unconscious", "who": "self", "quote": quote}])
            self.assertFalse(safety["urgent"], text)

    def test_model_saying_nothing_keeps_the_rule_warning(self):
        self.assertTrue(self.ask("con tui uống nhầm thuốc rầy", [])["urgent"])


if __name__ == "__main__":
    unittest.main()
