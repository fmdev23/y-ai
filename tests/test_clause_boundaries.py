"""Phase 6.4. Chấm các mệnh đề theo cùng hợp đồng API và Chrome của 6.2–6.3."""
import argparse
import hashlib
import json
from pathlib import Path
import unittest

from tests.evaluate_continuity import evaluate
from tests.test_causal_scope import chrome, score as scope_score


def cases():
    root = Path(__file__).parent / "fixtures" / "phase_6_4"
    lock = json.loads((root / "manifest.json").read_text("utf8"))
    data = (root / "scope.jsonl").read_text("utf8")
    rows = [json.loads(line) for line in data.splitlines()]
    ids = [f"{prefix}{i:02}" for prefix, n in (("A", 32), ("B", 18)) for i in range(1, n + 1)]
    if (hashlib.sha256(data.encode()).hexdigest() != lock["sha256"]
            or [r["id"] for r in rows] != ids or lock["sessions"] != len(ids)
            or sum(len(r["turns"]) for r in rows[:32]) != 53
            or sum(len(r["turns"]) for r in rows) != lock["turns"]):
        raise ValueError("Fixture 6.4 không khớp bản khóa")
    return rows


def score(turn, row):
    flags = set(turn["checks"])
    own = {"rejected", "pastRisk", "suspected", "targeted"}
    target = dict(turn, checks=sorted(flags - own))
    if "suspected" in flags:
        if [(c["id"], c["state"]) for c in row["reported"]] != [("common_cold", "suspected")]:
            return ["suspected"] + scope_score(target, row)
        # Đã chấm toàn bộ khai báo của lượt này theo nhãn nghi ngờ.
        row = dict(row, reported=[])
    errors = scope_score(target, row)
    if "rejected" in flags and "?" not in row["reply"]:
        errors.append("clarify_cause")
    if "pastRisk" in flags and not any(w in row["reply"].lower() for w in ("khám", "cấp cứu", "y tế")):
        errors.append("past_risk")
    return errors


def run(suite, timeout=False):
    previous = {}

    def check(turn, row):
        # Phủ định ngắn chỉ được áp dụng cho đích câu hỏi còn hiệu lực.
        prior = previous.get(row["scenario"])
        previous[row["scenario"]] = row
        if prior and "targeted" in turn["checks"]:
            question = prior["question"] or {}
            target = question.get("target")
            if (question.get("status") == "active" and turn["facts"].get(target) == "unknown"
                    and row["facts"].get(target, {}).get("state") == "absent"):
                turn = dict(turn, facts={**turn["facts"], target: "absent"})
        errors = score(turn, row)
        if (prior and row["dialogue"]["action"] == "assessment_certainty"
                and prior["pending"] != row["pending"]):
            errors.append("lost_pending")
        return errors

    return evaluate("all", timeout, suite=suite, scorer=check)


class ClauseBoundaryTests(unittest.TestCase):
    def test_connector_spans(self):
        from nlp import extract_symptoms_with_context

        for text, expected in [
            ("Tui không bị đau tai trái.", {"ear_pain": "absent"}),
            ("toi khong bi mat vi giac.", {"loss_of_taste": "absent"}),
            ("tui khong bi dau thuong vi va ho.", {"abdominal_pain": "absent", "cough": "absent"}),
            ("Tui không bị đỏ mắt.", {"eye_redness": "absent"}),
            ("Tui không đau tai và ho.", {"ear_pain": "absent", "cough": "absent"}),
            ("Tui không đo được nhiệt độ vì đau đầu.", {"headache": "present"}),
            ("Nếu em không dám chạy vì khó thở dữ dội thì sao?", {}),
        ]:
            with self.subTest(text=text):
                mentions = extract_symptoms_with_context(text)["mentions"]
                self.assertEqual({m["code"]: m["state"] for m in mentions}, expected)
                for m in mentions:
                    self.assertEqual(text[slice(*m["span"])], m["evidence"])

    def test_scopes(self):
        for row in run(cases()):
            with self.subTest(session=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--chrome", action="store_true")
    parser.add_argument("--timeout", action="store_true")
    args = parser.parse_args()
    if args.chrome and args.timeout:
        parser.error("Timeout phải được tiêm ở tiến trình Flask riêng.")
    args.output.mkdir(parents=True, exist_ok=False)
    suite = cases()
    result = run(suite, args.timeout)
    (args.output / "api.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf8")
    if args.chrome:
        chrome(args.output, suite, result)
    if not result or any(row["errors"] for row in result) or (args.timeout and not any(r["calls"] for r in result)):
        raise SystemExit(1)

