"""Rerun the questions where Siri replied with an error or quota message, and merge the results.

Writes a new log beside the original, which is left unchanged.
Usage: python retry_siri_errors.py [path/to/log.eval]
"""

import sys

from inspect_ai import eval
from inspect_ai.log import read_eval_log, recompute_metrics, write_eval_log
from inspect_evals.gpqa import gpqa_diamond

from siri_provider import is_error_reply  # importing also registers "apple"

LOG = "logs/2026-12-28T09-20-18-00-00_gpqa-diamond_apple-siri_JESG679DGjCJ97Ufu6nFzx.eval"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else LOG
    log = read_eval_log(path)
    # Leave out any question that was still unfinished when the run was stopped
    samples = [s for s in log.samples if s.scores]
    failed = [s.id for s in samples if is_error_reply(s.output.completion)]
    if not failed:
        sys.exit("No Siri error replies in this log.")
    print(f"Retrying {len(failed)} of {len(samples)} questions")

    retry = eval(
        gpqa_diamond(),
        model="apple/siri",
        sample_id=failed,
        epochs=1,
        max_connections=1,
        fail_on_error=False,
        log_dir="logs/retries",
    )[0]
    new = {s.id: s for s in retry.samples or [] if s.scores and not s.error}

    log.samples = [new.get(s.id, s) for s in samples]
    recompute_metrics(log)
    out = path.removesuffix(".eval") + "_merged.eval"
    write_eval_log(log, out)

    score = log.results.scores[0].metrics["accuracy"].value
    print(f"Replaced {len(new)} of {len(failed)} error replies")
    print(f"Accuracy {score:.1%} on {len(log.samples)} questions, written to {out}")
