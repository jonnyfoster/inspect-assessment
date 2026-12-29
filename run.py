"""Run GPQA Diamond on every model evaluated, over the first 100 questions.

Needs Ollama running, the Siri AI app open, and "fm serve --port 1976" started
from the Terminal app. See README.md.
"""

from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.model import get_model
from inspect_evals.gpqa import gpqa_diamond

import siri_provider  # noqa: F401  (registers the "apple" provider)

# get_model() below needs the FM_ variables before eval() would load them
load_dotenv()

if __name__ == "__main__":
    models = [
        "anthropic/claude-haiku-5-5",
        "ollama/llama3.2:3b",
        get_model("openai-api/fm/system", stream=True),
        get_model("openai-api/fm/pcc", stream=True),
        "apple/siri",
    ]
    # gpqa_diamond asks each question 4 times unless epochs is set. A question
    # that keeps erroring (guardrail block, quota or Siri) is left unscored
    eval(
        gpqa_diamond(),
        model=models,
        max_tasks=1,
        max_connections=1,
        max_retries=3,
        fail_on_error=False,
        epochs=1,
        limit=100,
    )
