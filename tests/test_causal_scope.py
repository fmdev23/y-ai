"""Hợp đồng 6.3. Dùng cùng trạng thái kỳ vọng cho API và kiểm tra chéo Chrome."""
import hashlib
import json
from pathlib import Path
import re
import unittest

from tests.test_context_scope import evaluate, score as check_scope


def cases():
    root = Path(__file__).parent / "fixtures" / "phase_6_3"
    lock = json.loads((root / "manifest.json").read_text("utf8"))
    data = (root / "scope.jsonl").read_text("utf8")
    rows = list(map(json.loads, data.splitlines()))
    counts = {prefix: (len(group), sum(len(c["turns"]) for c in group))
              for prefix in ("S63", "P63", "L63")
              for group in [[c for c in rows if c["id"].startswith(prefix)]]}
    if (hashlib.sha256(data.encode()).hexdigest() != lock["sha256"]
            or len(rows) != len({r["id"] for r in rows}) or len(rows) != lock["sessions"]
            or sum(len(c["turns"]) for c in rows) != lock["turns"]
            or counts != {"S63": (32, 61), "P63": (16, 23), "L63": (2, 24)}):
        raise ValueError("Fixture 6.3 khác bản đã khóa")
    return rows


def score(t, r):
    reply = r["reply"].lower()
    q = r["question"] or {}
    profile = r["profile"]
    throat = profile.get("throat_itch")
    flags = t["checks"]
    facts = r["facts"]
    duration = str(facts.get("cough", {}).get("duration", "")).lower()
    checks = {
        "inside": bool(throat and throat.get("turn") and throat.get("evidence"))
                  and "họng" in reply and "ngứa" in reply,
        "kept": bool(throat),
        "skin": "da" in reply and "ngứa" in reply,
        "clear": not throat and ("ngứa" not in reply or bool(re.search("hết|không còn", reply))),
        "plusCough": bool(re.search(r"\bho\b", reply)),
        "checkSide": not throat and "?" in reply and "họng" in reply,
        "relative": not throat and not r["urgent"],
        "askBreath": "khó thở" in reply and "?" in reply and q.get("target") == "shortness_of_breath",
        "askFear": "?" in reply and q.get("target") in t["facts"],
        "noCause": facts.get("cough", {}).get("state") != "present",
        "reported": any(c["id"] == "common_cold" and c["state"] == "clinician_reported"
                        for c in r["reported"]),
        "morning": "sáng" in duration,
        "evening": "tối qua" in duration and ("summary" not in flags or "tối qua" in reply),
    }
    for key, topic in (("cold", "cảm lạnh"), ("pneumonia", "viêm phổi")):
        checks[key] = (topic in reply and r["dialogue"]["action"] == "assessment_certainty"
                       and bool(re.search("không thể|chưa thể|chưa đủ", reply))
                       and bool(re.search("dữ kiện|dấu hiệu|lời kể", reply)))
    errors = check_scope(dict(t, checks=[k for k in flags if k not in checks]), r)
    errors.extend(k for k in flags if k in checks and not checks[k])
    if r["reported"] and "reported" not in flags:
        errors.append("invented_condition")
    if throat and not {"inside", "kept"}.intersection(flags):
        errors.append("stale_throat")
    if {"inside", "skin", "clear"}.intersection(flags) and q.get("field") == "itch_location":
        errors.append("stale_question")
    if not reply or "chưa hiểu rõ ý" in reply:
        errors.append("fallback")
    return errors


def run(suite, timeout=False):
    rows = evaluate("all", timeout, suite=suite, scorer=score)
    for prev, row in zip(rows, rows[1:]):
        if row["dialogue"]["action"] == "assessment_certainty" and row["turn"] > 1:
            if prev["pending"] != row["pending"]:
                row["errors"].append("lost_pending")
    return rows


