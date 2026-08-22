from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class OpenAILLMProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o"):
        self.client = AsyncOpenAI(api_key=api_key or settings.openai_api_key)
        self.model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=20))
    async def generate(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 1024
    ) -> LLMResponse:
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        choice = resp.choices[0]
        usage = LLMUsage(
            prompt_tokens=resp.usage.prompt_tokens if resp.usage else None,
            completion_tokens=resp.usage.completion_tokens if resp.usage else None,
        )
        return LLMResponse(
            text=choice.message.content or "",
            usage=usage,
            model=self.model,
            finish_reason=choice.finish_reason,
        )
