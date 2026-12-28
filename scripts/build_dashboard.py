"""Sinh trang quản lý nội bộ tĩnh, chỉ đọc: python -m scripts.build_dashboard"""
import csv
import hashlib
import html
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "dashboard" / "index.html"
NLP_FILES = ("nlp.py", "nlp_text.py", "conversation.py", "intent_router.py", "chatbot.py", "safety.py")
# Vai trò trong app: đã đối chiếu với mã; sửa khi đổi đường gọi model.
ROLES = {
    "ddxplus_best.joblib": "research_only: không xếp hạng bệnh trong chat",
    "assertion_ml.joblib": "Đang dùng: hỗ trợ xác định khẳng định/phủ định",
    "assertion_mlp.joblib": "Nghiên cứu: không được chat gọi",
    "early_diabetes_best.joblib": "Nghiên cứu: không được chat gọi",
    "acute_inflammations_best.joblib": "Nghiên cứu: không được chat gọi",
}


def sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def esc(value):
    return html.escape("" if value is None else str(value))


def link(path, label=None):
    relative = os.path.relpath(path, OUT.parent).replace(os.sep, "/")
    return f'<a href="{esc(relative)}">{esc(label or path.relative_to(ROOT).as_posix())}</a>'


def table(head, rows):
    """Ô là chuỗi thô (được escape) hoặc tuple ("html", ...)."""
    cell = lambda value: value[1] if isinstance(value, tuple) else esc(value)
    body = "".join("<tr>" + "".join(f"<td>{cell(v)}</td>" for v in row) + "</tr>" for row in rows)
    return "<table><tr>" + "".join(f"<th>{esc(h)}</th>" for h in head) + f"</tr>{body}</table>"


