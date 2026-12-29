"""Run HumanEval, one shot, on every model evaluated, over the first 100 problems.

The model writes the code, then the scorer runs it against unit tests in a
Docker container with networking disabled. Needs Docker Desktop and Ollama
running, and "fm serve --port 1976" started from the Terminal app.
"""

from dotenv import load_dotenv
from inspect_ai import eval
from inspect_ai.model import GenerateConfig, get_model
from inspect_evals.humaneval import humaneval

# get_model() below needs the FM_ variables before eval() would load them
load_dotenv()

if __name__ == "__main__":
    models = [
        "anthropic/claude-haiku-5-5",
        # max_tokens cuts off a runaway reply
        get_model("ollama/llama3.2:3b", config=GenerateConfig(max_tokens=6000)),
        get_model("openai-api/fm/system", stream=True),
        get_model("openai-api/fm/pcc", stream=True),
    ]
    # A problem that keeps erroring (guardrail block or quota) is left unscored
    eval(
        humaneval(),
        model=models,
        max_tasks=1,
        max_connections=1,
        max_retries=3,
        fail_on_error=False,
        limit=100,
    )
