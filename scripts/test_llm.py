from app.core.config import settings
from app.services.llm.openrouter_provider import OpenRouterProvider

if __name__ == "__main__":
    provider = OpenRouterProvider()
    response = provider.generate_text("You are a connectivity checker.", "Reply with ok.")
    print({
        "enabled": settings.llm.enabled,
        "provider": settings.llm.provider,
        "model": settings.llm.model,
        "mock_mode": settings.llm.mock_mode,
        "configured": bool(settings.llm.api_key),
        "response": response,
    })
