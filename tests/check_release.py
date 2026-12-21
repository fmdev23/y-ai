"""Đối chiếu fixture phát hành qua API, Chrome cài trên máy và SQLite riêng."""
import argparse
import json
from pathlib import Path

from tests.check_orchestration import verify
from tests.evaluate_continuity import evaluate
from tests.test_release_readiness import release_cases, release_errors


def browser_cases(cases):
    for case in cases:
        turns = []
        for number, turn in enumerate(case["turns"], 1):
            age = turn["age"]
            profile = dict(age=None, age_group=None, age_unavailable=None)
            if age and age.isdigit():
                profile["age"] = int(age)
            elif age:
                profile["age_group" if age == "minor" else "age_unavailable"] = age
            turns.append(dict(text=turn["text"], facts=turn["facts"], exactFacts=True, profile=profile,
                              results=len(turn["candidates"]), reload=number == 2,
                              screenshot=case["id"] + "-t2" if number == 2 else "",
                              urgent=bool({"urgent", "danger"}.intersection(turn["checks"]))))
        yield dict(id=case["id"], turns=turns, summaryScreenshot="summary" if case["id"] == "R600-17" else "")


def check(output):
    output.mkdir(parents=True, exist_ok=False)
    cases = release_cases()
    rows = evaluate("all", suite=cases, scorer=release_errors)
    with (output / "api.json").open("x", encoding="utf8") as stream:
        json.dump(rows, stream, ensure_ascii=False, indent=2)
    # Hai tiến trình để không vượt ngân sách request mỗi phút của một máy chủ.
    browser = []
    for index, batch in enumerate((cases[:13], cases[13:])):
        browser.extend(verify(output / f"web{index}", False, scenarios_for_run=lambda _: browser_cases(batch)))
    fields = ("scenario", "turn", "text", "facts", "profile", "pending", "candidates", "dialogue",
              "reply", "urgent", "primary", "safety")
    failures = {}
    for api, dom in zip(rows, browser, strict=True):
        problems = api["errors"] + [key for key in fields if api[key] != dom[key]]
        if api["semantic"]["answer"] != dom["turn_semantics"]["answer"]:
            problems.append("answer")
        if problems:
            failures[f"{api['scenario']}/{api['turn']}"] = problems
    (output / "score.json").write_text(json.dumps(failures, indent=2), encoding="utf8")
    print(f"{len(cases)} phiên, {len(rows)} lượt, {len(failures)} lỗi.")
    if failures or not rows:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    check(parser.parse_args().output.resolve())
