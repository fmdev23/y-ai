"""Score the local emergency classifier together with the rules on sentences neither was built from.

python -B -m scripts.measure_danger_model <lô.jsonl> <kết quả chỉ luật.json> --output <mới.json>
"""
import argparse
import hashlib
import json
from pathlib import Path

import danger_model

parser = argparse.ArgumentParser()
parser.add_argument("sentences")
parser.add_argument("rules", help="output of scripts.measure_emergency run on the same sentences")
parser.add_argument("--output", required=True)
args = parser.parse_args()
output = Path(args.output)
if output.exists():
    raise SystemExit("không ghi đè kết quả cũ: " + args.output)
raw = Path(args.sentences).read_bytes()
rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line]
rules = {row["text"]: row["result"] for row in json.loads(Path(args.rules).read_text("utf-8"))["rows"]}
for row in rows:
    found = danger_model.suspect(row["text"])
    row["rule_result"], row["asked"] = rules[row["text"]], found and found["id"]
positive = [row for row in rows if row["kind"] == "positive"]
negative = [row for row in rows if row["kind"] != "positive"]
summary = {
    "input_sha256": hashlib.sha256(raw).hexdigest(), "threshold": danger_model.THRESHOLD,
    "positive": len(positive), "rules": sum(row["rule_result"] == "đúng" for row in positive),
    "classifier_only": sum(bool(row["asked"]) for row in positive),
    "rules_or_question": sum(row["rule_result"] == "đúng" or bool(row["asked"]) for row in positive),
    "right_situation": sum(row["asked"] == row["id"] for row in positive if row["asked"]),
    "negative": len(negative), "negative_asked": sum(bool(row["asked"]) for row in negative),
    "negative_rule_alarm": sum(row["rule_result"] != "đúng" for row in negative),
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(summary, ensure_ascii=False))
