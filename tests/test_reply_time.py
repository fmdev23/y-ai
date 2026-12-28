"""A patient never waits on a slow model: one deadline per turn, a second model, then the local answer."""
import os
import threading
import time
import unittest
from unittest.mock import patch

import intake
import providers
from cloud_api import ApiReply
from tests.test_intake import ENV, answer, chat

TWO_MODELS = {**ENV, "YAI_INTAKE_GROQ_MODELS": "openai/gpt-oss-20b,openai/gpt-oss-120b"}


class ReplyTimeTest(unittest.TestCase):
    def setUp(self):
        providers._failures.clear()
        self.release = threading.Event()
        chat("chào bạn")  # load the local models outside the measured turn

    def tearDown(self):
        self.release.set()
        time.sleep(0.2)
        providers._failures.clear()
        intake._slow.clear()

    def hang(self, *args, **kwargs):
        self.release.wait(15)
        return ApiReply(None, 15000, failure="timeout")

    def timed(self, text, env, fake, **patches):
        with patch.dict(os.environ, env), patch.object(intake, "api_request", side_effect=fake), \
                patch.multiple(intake, **(patches or {"HEDGE_SECONDS": intake.HEDGE_SECONDS})):
            started = time.monotonic()
            rows = chat(text)
            return time.monotonic() - started, rows[0]

    def test_hung_models_give_a_local_answer_within_the_budget(self):
        seconds, row = self.timed("tui bị ho từ sáng", {**TWO_MODELS, "YAI_REPLY_SECONDS": "2"}, self.hang,
                                  HEDGE_SECONDS=0.3)
        self.assertLess(seconds, 3.5)
        self.assertEqual(row["facts"]["cough"]["state"], "present")

    def test_one_turn_does_not_add_a_second_wait_for_the_conversation_words(self):
        seconds, row = self.timed("mẹ tui mới mất tuần trước", {**ENV, "YAI_REPLY_SECONDS": "2"}, self.hang)
        self.assertLess(seconds, 3.5)
        self.assertIn("chia buồn", row["reply"])

    def test_a_silent_first_model_is_joined_by_the_next(self):
        def fake(provider, path, token, *, body, timeout):
            if body["model"] == "openai/gpt-oss-20b":
                return self.hang()
            return answer("health_report", [("cough", "present", "self", "khụ khụ suốt")])

        seconds, row = self.timed("cả đêm khụ khụ suốt", TWO_MODELS, fake, HEDGE_SECONDS=0.3)
        self.assertLess(seconds, 2.5)
        self.assertEqual(row["facts"]["cough"]["state"], "present")

    def test_a_model_that_ran_out_of_time_sits_out_the_next_turn(self):
        env = {**ENV, "YAI_REPLY_SECONDS": "2"}
        self.timed("tui bị ho", env, self.hang)
        seconds, _ = self.timed("tui bị sổ mũi nữa", env, self.hang)
        self.assertLess(seconds, 1.0)

    def test_a_slow_answer_does_not_silence_the_only_model(self):
        def fake(*args, **kwargs):
            time.sleep(0.4)
            return answer("health_report", [("cough", "present", "self", "khụ khụ")])

        for text in ("cả đêm khụ khụ", "sáng ra vẫn khụ khụ"):
            _, row = self.timed(text, ENV, fake, SLOW_SECONDS=0.1)
            self.assertEqual(row["facts"]["cough"]["state"], "present")

    def test_budget_grows_for_a_long_account_but_never_past_the_ceiling(self):
        with patch.dict(os.environ, {"YAI_REPLY_SECONDS": "5"}):
            self.assertEqual(intake.reply_budget("tui bị ho"), 5.0)
            self.assertEqual(intake.reply_budget("tui kể " * 60), 7.0)
        with patch.dict(os.environ, {"YAI_REPLY_SECONDS": "30"}):
            self.assertEqual(intake.reply_budget("tui kể " * 60), intake.MAX_TURN_SECONDS)


if __name__ == "__main__":
    unittest.main()
