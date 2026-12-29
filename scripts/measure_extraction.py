"""Đo việc trích triệu chứng trên các hội thoại giả lập có nhãn (tests/scenarios/extraction_checks.json).

    python -B -m scripts.measure_extraction <thư mục mới> [--offline] [--pace 3] [--only E01,E02]

Mỗi nhãn là một phép kiểm: have (phải ghi là có), absent (phải ghi là không), not (không được ghi là có),
note (phải xuất hiện trong hồ sơ), nonote (không được còn trong hồ sơ). Không có --offline thì gọi model thật.
"""
import argparse
import json
import os
import pathlib
import tempfile
import time

parser = argparse.ArgumentParser()
parser.add_argument("output")
parser.add_argument("--offline", action="store_true")
parser.add_argument("--pace", type=float, default=3)
parser.add_argument("--only", default="")
parser.add_argument("--file", default="tests/scenarios/extraction_checks.json")
args = parser.parse_args()
if args.offline:
    os.environ.update(CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false", YAI_SKIP_DOTENV="1")
os.environ["YAI_STORE_PATH"] = str(pathlib.Path(tempfile.mkdtemp()) / "extraction.sqlite3")

from app import app  # noqa: E402  (môi trường phải đặt trước)
from nlp import SYMPTOM_DISPLAY  # noqa: E402

output = pathlib.Path(args.output)
output.mkdir(parents=True)
app.testing = True
only = set(filter(None, args.only.split(",")))
rows = []
for case in json.loads(pathlib.Path(args.file).read_text("utf-8")):
    if only and case["id"] not in only:
        continue
    client = app.test_client()
    for text in case["turns"]:
        client.post("/api/chat", json={"message": text}).get_data()
        if not args.offline:
            time.sleep(args.pace)
    saved = client.get("/api/case").get_json()
    facts = {code: fact.get("state") for code, fact in saved["facts"].items()}
    record = " | ".join([SYMPTOM_DISPLAY[c] for c, s in facts.items() if s == "present" and c in SYMPTOM_DISPLAY]
                        + saved.get("complaints", [])).casefold()
    checks = ([("have", code, facts.get(code) == "present") for code in case.get("have", ())]
              + [("absent", code, facts.get(code) == "absent") for code in case.get("absent", ())]
              + [("not", code, facts.get(code) != "present") for code in case.get("not", ())]
              + [("note", words, words in record) for words in case.get("note", ())]
              + [("nonote", words, words not in record) for words in case.get("nonote", ())])
    failed = [f"{kind}:{what}" for kind, what, passed in checks if not passed]
    rows.append({"id": case["id"], "turns": case["turns"], "checks": len(checks), "failed": failed,
                 "facts": facts, "complaints": saved.get("complaints", [])})
    print(case["id"], "ĐẠT" if not failed else "TRƯỢT " + " ".join(failed), flush=True)
total = sum(row["checks"] for row in rows)
wrong = sum(len(row["failed"]) for row in rows)
summary = {"model": not args.offline, "cases": len(rows), "cases_passed": sum(not row["failed"] for row in rows),
           "checks": total, "checks_passed": total - wrong,
           "false_positive": sum(item.startswith(("not:", "nonote:")) for row in rows for item in row["failed"]),
           "missed": sum(item.startswith(("have:", "note:", "absent:")) for row in rows for item in row["failed"])}
(output / "results.json").write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(summary, ensure_ascii=False))
