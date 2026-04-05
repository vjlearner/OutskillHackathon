from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from app.core.config import settings


class OpenRouterProvider:
    def __init__(self) -> None:
        self.client = OpenAI(base_url=settings.llm.base_url, api_key=settings.llm.api_key)

    def is_available(self) -> bool:
        return bool(settings.llm.enabled and (settings.llm.mock_mode or settings.llm.api_key))

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if settings.llm.mock_mode:
            return self._mock_text(user_prompt)
        if not settings.llm.enabled or not settings.llm.api_key:
            return ""
        response = self.client.chat.completions.create(
            model=settings.llm.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=settings.llm.temperature,
            max_tokens=settings.llm.max_tokens,
            extra_headers={
                "HTTP-Referer": settings.llm.app_url,
                "X-Title": settings.llm.app_name,
            },
        )
        return response.choices[0].message.content or ""

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        text = self.generate_text(system_prompt, user_prompt)
        if not text:
            return {}
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"text": text}

    @staticmethod
    def _mock_text(user_prompt: str) -> str:
        prompt = user_prompt.lower()
        if "return json" in prompt and "title" in prompt:
            return json.dumps(
                {
                    "title": "Mock LLM refinement",
                    "steps": [
                        "Validate the most likely failing component first.",
                        "Confirm metrics, logs, and dependency health before restarting workloads.",
                    ],
                    "rationale": "Mock refinement generated because mock_mode is enabled.",
                    "operator_summary": "Prioritize evidence gathering, then perform the least disruptive corrective action.",
                }
            )
        if "cookbook" in prompt:
            return (
                "# LLM Enhanced Cookbook\n\n"
                "## Stabilization order\n"
                "1. Triage the highest-severity service first.\n"
                "2. Validate dependency health and rollback risk.\n"
                "3. Apply the least disruptive remediation and monitor error rates."
            )
        return "Mock LLM response: connectivity ok."
