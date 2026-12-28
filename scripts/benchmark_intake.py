"""Compare how well each model reads hard Vietnamese sentences. Synthetic text only; keys are never printed.

    python -B -m scripts.benchmark_intake OUTPUT_DIR provider=model [provider=model ...]

OpenRouter's free tier allows about 50 requests a day, so keep the case list short.
"""
import json
import pathlib
import sys
import time

from environment import load_environment

load_environment()
import intake  # noqa: E402
from conversation import new_conversation  # noqa: E402

# (message, last bot question, findings that must appear, detail fields that must appear)
CASES = [
    ("tối ngủ mắt cứ mở trao tráo tới sáng", "", {("restlessness", "present", "self")}, set()),
    ("mà cứ mắc đi hoài à", "Ngoài tiểu buốt, bạn có tiểu nhiều không?", {("frequent_urination", "present", "self")}, set()),
    ("tui hổng có sốt nhưng ho quá trời, cổ đau rát", "",
     {("fever", "absent", "self"), ("cough", "present", "self"), ("sore_throat", "present", "self")}, set()),
    ("mấy đầu ngón tay tui cứ tê rần rần", "", {("other", "present", "self")}, set()),
    ("bữa giờ chắc cũng cả tuần", "Bạn bị đau bụng từ khi nào?", set(), {"onset"}),
    ("má tui bị chóng mặt còn tui thì ăn gì cũng ói ra", "",
     {("dizziness", "present", "other"), ("vomiting", "present", "self")}, set()),
    ("nguoi ret run, dau oc quay cuong, an khong vo", "",
     {("chills", "present", "self"), ("dizziness", "present", "self"), ("loss_of_appetite", "present", "self")}, set()),
    ("bữa nay trời nóng quá, uống thuốc gì cho mát ha", "", set(), set()),
]
EQUIVALENT = {"spinning_movements": "dizziness", "shivering": "chills", "continuous_cough": "cough"}


def run(provider, model, message, question):
    conv = new_conversation()
    if question:
        conv["messages"] = [{"role": "bot", "content": question}]
    messages = [{"role": "system", "content": intake._PROMPT},
                {"role": "user", "content": json.dumps(intake.context_for(message, conv), ensure_ascii=False)}]
    started = time.monotonic()
    content, status, failure, _ = intake._request(provider, model, messages, 20)
    seconds = time.monotonic() - started
    if not failure:
        try:
            return intake.decode(content, message), None, seconds
        except (KeyError, TypeError, ValueError, AttributeError):
            failure = "invalid_output"
    return None, failure, seconds


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True)
    report = []
    for spec in sys.argv[2:]:
        provider, model = spec.split("=", 1)
        rows = []
        for message, question, wanted, fields in CASES:
            result, failure, seconds = run(provider, model, message, question)
            got = {(EQUIVALENT.get(f["code"], f["code"]), f["state"], f["who"]) for f in result["findings"]} if result else set()
            missing, extra = wanted - got, got - wanted
            details = {d["field"] for d in result["details"]} if result else set()
            rows.append({"message": message, "failure": failure, "seconds": round(seconds, 2), "got": sorted(got),
                         "passed": not failure and not missing and not extra and fields <= details})
            time.sleep(4)
        answered = [r for r in rows if not r["failure"]]
        times = sorted(r["seconds"] for r in answered)
        report.append({"provider": provider, "model": model, "passed": sum(r["passed"] for r in rows), "answered": len(answered),
                       "cases": len(rows), "median_seconds": times[len(times) // 2] if times else None, "rows": rows})
        print(f"{provider:11} {model:52} đúng {report[-1]['passed']}/{len(rows)}, đáp {len(answered)}/{len(rows)}, "
              f"trung vị {report[-1]['median_seconds']} s", flush=True)
    (out / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
