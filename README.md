# Incident Analysis Backend

FastAPI + LangGraph backend for multi-agent DevOps incident analysis.

## Features
- Plain-text log upload and analysis
- Actual LangGraph workflow with conditional Slack and Jira branches
- Rule-based parsing and classification with optional OpenRouter LLM enhancement
- Deduplication and grouping
- Remediation and cookbook generation
- Optional Slack and Jira integrations via config toggles
- Swagger docs and standalone test scripts
- Demo endpoint for backend-only validation before the frontend exists

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config/app.example.yaml config/app.yaml
cp config/integrations.example.yaml config/integrations.yaml
cp config/providers.example.yaml config/providers.yaml
cp .env.example .env
PYTHONPATH=. uvicorn app.main:app --reload
```

Open Swagger at `http://localhost:8000/docs`.

## Test without frontend
```bash
PYTHONPATH=. python scripts/run_sample_analysis.py --file tests/fixtures/sample_k8s.log
PYTHONPATH=. python scripts/test_llm.py
PYTHONPATH=. python scripts/test_slack.py
PYTHONPATH=. python scripts/test_jira.py
PYTHONPATH=. python scripts/smoke_test_api.py
pytest
```

## Useful endpoints
- `GET /health`
- `GET /config/status`
- `POST /api/v1/runs/upload`
- `POST /api/v1/runs/{run_id}/analyze`
- `GET /api/v1/runs/{run_id}`
- `GET /api/v1/runs/{run_id}/incidents`
- `GET /api/v1/runs/{run_id}/cookbook`
- `POST /api/v1/demo/analyze-sample`
- `POST /api/v1/integrations/slack/test`
- `POST /api/v1/integrations/jira/test`
- `POST /api/v1/integrations/llm/test`
- `GET /api/v1/workflow/mermaid`
- `GET /api/v1/workflow/mermaid/view`

## Config notes
- YAML files remain the default config layer for non-secret settings
- `.env` overrides YAML for secrets and quick local flags
- `integrations.slack.enabled`: enable or disable Slack node
- `integrations.jira.enabled`: enable or disable Jira node
- `integrations.*.test_mode`: validate flow without external calls
- `llm.provider`: set to `openrouter`
- `llm.model`: default `openai/gpt-5-nano`
- Put API keys in `.env` for the demo

### Suggested `.env` keys
- `OPENROUTER_API_KEY`
- `SLACK_WEBHOOK_URL` or `SLACK_BOT_TOKEN`
- `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`
- `APP_API_KEY` if you enable the auth placeholder

## Current implementation scope
This backend is fully runnable and testable now. The core analysis path is rule-based first, with LangGraph orchestration and optional external integrations. The next layer you may want after this is richer parsing patterns, more granular severity scoring, and optional LLM-assisted remediation refinement.


## Mermaid workflow view
- Open `GET /api/v1/workflow/mermaid` to fetch Mermaid graph text for frontend rendering.
- Open `GET /api/v1/workflow/mermaid/view` in a browser to see a rendered graph immediately.


## Next-stage features included
- LLM-enhanced remediation and cookbook generation through the OpenRouter provider abstraction
- Slack webhook or Slack Web API mode (`integrations.slack.mode = webhook|api`)
- Richer Jira issue payload generation for grouped critical incidents
- Dynamic Mermaid graph output that reflects Slack/Jira/LLM config state


## Additional endpoints

- `GET /api/v1/runs/{run_id}/timeline`
- `GET /api/v1/runs/{run_id}/root-cause`


## Artifact and Export Endpoints

- `GET /api/v1/runs/{run_id}/artifacts` lists persisted artifacts for a run
- `GET /api/v1/runs/{run_id}/export/json` returns a full JSON export of the run
- `GET /api/v1/runs/{run_id}/export/markdown` returns a Markdown incident report
