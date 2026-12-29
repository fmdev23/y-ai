"""Test every configured intake model with one synthetic sentence. Keys are never printed.

    python -B -m scripts.check_providers
"""
import time

from environment import load_environment

load_environment()
import intake  # noqa: E402
from conversation import new_conversation  # noqa: E402

SENTENCE = "tối ngủ mắt cứ mở trao tráo tới sáng"
chain = intake.candidates()
if not chain:
    print("Chưa có khóa nào trong .env (GEMINI_API_KEY, GROQ_API_KEY, MISTRAL_API_KEY, NVIDIA_API_KEY hoặc OPENROUTER_API_KEY).")
for provider, model in chain:
    messages = [{"role": "system", "content": intake._PROMPT},
                {"role": "user", "content": intake.json.dumps(intake.context_for(SENTENCE, new_conversation()), ensure_ascii=False)}]
    started = time.monotonic()
    content, status, failure, limits = intake._request(provider, model, messages, 20)
    found = None
    if not failure:
        try:
            found = [(row["code"], row["state"]) for row in intake.decode(content, SENTENCE)["findings"]]
        except (KeyError, TypeError, ValueError, AttributeError):
            failure = "invalid_output"
    note = {401: "khóa sai hoặc đã bị thu hồi", 402: "tài khoản chưa chọn gói sử dụng", 403: "khóa không có quyền", 429: "hết hạn mức tạm thời"}.get(status, failure)
    print(f"{provider:11} {model:28} " + (f"LỖI: {note}" if failure else f"OK {int((time.monotonic() - started) * 1000)} ms {found}"))
