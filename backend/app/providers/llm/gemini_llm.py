import asyncio

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class GeminiLLMProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str | None = None):
        genai.configure(api_key=api_key or settings.gemini_api_key)
        self.model_name = model or settings.gemini_llm_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=20))
    def _generate_sync(self, system_prompt: str, user_prompt: str, temperature: float, max_tokens: int):
        model = genai.GenerativeModel(model_name=self.model_name, system_instruction=system_prompt)
        return model.generate_content(
            user_prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )

    async def generate(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 1024
    ) -> LLMResponse:
        result = await asyncio.to_thread(
            self._generate_sync, system_prompt, user_prompt, temperature, max_tokens
        )
        usage = LLMUsage(
            prompt_tokens=getattr(result.usage_metadata, "prompt_token_count", None),
            completion_tokens=getattr(result.usage_metadata, "candidates_token_count", None),
        )
        finish_reason = None
        if result.candidates:
            finish_reason = str(result.candidates[0].finish_reason)
        return LLMResponse(text=result.text, usage=usage, model=self.model_name, finish_reason=finish_reason)
