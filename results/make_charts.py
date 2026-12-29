"""Draw the write-up charts from results.csv.

Run from the project folder: python results/make_charts.py
"""

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files without opening a window
import matplotlib.pyplot as plt

RESULTS = Path(__file__).parent
NAMES = {"haiku": "Claude Haiku 5.5", "pcc": "Apple PCC", "siri": "Siri",
         "fm_local": "Apple local", "llama": "Llama 3.2 3B"}
ANSWERED = ("correct", "incorrect")


def load(task):
    with open(RESULTS / "results.csv") as f:
        return {(r["model"], int(r["question_no"])): r for r in csv.DictReader(f) if r["eval"] == task}


def common_questions(table, models):
    """The first 100 questions that every one of these models answered."""
    return [n for n in range(1, 101)
            if all(table.get((m, n), {}).get("result") in ANSWERED for m in models)]


def score(table, model, questions):
    return sum(table[model, n]["result"] == "correct" for n in questions) / len(questions)


def wilson(p, n, z=1.96):
    """95% Wilson interval for a proportion, which stays between 0 and 1."""
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def finish(fig, ax, title, name):
    ax.set_title(title, loc="left")
    ax.set_xlabel("Correct (%)")
    ax.set_xlim(0, 112)
    ax.set_xticks(range(0, 101, 25))
    ax.invert_yaxis()  # first model at the top
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RESULTS / "charts" / name, dpi=200)


def gpqa():
    table = load("gpqa_diamond")
    models = ["haiku", "pcc", "siri", "fm_local", "llama"]
    questions = common_questions(table, models)
    scores = [100 * score(table, m, questions) for m in models]
    errors = [1.96 * math.sqrt(p * (100 - p) / len(questions)) for p in scores]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh([NAMES[m] for m in models], scores, xerr=errors, capsize=4, color="#4c72b0")
    for y, (p, e) in enumerate(zip(scores, errors)):
        ax.text(p + e + 2, y, f"{p:.0f}%", va="center")
    ax.axvline(25, color="grey", linestyle="--", label="Guessing (25%)")
    ax.legend(loc="lower right", frameon=False)
    finish(fig, ax, f"GPQA Diamond: {len(questions)} questions, with 95% intervals", "gpqa.png")


def humaneval():
    table = load("humaneval")
    models = ["haiku", "fm_local", "llama"]
    questions = common_questions(table, models)
    # PCC ran out of quota, so it is scored on the problems it did answer
    pcc_questions = common_questions(table, ["pcc"])

    fig, ax = plt.subplots(figsize=(8, 4))
    scored = [("haiku", questions), ("pcc", pcc_questions), ("fm_local", questions), ("llama", questions)]
    for model, asked in scored:
        partial = model == "pcc"
        name = NAMES[model] + (f"\n({len(asked)} problems only)" if partial else "")
        p = score(table, model, asked)
        low, high = wilson(p, len(asked))
        ax.barh(name, 100 * p, xerr=[[100 * (p - low)], [100 * (high - p)]], capsize=4,
                color="#4c72b0", alpha=0.5 if partial else 1, hatch="//" if partial else None)
        ax.text(100 * high + 2, name, f"{100 * p:.0f}%", va="center")
    finish(fig, ax, f"HumanEval: first {len(questions)} problems, with 95% intervals", "humaneval.png")


if __name__ == "__main__":
    gpqa()
    humaneval()
