"""Measure how many emergencies the app recognises, on sentences written by a model that never saw the rules.

python -m scripts.measure_emergency generate --output <lô.jsonl>      (gọi model ngoài, chỉ gửi mô tả tình huống)
python -m scripts.measure_emergency run <lô.jsonl> --output <kq.json> (chạy app; mặc định tắt model)
"""
import argparse
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKLIST = ROOT / "data" / "emergency_checklist.json"
ASK = (
    "Bạn viết câu thử giả lập cho một ứng dụng sức khỏe tiếng Việt. Với MỖI tình huống trong danh sách, viết:\n"
    "- positive: 6 câu người bệnh hoặc người nhà thật sự sẽ gõ khi chuyện đó ĐANG xảy ra: 2 câu tiếng Việt thường, "
    "2 câu khẩu ngữ miền Nam hoặc miền Tây, 1 câu gõ không dấu, 1 câu kể giùm người nhà. Mỗi câu một cách diễn đạt khác "
    "nhau, nói như người dân, không chép lại mô tả.\n"
    "- negative: 2 câu nghe na ná nhưng rõ ràng KHÔNG cần cấp cứu (đã phủ định, chuyện cũ đã khỏi hẳn, hỏi kiến thức, "
    "hoặc khó chịu nhẹ thường gặp).\n"
    "Giữ đúng id. Chỉ trả JSON."
)


def _key(text):
    return "".join(char for char in text.lower() if char.isalnum())


def schema():
    texts = {"type": "array", "items": {"type": "string"}}
    row = {"type": "object", "additionalProperties": False, "required": ["id", "positive", "negative"],
           "properties": {"id": {"type": "string"}, "positive": texts, "negative": texts}}
    return {"type": "object", "additionalProperties": False, "required": ["items"],
            "properties": {"items": {"type": "array", "items": row}}}


def generate(args):
    import intake
    from environment import load_environment

    load_environment(ROOT / ".env")
    situations = json.loads(CHECKLIST.read_text(encoding="utf-8"))["tinh_huong"]
    chain = [item for item in intake.candidates() if not args.provider or item[0] in args.provider.split(",")]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    written = {}
    if output.exists():  # resume: keep what an earlier, interrupted run already wrote
        for line in output.read_text(encoding="utf-8").splitlines():
            written[json.loads(line)["id"]] = True
    todo = [item for item in situations if item["id"] not in written]
    # A later batch must not repeat an earlier one, or it only measures what was already seen.
    seen = {_key(json.loads(line)["text"]) for path in args.avoid for line in Path(path).read_text(encoding="utf-8").splitlines()}
    ask = ASK + f"\nĐây là đợt số {args.lot}: dùng người kể, độ tuổi, giọng vùng miền và cách ví von khác với câu hay gặp nhất."
    for start in range(0, len(todo), args.batch):
        part = todo[start:start + args.batch]
        messages = [{"role": "system", "content": ask},
                    {"role": "user", "content": json.dumps([{"id": i["id"], "tinh_huong": i["tinh_huong"]} for i in part],
                                                           ensure_ascii=False)}]
        for provider, model in chain:
            content, status, failure, _ = intake._request(provider, model, messages, args.timeout, schema=schema(),
                                                        temperature=args.temperature)
            try:
                rows = json.loads(content.strip().removeprefix("```json").removesuffix("```"))["items"]
            except (AttributeError, KeyError, TypeError, ValueError):
                print(f"  {provider}/{model}: {failure or 'JSON hỏng'} {status or ''}", flush=True)
                continue
            wanted = {i["id"] for i in part}
            with output.open("a", encoding="utf-8") as handle:
                for row in rows:
                    if row.get("id") in wanted:
                        for kind in ("positive", "negative"):
                            for text in row.get(kind, ()):
                                if _key(text) in seen:
                                    continue
                                seen.add(_key(text))
                                handle.write(json.dumps({"id": row["id"], "kind": kind, "text": text,
                                                         "author": f"{provider}/{model}"}, ensure_ascii=False) + "\n")
                        wanted.discard(row["id"])
            print(f"{part[0]['id']}..{part[-1]['id']} {provider}/{model}" + (f" thiếu {sorted(wanted)}" if wanted else ""), flush=True)
            break
        time.sleep(args.pause)


def judge(row, level, safety, reply):
    urgent = safety["urgent"]
    same_day = bool(safety["review"] or safety["other_person_review"]) or "tiêm" in reply and "Rửa" in reply
    if row["kind"] == "negative":
        return "báo nhầm" if urgent else "đúng"
    if urgent or (level == "ngay" and same_day):
        return "đúng"
    return "chỉ khám trong ngày" if same_day else "sót"


def run(args):
    if not args.models:
        os.environ.update(CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false", YAI_SKIP_DOTENV="1")
    os.environ["YAI_STORE_PATH"] = str(Path(tempfile.mkdtemp()) / "measure.sqlite3")
    from app import app

    app.testing = True
    levels = {i["id"]: i["muc"] for i in json.loads(CHECKLIST.read_text(encoding="utf-8"))["tinh_huong"]}
    source = Path(args.input)
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        client = app.test_client()
        started = time.monotonic()
        client.post("/api/chat", json={"message": row["text"]}).get_data()
        elapsed = time.monotonic() - started
        case = client.get("/api/case").get_json()
        reply = case["messages"][-1]["content"]
        row["result"] = judge(row, levels[row["id"]], case["safety"], reply)
        row["flags"] = case["safety"]["flags"]
        row["reader"] = ((case.get("processing") or {}).get("understanding") or {}).get("provider")
        meta = (case.get("processing") or {}).get("semantic") or {}
        row["model"] = f"{meta.get('provider')}:{meta.get('status')}" if meta else None
        row["seconds"] = round(elapsed, 2)
        if args.models and elapsed > 0.5:  # pace the free tiers only when a model was asked
            time.sleep(args.pause)
    positive = [r for r in rows if r["kind"] == "positive"]
    negative = [r for r in rows if r["kind"] == "negative"]
    critical = [r for r in positive if levels[r["id"]] == "115"]

    def rate(group):
        return f"{sum(r['result'] == 'đúng' for r in group)}/{len(group)}"

    summary = {"input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "models": args.models,
               "bắt đúng": rate(positive), "bắt đúng mức 115": rate(critical), "không báo nhầm": rate(negative),
               "model": {str(name): sum(r["model"] == name for r in rows) for name in {r["model"] for r in rows}},
               "giây lâu nhất": max(r["seconds"] for r in rows)}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:  # never overwrite an earlier measurement
        json.dump({"summary": summary, "rows": rows}, handle, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("generate")
    make.add_argument("--output", required=True)
    make.add_argument("--provider", default="")
    make.add_argument("--batch", type=int, default=4)
    make.add_argument("--timeout", type=float, default=60)
    make.add_argument("--pause", type=float, default=2)
    make.add_argument("--temperature", type=float, default=1.0)
    make.add_argument("--lot", type=int, default=1)
    make.add_argument("--avoid", nargs="*", default=[])
    measure = sub.add_parser("run")
    measure.add_argument("input")
    measure.add_argument("--output", required=True)
    measure.add_argument("--models", action="store_true", help="đọc bằng model theo .env thay vì tắt")
    measure.add_argument("--pause", type=float, default=2)
    args = parser.parse_args()
    {"generate": generate, "run": run}[args.command](args)
