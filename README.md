# Comparing small and hosted models with Inspect

I used [Inspect](https://inspect.aisi.org.uk/) to run two existing evals against five models, mainly to learn how Inspect and its Docker sandbox work. Runs took place from 27 to 29 December 2026.

## Setup

| Model            | How it ran                                                                        |
| ---------------- | --------------------------------------------------------------------------------- |
| Claude Haiku 5.5 | Anthropic API, default settings                                                   |
| Apple PCC        | Apple's Private Cloud Compute model, through `fm serve`                           |
| Apple local      | Apple's on-device model, through `fm serve`                                       |
| Llama 3.2 3B     | On a MacBook Air M4 (16GB), through Ollama                                        |
| Siri             | A custom Inspect model provider that types into the Siri app and reads the screen |

- **GPQA Diamond:** graduate-level science, multiple choice (guessing scores 25%). First 100 questions, one attempt each.
- **HumanEval:** short Python functions, checked by unit tests. The model gets one reply. Its code runs in a Docker container (`python:3.12-bookworm`) with no network. Replying in a format the eval can read is treated as part of the task.

## GPQA Diamond

Scored on the 90 questions that all five models answered.

![GPQA Diamond scores for five models, with 95% intervals](results/charts/gpqa.png)

| Model            | Correct | Score (95% interval) | All 100, no answer counted as wrong |
| ---------------- | ------- | -------------------- | ----------------------------------- |
| Claude Haiku 5.5 | 73/90   | 81% (±8)             | 79%                                 |
| Apple PCC        | 70/90   | 78% (±9)             | 77%                                 |
| Siri             | 51/90   | 57% (±10)            | 54%                                 |
| Apple local      | 41/90   | 46% (±10)            | 41%                                 |
| Llama 3.2 3B     | 21/90   | 23% (±9)             | 26%                                 |

Ten questions were left out: Siri returned an error message on six, and Apple's safety guardrails blocked the local model on four.

- Haiku and PCC are too close to separate.
- Siri is probably ahead of the Apple local model, but the gap could be chance.
- Llama scored about the same as guessing.

## HumanEval

![HumanEval scores for four models; Apple PCC on 37 problems, the others on 100](results/charts/humaneval.png)

| Model            | First 37 problems | First 100 problems    |
| ---------------- | ----------------- | --------------------- |
| Claude Haiku 5.5 | 37/37 (100%)      | 97/100 (97%)          |
| Apple PCC        | 32/37 (86%)       | not completed (quota) |
| Apple local      | 30/37 (81%)       | 70/100 (70%)          |
| Llama 3.2 3B     | 29/37 (78%)       | 59/100 (59%)          |
| Siri             | not assessed      | not assessed          |

The chart shows 95% Wilson intervals. PCC ran out of quota after 37 problems, so the first column is the only comparison that includes it. It is too small to separate the models well.

Siri was not assessed because reading its replies from the screen lost the code's formatting.

## Limitations

- One run per model, on the first questions of each dataset rather than a random sample.
- Siri is not a like-for-like comparison: it appears to search the web, and I can't see or control which model answers.
- Settings differ. Llama's HumanEval replies were capped at 6,000 tokens; I set no cap on the other runs in these tables.
- Both datasets are public, so models may have seen them in training. This is especially likely for HumanEval.
- The container used Inspect's defaults: no network, but code runs as root with no memory or process limits. That is acceptable for benign code, not for hostile code.

## What I learned

- Model refusals are more common than expected, even for chemistry/biology related questions that don't appear to have any dangerous intent. They are also fragile. Apple's PCC model frequently accepted an identical request sent shortly after a refusal. Looking at AISI's research blog, this appears to be quite common.
- The Siri assistant falls short of Apple's PCC model on the GPQA assessment. The initial assumption was that Siri is largely built on top of Apple's PCC model, which now seems unlikely.
- I learned how to add a new model provider to Inspect (Siri), though this is quite fragile as it relies on UI automation.
- Having an accurate scorer matters. Models can return refusal messages that may be interpreted as incorrect responses. For coding exercises, small formatting errors, or text mixed with code, can lead to responses being scored incorrectly. Whether this is desired behaviour depends on the purpose of the assessment.
- Local models (even those capable of running on low-end consumer hardware) are still capable of succeeding at increasingly complex coding challenges, especially when given tools to test and iterate on their code.

## Files

- [`results.csv`](results/results.csv): one row per question and model. It includes partial Qwen and Siri runs that are left out above.
- [`export_results.py`](results/export_results.py): builds the CSV from the logs.
- [`make_charts.py`](results/make_charts.py): draws the charts from the CSV.
- [`run.py`](run.py), [`run_coding.py`](run_coding.py): run the evals.
- [`siri_provider.py`](siri_provider.py): the Siri model provider. It relies on a locally modified copy of [`siri-cli`](https://github.com/Pasithea0/siri-cli).

## Running it

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file:

```
ANTHROPIC_API_KEY=your-key
FM_BASE_URL=http://127.0.0.1:1976/v1
FM_API_KEY=not-needed
```

| Model               | What it needs                                                                                                                    |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Claude Haiku        | An Anthropic API key                                                                                                             |
| Llama 3.2 3B        | [Ollama](https://ollama.com/), then `ollama pull llama3.2:3b`                                                                    |
| Apple local and PCC | A Mac with Apple's `fm` command, and `fm serve --port 1976` running in the Terminal app. PCC has a usage quota                   |
| Siri (GPQA only)    | The Siri AI app and [`siri-cli`](https://github.com/Pasithea0/siri-cli). My runs used a locally modified copy, not included here |

HumanEval also needs Docker Desktop.

```bash
python run.py          # GPQA Diamond, first 100 questions
python run_coding.py   # HumanEval, first 100 problems
```

Remove any model you can't run from the list in the script.
