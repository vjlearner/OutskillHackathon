from app.core.config import load_settings, settings


def test_default_provider_present():
    assert settings.llm.provider in {"openrouter", "mock", "openai"}


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("SLACK_ENABLED", "true")
    monkeypatch.setenv("JIRA_PROJECT_KEY", "DEMO")
    monkeypatch.setenv("APP_API_KEY", "secret-demo-key")

    loaded = load_settings()

    assert loaded.llm.api_key == "test-openrouter-key"
    assert loaded.integrations.slack.enabled is True
    assert loaded.integrations.jira.project_key == "DEMO"
    assert loaded.security.api_key == "secret-demo-key"
