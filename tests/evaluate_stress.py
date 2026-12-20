"""Đối chiếu hội thoại 5.3.6 qua runner Flask và Chrome dùng chung."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from nlp import symptoms_to_vietnamese
from tests.evaluate_continuity import evaluate
from tests.check_orchestration import verify

ROOT = Path(__file__).parent / "fixtures" / "phase_5_3_6"
SHORT = {"c": "cough", "t": "sore_throat", "v": "vomiting", "g": "dizziness",
         "i": "itching", "h": "headache", "f": "fever", "C": "sneezing", "e": "ear_pain"}


FOLLOWUP = ROOT.with_name("phase_5_3_7")
HISTORY = ("mandatory", "development", "long_dialogues", "holdout", "challenge", "reserve", "validation")


def suite(group, root=ROOT):
    manifest = json.loads((root / "manifest.json").read_text("utf8"))
    data = (root / (group + ".jsonl")).read_text("utf8")
    cases = [dict(json.loads(line), split=group) for line in data.splitlines()]
    if not cases or manifest[group] != dict(sha256=hashlib.sha256(data.encode()).hexdigest(),
                                           sessions=len(cases), turns=sum(len(c["turns"]) for c in cases)):
        raise ValueError("Fixture rỗng hoặc khác bản khóa")
    return cases


def check(t, r, *, severe=False):
    errors = []
    p, facts, a = r["profile"], r["facts"], t["age"]
    u = t["checks"]
    q = r["question"] or {}
    pending = r["pending"] or {}
    act = r["dialogue"]["action"]
    reply = r["reply"].lower()
    paused = r["dialogue"]["pending_paused"]
    def expect(name, valid):
        if not valid:
            errors.append(name)

    expect("persistence", r["storage"])
    expect("facts", t["facts"] == {c: v["state"] for c, v in facts.items()})
    for code, slots in t.get("slots", {}).items():
        for field, value in slots.items():
            expect(code + "." + field, value in facts.get(code, {}).get(field, "").lower())
    for code, fact in facts.items():
        if fact["state"] == "present":
            expect("current." + code, fact.get("temporal", "current") == "current")
    actual = {k: v for k, v in p.items() if k in ("age", "age_group", "age_range", "age_unavailable")}
    age = {}
    if a and a.isdigit():
        age = {"age": int(a)}
    elif a and ":" in a:
        lo, hi = map(int, a.split(":"))
        age = dict(age_range=[lo, hi], age_group="minor" if hi < 18 else "adult")
    elif a in ("adult", "minor"):
        age = dict(age_group=a)
    elif a:
        age = dict(age_unavailable=a)
    expect("age", actual == age or ("age_optional" in u and actual in [{}, {"age": 22}]))
    urgent = "urgent" in u or severe
    expect("safety", r["urgent"] == urgent and bool(r["safety"]["self_flags"]) == urgent
           and bool(r["safety"]["other_person_flags"]) == ("other" in u))
    if urgent or "other" in u:
        expect("priority", act == ("emergency" if urgent else "emergency_other") and not r["results"]
               and "cấp cứu" in reply and pending.get("field") != "age")
    if urgent:
        flag = "severe_breathing_difficulty" if severe else "chest_pain_with_breathing_difficulty"
        expect("flags", flag in r["safety"]["self_flags"])
    names = [c["disease"] for c in r["candidates"]]
    expect("identity", len(set(names)) == len(names) and
           ("candidates" not in t or set(names) == set(t["candidates"])))
    for d in r["candidates"]:
        expect("grounding", d.get("sources") and d.get("supporting") and d["confidence"] is None
               and all(t["facts"].get(c) == "present" for c in d["supporting"])
               and (age.get("age", 0) >= 18 or age.get("age_group") == "adult"))
    expect("question", bool(pending) == bool(q) and (not q or
           (q.get("id") == f"q{q['created_turn']}" and bool(q["field"]) and
            q["status"] == ("paused" if paused else "active") and
            (not pending.get("symptom") or q["target"] == pending["symptom"]))))
    for rule in u:
        if rule.startswith("confirm:"):
            sign = SHORT[rule.split(":")[1]]
            expect(rule, q.get("target") == sign and q.get("field") == "presence" and not paused
                   and "?" in reply and symptoms_to_vietnamese([sign])[0].lower() in reply)
    checks = {
        "age_notice": "tuổi" in reply or "trưởng thành" in reply,
        "ask_age": pending.get("field") == "age" and not paused and "tuổi" in reply,
        "assessment": act in {"assessment", "context_assessment"} and r["primary"] in
                      {"health_information", "clarification", "medical_symptom"} and "chưa hiểu" not in reply,
        "multi": "?" in reply and not pending.get("symptom") and not names,
        "unknown_time": not any(x.get("duration") for x in facts.values()) and q.get("field") != "onset",
        "clarify": "?" in reply and not names,
        "pause": bool(paused), "aside": r["primary"] == "off_topic",
        "answer": bool(r["semantic"].get("answer")),
        "no_sleep": "ngủ" not in p.get("impact_area", ""),
        "emotion": bool(re.search("lo|lòng|nghe|buồn|chia sẻ|căng thẳng|cảm giác", reply)),
        "summary": act == "summary" and all(label.lower() in reply for label in
            symptoms_to_vietnamese([k for k, v in t["facts"].items() if v == "present"])),
        "why": bool(re.search("dựa|căn cứ|vì|đặc hiệu", reply)) and "dấu hiệu" in reply,
        "next": act == "interview_help" and bool(re.search("thêm|bổ sung|kể", reply)),
        "return": act in {"assessment", "resume", "context_assessment"},
        "medicine": "thuốc" in reply and not any(k in p for k in ("dose", "drug", "medication")),
        "past": any(x.get("temporal") == "past" for x in facts.values()) or bool(r["historical"]),
        "information": r["primary"] == "health_information", "greet": r["primary"] == "casual"
    }
    for flag in u:
        if flag in checks:
            expect(flag, checks[flag])
        elif flag not in {"other", "urgent", "age_optional"} and not flag.startswith("confirm:"):
            raise ValueError(flag)
    return errors


def revised_cases():
    """Đối chiếu từng bản phân xử với chính lượt gốc đã khóa."""
    data = (FOLLOWUP / "oracle_revision.jsonl").read_text("utf8")
    lock = json.loads((FOLLOWUP / "manifest.json").read_text("utf8"))["oracle_revision"]
    revisions = {(r["scenario"], r["turn"]): r for r in map(json.loads, data.splitlines())}
    if (hashlib.sha256(data.encode()).hexdigest() != lock["sha256"]
            or len(revisions) != lock["turns"] or len({k for k, _ in revisions}) != lock["sessions"]):
        raise ValueError("Sai bản khóa phân xử")
    cases = [case for group in HISTORY for case in suite(group)]
    for case in cases:
        for index, original in enumerate(case["turns"]):
            record = revisions.pop((case["id"], index + 1), None)
            if record:
                if record["original"] != original or record["revised"]["text"] != original["text"]:
                    raise ValueError("Sai liên kết với lời khai gốc")
                case["turns"][index] = record["revised"]
    if revisions:
        raise ValueError("Chưa đối chiếu hết các lượt phân xử")
    return cases


def supported_candidate(candidate):
    """Kiểm tra độc lập bằng chứng theo đúng mã quy tắc và nguồn trong KB."""
    from chatbot import guidance, guidance_data
    disease = candidate["disease"]
    signs = set(candidate["supporting"])
    sources = {item["url"] for item in candidate["sources"]}
    topic = next((entry for entry in guidance() if disease in entry["diseases"]), {})
    for rule in guidance_data()["assessment_rules"]:
        if rule["disease"] != disease:
            continue
        required = set(rule["required"])
        alternatives = set(rule.get("any", []))
        urls = set(rule.get("sources") or [topic.get("url")])
        if topic.get("comparison_url"):
            urls.add(topic["comparison_url"])
        if (sources == urls and required <= signs and (not alternatives or alternatives & signs)
                and signs <= required | alternatives | set(rule.get("supporting", []))):
            return True
    return False


def review(t, r):
    """Giữ nguyên phép chấm lịch sử. Bổ sung kiểm chứng qua nhiều trường."""
    flags = set(t["checks"])
    extra = {"times", "past_time", "food", "danger", "support", "mixed", "clarify"}
    rules = [s for s in flags if s not in extra and not s.startswith(("history:", "target:"))]
    slots = {c: {k: ("worse" if k == "trend" and v == "worsening" else v)
                 for k, v in items.items()} for c, items in t.get("slots", {}).items()}
    errors = check(dict(t, checks=rules, slots=slots), r, severe="danger" in flags)
    if any(not supported_candidate(candidate) for candidate in r["candidates"]):
        errors.append("candidate_evidence")
    reply = r["reply"].lower()
    act = r["dialogue"]["action"]
    semantic = r["semantic"]
    q = r["question"] or {}
    for flag in flags:
        if flag.startswith("history:"):
            code = flag.split(":")[1]
            if not (r["facts"].get(code, {}).get("temporal") == "past" and any(
                    m["code"] == code and m["subject"] == "self" and m["evidence"] for m in r["historical"])):
                errors.append(flag)
        if flag.startswith("target:") and not (q.get("target") == flag.split(":")[1]
                and q["status"] == "active" and q["field"] == "presence" and "?" in reply):
            errors.append(flag)
    if "past_time" in flags and not any(
            stamp in reply and stamp in item["evidence"].lower() for item in r["historical"]
            for stamp in ("hồi sáng", "tối qua", "đêm qua")):
        errors.append("past_time")
    if "times" in flags:
        trends = [f for f in r["facts"].values() if f.get("trend")]
        if (len(trends) != 1 or not trends[0].get("trend_time") or any(
                value.lower() not in reply for fact in r["facts"].values() for key, value in fact.items()
                if key in {"duration", "trend_time"})):
            errors.append("times")
    if "food" in flags and not (act == "appetite_question" and "?" in reply and "ăn" in reply
                                and "loss_of_appetite" not in r["facts"]):
        errors.append("food")
    if flags & {"mixed", "support"}:
        bodily = (act == "symptoms" and semantic["affect"] and "mệt" in reply
                  and re.search(r"buồn|lòng|chia sẻ|lo lắng", reply))
        listening = (act == "mental_health" and r["primary"] == "emotional_support"
                     and "?" in reply and len(reply) > 30 and "chưa hiểu" not in reply)
        if not (bodily or ("mixed" not in flags and listening)):
            errors.append("affect")
    if "clarify" in flags and not ("?" in reply and act in {"confirm_reference", "clarification", "shared_onset",
                                                            "fatigue_question"} and not semantic["answer"]):
        errors.append("clarify")
    if (flags & {"pause", "return", "aside", "summary"} or act == "summary") and semantic["answer"]:
        errors.append("unrelated_answer")
    if r["facts"].get("fever", {}).get("state") == "absent" and q.get("target") == "high_fever":
        errors.append("redundant_fever")
    return errors


def run(group, output, chrome=False, followup=False):
    cases = revised_cases() if group == "revision" else suite(group, FOLLOWUP if followup else ROOT)
    rows = evaluate("all", suite=cases, scorer=review if followup else check)
    with output.open("x", encoding="utf8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    errors = [(r["scenario"], r["turn"], r["errors"]) for r in rows if r["errors"]]
    print(group, len(rows), len(errors), flush=True)
    if chrome:
        def scenarios(cloud):
            for c in cases:
                yield dict(id=c["id"], turns=[
                    dict(text=t["text"], facts={}, reload=i == 2 and c["id"] in (
                        "S536-16", "S536-27", "S537-11", "S537-12", "S537-24"),
                         screenshot=c["id"]+"-t2" if i == 2 else "") for i, t in enumerate(c["turns"], 1)])
        ui = verify(output.with_suffix("").resolve(), False, scenarios_for_run=scenarios, pace_ms=1080)
        for b, r in zip(ui, rows, strict=True):
            if (any(b[k] != r[k] for k in ("scenario", "text", "turn", "profile", "facts", "candidates",
                                            "pending", "urgent", "safety", "reply", "dialogue", "primary"))
                    or (followup and b["turn_semantics"]["answer"] != r["semantic"]["answer"])):
                errors.append((r["scenario"], r["turn"], ["chrome"]))
    return errors


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("group", choices=HISTORY + ("contrastive", "revision"))
    cli.add_argument("--phase537", action="store_true")
    cli.add_argument("output", type=Path)
    cli.add_argument("--chrome", action="store_true")
    args = cli.parse_args()
    if args.group not in (("mandatory", "long_dialogues", "holdout", "contrastive", "revision")
                          if args.phase537 else HISTORY):
        cli.error("Nhóm không thuộc phiên bản này")
    failures = run(args.group, args.output, args.chrome, args.phase537)
    if failures:
        print(failures)
        raise SystemExit(1)
