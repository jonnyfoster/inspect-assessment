"""Write every GPQA Diamond and HumanEval result to results.csv and print a summary.

Run from the project folder: python results/export_results.py
"""

import csv
import glob
import sys
from pathlib import Path

from inspect_ai.log import read_eval_log
from inspect_evals.gpqa import gpqa_diamond

RESULTS = Path(__file__).parent
PROJECT = RESULTS.parent
sys.path.insert(0, str(PROJECT))  # siri_provider.py and logs/ are one level up

from siri_provider import is_error_reply  # noqa: E402

# The log used for each model. Qwen's GPQA run was split over two logs
LOGS = {
    "gpqa_diamond": {
        "haiku": ["2026-12-27T22-29-09*gpqa*haiku*"],
        "pcc": ["2026-12-29T13-24-10*pcc*"],
        "siri": ["2026-12-28T09-20-18*siri*"],
        "fm_local": ["2026-12-29T13-29-53*fm-system*"],
        "llama": ["2026-12-27T22-29-09*llama*"],
        "qwen": ["2026-12-29T15-20-20*qwen*", "2026-12-29T15-56-22*qwen*"],
    },
    "humaneval": {
        "haiku": ["2026-12-29T16-04-30*haiku*"],
        "pcc": ["2026-12-29T16-08-21*pcc*"],
        "siri": ["2026-12-29T16-29-00*siri*"],
        "fm_local": ["2026-12-29T16-29-00*fm-system*"],
        "llama": ["2026-12-29T16-37-55*llama*"],
    },
}
FIELDS = ["eval", "model", "question_no", "question_id", "result", "output_tokens", "seconds"]


def result_of(sample):
    """Return correct, incorrect, or the reason there is no answer (None to skip)."""
    if sample.error:
        message = sample.error.message
        if "Cancelled" in message:
            return None
        if "RateLimit" in message:
            return "quota"
        return "blocked"  # Apple's safety guardrails
    if not sample.scores:
        return None
    if is_error_reply(sample.output.completion):
        return "siri_error"
    score = next(iter(sample.scores.values()))
    return "correct" if score.value == "C" else "incorrect"


def main():
    order = {s.id: n for n, s in enumerate(gpqa_diamond().dataset, start=1)}
    rows = []
    for task, models in LOGS.items():
        for model, patterns in models.items():
            for pattern in patterns:
                (path,) = glob.glob(f"{PROJECT}/logs/{pattern}.eval")
                for s in read_eval_log(path, resolve_attachments=True).samples:
                    result = result_of(s)
                    if result is None:
                        continue
                    number = order[s.id] if task == "gpqa_diamond" else int(s.id.split("/")[1]) + 1
                    usage = s.output.usage
                    rows.append(dict(zip(FIELDS, [
                        task, model, number, s.id, result,
                        usage.output_tokens if usage else "",
                        round(s.total_time, 1) if s.total_time else "",
                    ])))

    rows.sort(key=lambda r: (r["eval"], r["model"], r["question_no"]))
    with open(RESULTS / "results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summarise(rows)


def summarise(rows):
    """Print scores on the questions that the compared models all answered."""
    four = ["haiku", "pcc", "fm_local", "llama"]
    for task, models, limit in [
        ("gpqa_diamond", four + ["siri"], 100),
        ("humaneval", four, 100),
        ("humaneval", ["haiku", "fm_local", "llama"], 100),
    ]:
        table = {(r["model"], r["question_no"]): r for r in rows if r["eval"] == task}
        answered = [
            n for n in range(1, limit + 1)
            if all(table.get((m, n), {}).get("result") in ("correct", "incorrect") for m in models)
        ]
        print(f"\n{task}: {len(answered)} questions answered by all of {models}")
        for m in models:
            k = sum(table[m, n]["result"] == "correct" for n in answered)
            print(f"  {m:9}  {k}/{len(answered)} = {k / len(answered):.0%}")

    print("\nRows per eval and model")
    for task, models in LOGS.items():
        for m in models:
            mine = [r["result"] for r in rows if (r["eval"], r["model"]) == (task, m)]
            print(f"  {task:13}{m:9}{ {x: mine.count(x) for x in sorted(set(mine))} }")


if __name__ == "__main__":
    main()
