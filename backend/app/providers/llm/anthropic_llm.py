from anthropic import AsyncAnthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class AnthropicLLMProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str = "claude-sonnet-4-6"):
        self.client = AsyncAnthropic(api_key=api_key or settings.anthropic_api_key)
        self.model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=20))
    async def generate(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 1024
    ) -> LLMResponse:
        resp = await self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        text = "".join(block.text for block in resp.content if block.type == "text")
        usage = LLMUsage(prompt_tokens=resp.usage.input_tokens, completion_tokens=resp.usage.output_tokens)
        return LLMResponse(text=text, usage=usage, model=self.model, finish_reason=resp.stop_reason)
