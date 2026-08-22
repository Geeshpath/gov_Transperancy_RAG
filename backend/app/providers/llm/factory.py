from functools import lru_cache

from app.core.config import settings
from app.providers.llm.base import LLMProvider


@lru_cache
def get_llm_provider() -> LLMProvider:
    if settings.llm_provider == "gemini":
        from app.providers.llm.gemini_llm import GeminiLLMProvider

        return GeminiLLMProvider()
    if settings.llm_provider == "anthropic":
        from app.providers.llm.anthropic_llm import AnthropicLLMProvider

        return AnthropicLLMProvider()
    if settings.llm_provider == "openai":
        from app.providers.llm.openai_llm import OpenAILLMProvider

        return OpenAILLMProvider()
    raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