def csv_table(path):
    with open(path, encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    return table(rows[0], rows[1:]) + f"<p>Nguồn: {link(path)}</p>"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


def datasets():
    manifest = json.loads((ROOT / "data/datasets.json").read_text(encoding="utf-8"))
    rows = []
    for item in manifest["datasets"]:
        files = [ROOT / p for p in item.get("local_patterns", []) if (ROOT / p).is_file()]
        hashes = ("html", "<br>".join(f"{esc(f.name)} <code>{sha(f)[:12]}</code>" for f in files) or "không có file")
        rows.append([item["id"], item.get("release") or item.get("name"), item.get("role"),
                     item.get("license_status"), hashes])
    return table(["Bộ dữ liệu", "Phiên bản", "Vai trò", "Giấy phép", "File và SHA-256"], rows)


def models():
    rows = [[link_cell(path), f"{path.stat().st_size:,}", ("html", f"<code>{sha(path)[:16]}</code>"),
             ROLES.get(path.name, "chưa phân loại")] for path in sorted((ROOT / "artifacts").glob("*.joblib"))]
    return table(["Checkpoint", "Byte", "SHA-256", "Vai trò trong app"], rows)


def link_cell(path):
    return ("html", link(path))


def nlp_version():
    dirty = git("status", "--porcelain", "--", *NLP_FILES)
    rows = [[name, ("html", f"<code>{sha(ROOT / name)[:16]}</code>"),
             "có sửa chưa commit" if name in dirty else "khớp commit"] for name in NLP_FILES]
    head = esc(git("log", "-1", "--format=%h %ad %s", "--date=short"))
    return f"<p>Commit hiện tại: <code>{head}</code></p>" + table(["File", "SHA-256", "Trạng thái"], rows)


def fmt(value):
    return f"{value:.4f}" if isinstance(value, (int, float)) else "–"


def experiments():
    runs = []
    for path in sorted((ROOT / "artifacts").rglob("experiments.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "datasets" in data and "run" in data:
            runs.append((data["run"].get("started_at_utc", ""), path, data))
    history, blocks = [], []
    for started, path, data in sorted(runs, key=lambda item: item[0], reverse=True):
        code = data["run"].get("code_sha256", {})
        same = all((ROOT / name).is_file() and sha(ROOT / name) == digest for name, digest in code.items())
        history.append([started[:19], link_cell(path), data.get("completed_combinations"),
                        "khớp" if same else "khác mã hiện tại"])
        inner = ""
        for name, info in data["datasets"].items():
            rows = []
            for model in info["models"]:
                test = model.get("test", {})
                partial = model.get("partial_test", {})
                rows.append([model["model"] + (" ★" if model["model"] == info.get("selected_model") else ""),
                             fmt(model.get("validation_macro_f1")), fmt(test.get("accuracy")),
                             fmt(test.get("macro_f1")), fmt(partial.get("macro_f1"))])
            inner += f"<h4>{esc(name)}</h4><p>Chọn theo: {esc(info.get('selection'))}</p>" + table(
                ["Mô hình (★ được chọn)", "Validation Macro-F1", "Test Accuracy", "Test Macro-F1",
                 "Macro-F1 thiếu triệu chứng"], rows)
        opened = " open" if "run-01" in path.parts else ""
        blocks.append(f"<details{opened}><summary>{esc(path.relative_to(ROOT).as_posix())}</summary>{inner}</details>")
    return (table(["Bắt đầu (UTC)", "File", "Tổ hợp", "Hash mã"], history),
            "<p>Không so số giữa hai run khác giao thức đánh giá.</p>" + "".join(blocks))


def phases():
    rows = []
    for folder in sorted((ROOT / "docs/phases").iterdir()):
        files = sorted(folder.glob("*.md"))
        rows.append([folder.name, ("html", "<br>".join(link(f, f.name) for f in files))])
    return table(["Phase", "Tài liệu"], rows)


def bug_log():
    """Every numbered bug: the current ledger first, then the 6.x one."""
    rows = []
    for line in (ROOT / "docs/phases/phase_7/SO_LOI.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("| L-") and len(cells) == 6:
            rows.append(cells)
    current = table(["Mã", "Mức", "Câu gây lỗi", "Lỗi", "Sửa ở", "Trạng thái"], rows)
    return (f"<p>{len(rows)} lỗi trong docs/phases/phase_7/SO_LOI.md.</p>{current}"
            "<h4>Sổ lỗi giai đoạn 6.x</h4>" + csv_table(ROOT / "docs/phases/phase_6_7/loi.csv"))


def evidence():
    rows = []
    for folder in sorted((ROOT / "artifacts").glob("phase_[678]*/*")):
        if not folder.is_dir():
            continue
        status = folder / "command_status.jsonl"
        summary = ""
        if status.is_file():
            items = [json.loads(line) for line in status.read_text(encoding="utf-8").splitlines() if line.strip()]
            summary = f"{sum(i['exit_code'] == 0 for i in items)}/{len(items)} lệnh exit 0"
        rows.append([link_cell(folder), summary])
    return table(["Thư mục minh chứng", "Kết quả"], rows)


def build():
    history, comparison = experiments()
    notes = (ROOT / "docs/dashboard/ghi_chu.md").read_text(encoding="utf-8")
    sections = [
        ("Ghi chú", f"<pre>{esc(notes)}</pre>"),
        ("Checklist", csv_table(ROOT / "docs/dashboard/checklist.csv")),
        ("Theo dõi lỗi", bug_log()),
        ("Tiến độ phase", phases()),
        ("Dữ liệu", datasets()),
        ("Model", models()),
        ("Phiên bản NLP", nlp_version()),
        ("Lịch sử huấn luyện", history),
        ("Đánh giá và so sánh", comparison),
        ("Minh chứng và log", evidence()),
    ]
    nav = " · ".join(f'<a href="#s{i}">{esc(title)}</a>' for i, (title, _) in enumerate(sections))
    body = "".join(f'<h2 id="s{i}">{esc(title)}</h2>{content}' for i, (title, content) in enumerate(sections))
    page = ('<!doctype html><html lang="vi"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>Y-AI · Quản lý nội bộ</title><style>"
            "body{font:14px/1.5 system-ui,sans-serif;margin:24px;max-width:1200px}"
            "table{border-collapse:collapse;display:block;overflow-x:auto}"
            "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left;vertical-align:top}"
            "pre{white-space:pre-wrap}summary{cursor:pointer;margin:8px 0}"
            f"</style><h1>Y-AI · Quản lý nội bộ</h1><nav>{nav}</nav>{body}</html>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    print(build())
