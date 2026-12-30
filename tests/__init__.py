"""Kiểm thử tự động Y-AI."""
import os
import tempfile

# Test mặc định không đọc .env, không gọi dịch vụ ngoài và không ghi vào database thật trong .runtime.
# Test cần provider tự đặt biến giả; chạy thật dùng script riêng trong scripts/.
os.environ.update(YAI_SKIP_DOTENV="1", CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false",
                  YAI_DIALOGUE="false")  # tests/test_dialogue.py bật lại và giả lập model
os.environ.setdefault("YAI_STORE_PATH", os.path.join(tempfile.gettempdir(), f"yai-unittest-{os.getpid()}.sqlite3"))
