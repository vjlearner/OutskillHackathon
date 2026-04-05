from __future__ import annotations

from typing import Protocol


class LLMProvider(Protocol):
    def generate_text(self, system_prompt: str, user_prompt: str) -> str: ...

    def is_available(self) -> bool: ...
