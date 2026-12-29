import asyncio

from inspect_ai.model import (
    ChatMessage, GenerateConfig, ModelAPI, ModelOutput, modelapi,
)
from inspect_ai.tool import ToolChoice, ToolInfo
from inspect_ai.util import concurrency

# Text Siri shows while it is still working
PLACEHOLDERS = {"searching", "looking into it"}

# Pause before each question, to back off between calls
DELAY_SECONDS = 3

# Siri's error reply ends like this: "Uh oh, something's wrong. Please try again."
ERROR_ENDING = "please try again"
# Siri's quota reply: "You have reached your daily request limit and can try ... later."
LIMIT_TEXT = "daily request limit"
# One try plus one retry
MAX_ATTEMPTS = 2


def is_error_reply(reply: str) -> bool:
    """True if Siri replied with an error or quota message instead of an answer."""
    text = reply.strip().rstrip(".… ").lower()
    # Length check so a long real answer containing these words is kept
    return len(text) < 150 and (text.endswith(ERROR_ENDING) or LIMIT_TEXT in text)


class SiriAPI(ModelAPI):
    async def generate(
        self,
        input: list[ChatMessage],
        tools: list[ToolInfo],
        tool_choice: ToolChoice,
        config: GenerateConfig,
    ) -> ModelOutput:
        system_text = "\n".join(m.text for m in input if m.role == "system")
        user_text = "\n".join(m.text for m in input if m.role == "user")
        prompt = "\n".join(text for text in (system_text, user_text) if text)
        # There is only one Siri window, so allow one call at a time
        async with concurrency("siri-window", 1):
            for attempt in range(1, MAX_ATTEMPTS + 1):
                # Give Siri a moment to settle, waiting longer after each failure
                await asyncio.sleep(DELAY_SECONDS * attempt)
                try:
                    reply = await self.ask(prompt)
                    break
                except RuntimeError:
                    if attempt == MAX_ATTEMPTS:
                        raise
        return ModelOutput.from_content(model=self.model_name, content=reply)


    async def ask(self, prompt: str) -> str:
        """Send one prompt to Siri, raising RuntimeError if there is no real answer."""
        process = await asyncio.create_subprocess_exec(
            "siri", prompt,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise RuntimeError(f"siri failed: {stderr.decode()}")
        reply = stdout.decode().strip()
        if reply.rstrip(".… ").lower() in PLACEHOLDERS:
            raise RuntimeError(f"siri returned a placeholder, not an answer: {reply!r}")
        if is_error_reply(reply):
            raise RuntimeError(f"siri returned an error, not an answer: {reply!r}")
        return reply


@modelapi(name="apple")
def apple():
    return SiriAPI
