from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = BASE_DIR / "config"
ENV_PATH = BASE_DIR / ".env"


class AppSettings(BaseModel):
    env: str = "dev"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"


class AnalysisSettings(BaseModel):
    jira_confidence_threshold: float = 0.75
    critical_severity_levels: list[str] = Field(default_factory=lambda: ["critical", "high"])
    enable_deduplication: bool = True
    enable_grouping: bool = True
    max_upload_size_mb: int = 10


class StorageSettings(BaseModel):
    database_url: str = "sqlite:///./incident_ops.db"
    artifact_dir: str = "./data/artifacts"


class SlackSettings(BaseModel):
    enabled: bool = False
    test_mode: bool = True
    mode: str = "webhook"
    webhook_url: str = ""
    bot_token: str = ""
    default_channel: str = "#incidents"


class JiraSettings(BaseModel):
    enabled: bool = False
    test_mode: bool = True
    base_url: str = ""
    email: str = ""
    api_token: str = ""
    project_key: str = "OPS"
    issue_type: str = "Task"


class IntegrationsSettings(BaseModel):
    slack: SlackSettings = Field(default_factory=SlackSettings)
    jira: JiraSettings = Field(default_factory=JiraSettings)


class LLMSettings(BaseModel):
    enabled: bool = True
    provider: str = "openrouter"
    model: str = "openai/gpt-5-nano"
    api_key: str = ""
    base_url: str = "https://openrouter.ai/api/v1"
    temperature: float = 0.1
    max_tokens: int = 1200
    timeout_seconds: int = 60
    app_name: str = "incident-analysis-suite"
    app_url: str = "http://localhost:8000"
    mock_mode: bool = False


class SecuritySettings(BaseModel):
    enabled: bool = False
    api_key: str = ""
    header_name: str = "X-API-Key"


class Settings(BaseModel):
    app: AppSettings = Field(default_factory=AppSettings)
    analysis: AnalysisSettings = Field(default_factory=AnalysisSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    integrations: IntegrationsSettings = Field(default_factory=IntegrationsSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)


DEFAULTS = Settings()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _parse_float(value: str | None, default: float) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _clean_empty_values(data: Any) -> Any:
    if isinstance(data, dict):
        cleaned = {}
        for key, value in data.items():
            cleaned_value = _clean_empty_values(value)
            if cleaned_value in ("", None, {}, []):
                continue
            cleaned[key] = cleaned_value
        return cleaned
    return data


def _env_overrides() -> dict[str, Any]:
    return {
        "llm": {
            "enabled": _parse_bool(os.getenv("LLM_ENABLED"), DEFAULTS.llm.enabled),
            "provider": os.getenv("LLM_PROVIDER", ""),
            "model": os.getenv("LLM_MODEL", ""),
            "api_key": os.getenv("OPENROUTER_API_KEY", ""),
            "base_url": os.getenv("OPENROUTER_BASE_URL", ""),
            "temperature": _parse_float(os.getenv("LLM_TEMPERATURE"), DEFAULTS.llm.temperature),
            "max_tokens": _parse_int(os.getenv("LLM_MAX_TOKENS"), DEFAULTS.llm.max_tokens),
            "mock_mode": _parse_bool(os.getenv("LLM_MOCK_MODE"), DEFAULTS.llm.mock_mode),
        },
        "integrations": {
            "slack": {
                "enabled": _parse_bool(os.getenv("SLACK_ENABLED"), DEFAULTS.integrations.slack.enabled),
                "test_mode": _parse_bool(os.getenv("SLACK_TEST_MODE"), DEFAULTS.integrations.slack.test_mode),
                "mode": os.getenv("SLACK_MODE", ""),
                "webhook_url": os.getenv("SLACK_WEBHOOK_URL", ""),
                "bot_token": os.getenv("SLACK_BOT_TOKEN", ""),
                "default_channel": os.getenv("SLACK_DEFAULT_CHANNEL", ""),
            },
            "jira": {
                "enabled": _parse_bool(os.getenv("JIRA_ENABLED"), DEFAULTS.integrations.jira.enabled),
                "test_mode": _parse_bool(os.getenv("JIRA_TEST_MODE"), DEFAULTS.integrations.jira.test_mode),
                "base_url": os.getenv("JIRA_BASE_URL", ""),
                "email": os.getenv("JIRA_EMAIL", ""),
                "api_token": os.getenv("JIRA_API_TOKEN", ""),
                "project_key": os.getenv("JIRA_PROJECT_KEY", ""),
                "issue_type": os.getenv("JIRA_ISSUE_TYPE", ""),
            },
        },
        "security": {
            "enabled": _parse_bool(os.getenv("APP_SECURITY_ENABLED"), DEFAULTS.security.enabled),
            "api_key": os.getenv("APP_API_KEY", ""),
            "header_name": os.getenv("APP_API_KEY_HEADER", ""),
        },
    }


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def load_settings() -> Settings:
    load_dotenv(ENV_PATH, override=False)

    app_cfg = _read_yaml(CONFIG_DIR / "app.yaml")
    if not app_cfg:
        app_cfg = _read_yaml(CONFIG_DIR / "app.example.yaml")
    integrations_cfg = _read_yaml(CONFIG_DIR / "integrations.yaml")
    if not integrations_cfg:
        integrations_cfg = _read_yaml(CONFIG_DIR / "integrations.example.yaml")
    providers_cfg = _read_yaml(CONFIG_DIR / "providers.yaml")
    if not providers_cfg:
        providers_cfg = _read_yaml(CONFIG_DIR / "providers.example.yaml")

    merged: dict[str, Any] = {}
    merged = _deep_merge(merged, app_cfg)
    merged = _deep_merge(merged, integrations_cfg)
    merged = _deep_merge(merged, providers_cfg)
    merged = _deep_merge(merged, _clean_empty_values(_env_overrides()))
    return Settings(**merged)


settings = load_settings()
