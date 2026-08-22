from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMUsage:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


@dataclass
class LLMResponse:
    text: str
    usage: LLMUsage
    model: str
    finish_reason: str | None = None


class LLMProvider(ABC):
    """Generates grounded answers from a system prompt + user prompt.

    Implementations should be thin wrappers around the underlying chat
    completion API -- prompt construction (including the grounding /
    citation instructions) lives in `app.services.generation`, not here,
    so the grounding policy is provider-independent.
    """

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        raise NotImplementedError
