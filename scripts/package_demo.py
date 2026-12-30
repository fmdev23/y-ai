"""Đóng gói demo offline từ danh sách tường minh, không sửa cây nghiên cứu."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("dist/YAI-demo")
REFERENCES = "artifacts/extensions/medquad_references.json"
REFERENCES_SHA256 = "0bb0364a07ee1a2a9a14c07da018b411b213ad25c6a0a89fe2278c6be1182164"
MODULES = """
app assertion_model chatbot cloud_api conversation diagnosis diagnosis_data engine
environment intent_router knowledge_base medical_entities nlp nlp_text providers
response_plan rules_vie safety semantic_cloud semantic_reconciliation shadow_mode
storage symptom_ranking symptom_slots turn_semantics intake local_nlu pharmacy companion
answers danger_model dialogue followup
""".split()
FILES = [f"{name}.py" for name in MODULES] + [
    "requirements.txt", "templates/index.html", "static/app.js", "static/style.css",
    "static/yai-refresh.css", "static/img/yy.svg", "knowledge_base/patient_guidance.json",
    "knowledge_base/rule_sources.json", "knowledge_base/complaint_guide.json", "knowledge_base/self_care.json",
    # Câu giả lập mà bộ kiểm cấp cứu nhỏ học lại mỗi lần khởi động.
    "data/emergency_sentences.jsonl", "data/mood_risk_sentences.jsonl", "data/everyday_sentences.jsonl",
    "data/emergency_checklist.json",
    # Chỉ metadata công khai để xác minh hợp đồng nạp model khi chạy bộ QA.
    "data/ddxplus_model_manifest.json",
    REFERENCES,
]
LAUNCH = r"""@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH="
set "CHAT_PROVIDER=disabled"
set "ALLOW_CLOUD_CHAT=false"
set "DIAGNOSIS_MODEL=disabled"
set "HOST=127.0.0.1"
set "APP_ENV=development"
if not defined PORT set "PORT=10000"
if defined YAI_DEMO_PYTHON goto run
if not exist ".venv\Scripts\python.exe" (
  py -3.14 -m venv .venv || exit /b 1
)
set "YAI_DEMO_PYTHON=%CD%\.venv\Scripts\python.exe"
"%YAI_DEMO_PYTHON%" -c "import flask,numpy,sklearn,joblib" 2>nul
if errorlevel 1 (
  "%YAI_DEMO_PYTHON%" -m pip install -r requirements.txt || exit /b 1
)
:run
echo http://127.0.0.1:%PORT%
"%YAI_DEMO_PYTHON%" -B app.py
exit /b %errorlevel%
"""
INFO = """# Y-AI · Demo Đồ án 2

Chạy start.cmd trên Windows với Python 3.14 (đã kiểm tra 3.14.3 x64).
Lần đầu cần cài các gói trong requirements.txt. Có thể chuẩn bị .venv trước
hoặc đặt YAI_DEMO_PYTHON tới python.exe của môi trường đã cài đủ thư viện.
Mở http://127.0.0.1:10000, dừng bằng Ctrl+C. Đổi PORT nếu cổng đang bận.

Ví dụ thử lần lượt “Tui 25 tuổi, ho với sổ mũi.”, “Còn 2 tháng nữa tui mới
đủ 18 tuổi.” và “Vậy tui bị gì?”. Kết quả người lớn phải được rút lại.

Ứng dụng nghiên cứu, chưa được thẩm định lâm sàng. Chỉ dùng ca giả lập.
Demo dùng luật và tri thức cục bộ. Không kèm checkpoint, khóa, bộ dữ liệu
nghiên cứu hoặc lịch sử phiên; chỉ kèm câu giả lập cho bộ kiểm cấp cứu. SQLite mới lưu trong .runtime theo mặc định.
Không chia sẻ thư mục đã chạy. Hãy đóng gói lại từ mã nguồn sạch.
"""
GENERATED = {"start.cmd": LAUNCH.replace("\n", "\r\n").encode(), "README.md": INFO.encode()}


def safe_path(relative):
    if relative.is_absolute() or ".." in relative.parts or relative.drive:
        raise ValueError("Đường dẫn không hợp lệ")
    path = ROOT
    for part in relative.parts:
        path /= part
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Từ chối liên kết tại {relative}")
    if not path.resolve().is_relative_to(ROOT):
        raise ValueError("Đường dẫn ngoài dự án")
    return path


def package(version, *, build=False, verify=False):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9]+)?", version):
        raise ValueError("Cần số phiên bản hợp lệ")
    folder = safe_path(BASE / version)
    payload = {name: safe_path(Path(name)).read_bytes() for name in FILES}
    if REFERENCES in payload and hashlib.sha256(payload[REFERENCES]).hexdigest() != REFERENCES_SHA256:
        raise ValueError("Danh mục URL MedQuAD đã thay đổi, cần kiểm tra trước khi phát hành")
    payload.update(GENERATED)
    files = {}
    for name, data in payload.items():
        if re.search(rb"(?:gsk_|github_pat_|sk-(?:or-v1-)?|cfut_)[a-zA-Z0-9_-]{24,}|BEGIN [A-Z ]*PRIVATE KEY", data):
            raise ValueError(f"Cần kiểm tra bí mật trong {name}")
        files[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                       "source": name if name in FILES else "scripts/package_demo.py"}
    manifest = dict(version=version, python="3.14.3", offline=True, files=files)
    payload["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    if build:
        folder.mkdir(parents=True, exist_ok=False)
        for name, data in payload.items():
            target = safe_path(BASE / version / name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
    if build or verify:
        found = set()
        for path in folder.rglob("*"):
            safe_path(path.relative_to(ROOT))
            if path.is_file():
                found.add(path.relative_to(folder).as_posix())
        if found != set(payload) or any((folder / k).read_bytes() != v for k, v in payload.items()):
            raise ValueError("Gói thiếu, thừa hoặc sai nội dung so với nguồn")
    return manifest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("version")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--dry-run", action="store_true", help="Chỉ xuất manifest, mặc định")
    args = cli.parse_args()
    print(json.dumps(package(args.version, build=args.build, verify=args.verify), indent=2))
