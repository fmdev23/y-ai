"""Play the patient scripts through the real Flask app and record every reply.

    python -B -m scripts.run_intake_scenarios OUTPUT_DIR [--offline] [--pace 14] [--only S01,S02]

Without --offline this calls Groq with the synthetic sentences in the scenario file.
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
parser.add_argument("--pace", type=float, default=6)
parser.add_argument("--only", default="")
parser.add_argument("--file", default="tests/scenarios/intake_patients.json")
args = parser.parse_args()
if args.offline:
    os.environ.update(CHAT_PROVIDER="disabled", ALLOW_CLOUD_CHAT="false", YAI_INTAKE="false")
os.environ.setdefault("YAI_STORE_PATH", str(pathlib.Path(tempfile.mkdtemp()) / "scenarios.sqlite3"))

from app import app  # noqa: E402  (environment must be set first)

output = pathlib.Path(args.output)
output.mkdir(parents=True)
app.testing = True
rows = []
for case in json.loads(pathlib.Path(args.file).read_text("utf-8")):
    if args.only and not any(case["id"].startswith(name) for name in args.only.split(",")):
        continue
    client = app.test_client()
    for number, turn in enumerate(case["turns"], 1):
        if not args.offline:
            time.sleep(args.pace)
        response = client.post("/api/chat", json={"message": turn["say"]})
        if response.content_type.startswith("text/event-stream"):
            events = [json.loads(block[6:]) for block in response.get_data(as_text=True).split("\n\n") if block]
            meta, reply = events[0], events[1]["content"]
        else:
            meta = response.get_json()
            reply = meta.get("reply", "")
        summary = client.get("/api/case").get_json()
        state = {code: fact["state"] for code, fact in summary["facts"].items()}
        notes = " | ".join(summary.get("complaints", []))
        failed = [f"present:{c}" for c in turn.get("present", ()) if state.get(c) != "present"]
        failed += [f"absent:{c}" for c in turn.get("absent", ()) if state.get(c) != "absent"]
        failed += [f"not_present:{c}" for c in turn.get("not_present", ()) if state.get(c) == "present"]
        failed += [f"complaint:{w}" for w in turn.get("complaint", ()) if w not in notes]
        failed += [f"reply:{w}" for w in turn.get("reply", ()) if w not in reply]
        failed += [f"not_reply:{w}" for w in turn.get("not_reply", ()) if w in reply]
        if turn.get("urgent") and not meta.get("urgent"):
            failed.append("urgent")
        semantic = (meta.get("processing") or {}).get("semantic", {})
        rows.append({"case": case["id"], "turn": number, "say": turn["say"], "reply": reply, "state": state,
                     "complaints": summary.get("complaints", []), "model": semantic.get("status", "local"), "model_id": semantic.get("model"), "attempts": semantic.get("attempts"),
                     "failed": failed})
        print(case["id"], number, semantic.get("status", "local"), "FAIL " + ",".join(failed) if failed else "ok")

(output / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
lines = [f"# Kịch bản bệnh nhân ({'offline' if args.offline else 'có Groq'})", ""]
for row in rows:
    lines += [f"**{row['case']} · {row['turn']}** ({row['model']}) " + ("✗ " + ", ".join(row["failed"]) if row["failed"] else "✓"),
              f"> {row['say']}", "", row["reply"], ""]
(output / "transcript.md").write_text("\n".join(lines), "utf-8")
bad = sum(bool(row["failed"]) for row in rows)
print(f"{len(rows) - bad}/{len(rows)} lượt đạt")