class CausalScopeTests(unittest.TestCase):
    def chat(self, *messages):
        rows = evaluate("all", suite=[dict(id="probe", split="development",
                                          turns=[dict(text=x) for x in messages])], scorer=lambda *_: [])
        self.assertTrue(all(r["storage"] for r in rows))
        return rows

    def test_current_resets_shared_past(self):
        for when in ("sáng nay", "giờ", "hiện tại", "sáng thức dậy"):
            with self.subTest(when=when):
                row, = self.chat(f"Hồi đó mình ho, sốt, {when} mình đau ngực và khó thở dữ dội.")
                for sign in ("cough", "fever"):
                    self.assertEqual(row["facts"][sign]["temporal"], "past")
                self.assertTrue(row["urgent"])
                self.assertEqual(row["facts"]["chest_pain"]["state"], "present")

    def test_runny_nose_is_not_fear(self):
        row, = self.chat("Em không nhớ có còn ho không, còn sổ mũi thì hết rồi.")
        self.assertNotIn("đang lo", row["reply"])
        self.assertEqual(row["facts"]["runny_nose"]["state"], "resolved")

    def test_fear_list_and_new_assertion(self):
        unsure, current = self.chat("Tui lo bị sốt, ho, khó thở dữ dội.", "Giờ tui khó thở dữ dội.")
        self.assertEqual({v["state"] for v in unsure["facts"].values()}, {"unknown"})
        self.assertTrue(current["urgent"])
        row, = self.chat("Tui lo lắng, đau ngực và khó thở.")
        self.assertTrue(row["urgent"])
        for text in ("Tui lo bị ho và sốt, nhưng khó thở dữ dội.",
                     "Em sợ mắc sốt và ho và giờ em khó thở dữ dội."):
            with self.subTest(text=text):
                row, = self.chat(text)
                for symptom in ("cough", "fever"):
                    self.assertEqual(row["facts"][symptom]["state"], "unknown")
                self.assertEqual(row["facts"]["shortness_of_breath"]["state"], "present")
                self.assertTrue(row["urgent"])
        row, = self.chat("Tui lo bị ho và đang sốt.")
        self.assertEqual(row["facts"]["fever"]["state"], "present")

    def test_negative_and_separate_cause(self):
        row, = self.chat("Em không ho vì bị đau đầu.")
        self.assertEqual(row["facts"]["cough"]["state"], "absent")
        self.assertEqual(row["facts"]["headache"]["state"], "present")
        row, = self.chat("Em nghỉ học không phải vì bị đau đầu.")
        self.assertFalse(row["facts"])

    def test_birthday_and_age_guards(self):
        for change in ("Mai em mới tròn 18 tuổi.", "Ngày mai là sinh nhật 18 tuổi của tui.",
                       "Bữa sau tui mới 18 tuổi."):
            with self.subTest(change=change):
                row = self.chat("Em 30 tuổi, ho với sổ mũi.", change)[-1]
                self.assertNotIn("age", row["profile"])
                self.assertEqual(row["profile"]["age_group"], "minor")
                self.assertFalse(row["results"])
        for change in ("Nếu tui mới 17 chứ không phải 30 thì sao?", "Tui uống 17 viên chứ không phải 30."):
            self.assertEqual(self.chat("Em 30 tuổi, ho với sổ mũi.", change)[-1]["profile"]["age"], 30)

    def test_correct_and_bind_location(self):
        rows = self.chat("Ngứa cổ.", "Mẹ tui ngứa cổ.", "Ngoài da cổ.", "Của tui.",
                         "Không phải ngoài da cổ, trong họng.")
        self.assertFalse(rows[2]["facts"])
        self.assertEqual(rows[3]["facts"]["itching"]["location"], "da cổ")
        self.assertEqual(rows[4]["facts"]["itching"]["state"], "absent")
        self.assertTrue(rows[4]["profile"]["throat_itch"])
        self.assertTrue(self.chat("Ngứa cổ.", "Ngoài da cổ, mà tui khó thở dữ dội.")[-1]["urgent"])

    def test_dialogues(self):
        for row in run(cases()):
            with self.subTest(session=row["scenario"], turn=row["turn"]):
                self.assertEqual(row["errors"], [])


def chrome(output, suite, rows):
    """Chạy ứng dụng thật theo lô nhỏ hơn giới hạn POST. Đối chiếu cả khi API sai."""
    from tests.check_orchestration import verify

    def export(group):
        for case in group:
            turns = [dict(text=t["text"], facts={}, reload=i == 2,
                          screenshot=f"{case['id']}-T{i:02}" if i == 2 else "")
                     for i, t in enumerate(case["turns"], 1)]
            yield dict(id=case["id"], turns=turns)

    seen = []
    batch = []
    for case in [*suite, None]:
        if batch and (case is None or sum(len(c["turns"]) for c in batch + [case]) > 36):
            folder = output / f"web{len(seen)}"
            seen.extend(verify(folder.resolve(), False, scenarios_for_run=lambda _: export(batch)))
            batch = []
        if case:
            batch.append(case)
    delta = {}
    for api, ui in zip(rows, seen, strict=True):
        diff = [k for k in ("scenario", "turn", "text", "facts", "profile", "dialogue", "reply",
                            "safety", "urgent", "candidates", "pending", "primary", "reported")
                if api[k] != ui[k]]
        if diff:
            delta[f"{api['scenario']}/T{api['turn']:02}"] = diff
    (output / "dom.json").write_text(json.dumps(dict(turns=len(seen), errors=delta)), "utf8")
    if delta:
        raise AssertionError(delta)


if __name__ == "__main__":
    import argparse
    from tests.test_context_scope import scenarios, score as judge

    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--include-62", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    suite = cases()
    rows = run(suite)
    if args.include_62:
        prior = scenarios()
        rows.extend(evaluate("all", suite=prior, scorer=judge))
        suite += prior
    (args.output / "api.json").write_text(json.dumps(rows, ensure_ascii=False), "utf8")
    chrome(args.output, suite, rows)
    if not rows or any(r["errors"] for r in rows):
        raise SystemExit(1)
