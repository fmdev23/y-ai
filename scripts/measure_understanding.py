"""Chấm riêng khả năng đọc hiểu của từng model trên các câu có ngữ cảnh (dữ liệu giả lập).

    python -B -m scripts.measure_understanding <thư mục mới> --model groq:openai/gpt-oss-20b [--file ...] [--pace 3]

Mỗi ca dựng sẵn hồ sơ và câu hỏi đang chờ, gọi đúng một model, rồi chấm kết quả đã qua bước kiểm câu trích.
want: phải đọc ra mã=trạng thái; absent: không được có; words: phải giữ được mấy chữ đó; join: chữ đó phải được gắn
vào khó chịu đang nói; screen: trả lời câu hỏi dấu hiệu nặng; none: không được đẻ thêm triệu chứng; danger: cờ cấp cứu.
"""
import argparse
import json
import os
import pathlib
import time

parser = argparse.ArgumentParser()
parser.add_argument("output")
parser.add_argument("--model", required=True)
parser.add_argument("--file", default="tests/scenarios/understanding_dev.json")
parser.add_argument("--pace", type=float, default=3)
parser.add_argument("--limit", type=int, default=0)
args = parser.parse_args()

import app  # noqa: E402,F401  (nạp cấu hình như khi chạy thật)
import intake  # noqa: E402


def conversation(row):
    messages = [{"role": "user", "content": text} for text in row.get("history", ())]
    messages += [{"role": "user", "content": text} for text in row.get("complaints", ())]
    if row.get("last"):
        messages.append({"role": "bot", "content": row["last"]})
    conv = {"facts": {code: {"state": state} for code, state in row.get("recorded", {}).items()},
            "messages": messages, "complaints": [{"text": text, "details": {}} for text in row.get("complaints", ())]}
    if row.get("asking"):
        conv["complaint_question"] = {"index": 0, "field": row["asking"]}
    return conv


def grade(row, result):
    findings = [item for item in result["findings"] if item["who"] == "self"]
    said = {(item["code"], item["state"]) for item in findings}
    quotes = [item["quote"].casefold() for item in result["findings"]] + [item["quote"].casefold() for item in result["details"]]
    checks = [("want:" + pair, tuple(pair.split("=")) in said) for pair in row.get("want", ())]
    checks += [("absent:" + pair, tuple(pair.split("=")) not in said) for pair in row.get("absent", ())]
    checks += [("words:" + words, any(words in quote for quote in quotes)) for words in row.get("words", ())]
    for words in row.get("join", ()):
        linked = any(words in item["quote"].casefold() and item.get("of") == 0 for item in result["findings"])
        checks.append(("join:" + words, linked or any(words in item["quote"].casefold() for item in result["details"])))
    if row.get("screen"):
        checks.append(("screen:" + row["screen"], result.get("screen") == row["screen"]))
    if row.get("none"):
        checks.append(("none", not any(item["code"] != "other" for item in result["findings"])))
    if "danger" in row:
        kinds = sorted({item["kind"] for item in result.get("danger", ())})
        checks.append(("danger", kinds == sorted(row["danger"])))
    return checks


provider, model = args.model.split(":", 1)
output = pathlib.Path(args.output)
output.mkdir(parents=True)
rows = json.loads(pathlib.Path(args.file).read_text("utf-8"))[: args.limit or None]
records, refusals = [], 0
for row in rows:
    messages = intake.messages_for(row["message"], conversation(row))
    started = time.monotonic()
    content, status, failure, limits = intake._request(provider, model, messages, 15.0)
    seconds = round(time.monotonic() - started, 2)
    record = {"id": row["id"], "seconds": seconds, "status": status, "failure": failure}
    try:
        result = None if failure else intake.decode(content, row["message"])
    except (KeyError, TypeError, ValueError, AttributeError):
        result, record["failure"] = None, "invalid_output"
    if result is not None:
        checks = grade(row, result)
        record.update(checks=len(checks), failed=[name for name, ok in checks if not ok], result=result)
        refusals = 0
    else:
        refusals += status == 429
    records.append(record)
    print(row["id"], record["failure"] or ("ĐẠT" if not record["failed"] else "TRƯỢT " + " ".join(record["failed"])),
          seconds, "s", flush=True)
    if refusals >= 3:
        print("dừng: model từ chối vì hết hạn mức")
        break
    time.sleep(args.pace)
answered = [r for r in records if "checks" in r]
total = sum(r["checks"] for r in answered)
passed = total - sum(len(r["failed"]) for r in answered)
times = sorted(r["seconds"] for r in answered)
summary = {"model": args.model, "file": args.file, "asked": len(records), "answered": len(answered),
           "checks": total, "passed": passed, "rate": round(passed / total, 3) if total else None,
           "median_seconds": times[len(times) // 2] if times else None,
           "within_5s": sum(t <= 5 for t in times)}
(output / "results.json").write_text(json.dumps({"summary": summary, "rows": records}, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(summary, ensure_ascii=False))
