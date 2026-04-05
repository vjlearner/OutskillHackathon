from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import uuid4

from app.graph.workflow import AnalysisWorkflow
from app.services.ingestion.reader import LogReader


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", required=True)
    args = parser.parse_args()

    reader = LogReader()
    loaded = reader.load_file(args.file)
    run_id = f"run_{uuid4().hex[:10]}"
    result = AnalysisWorkflow().run(run_id=run_id, filename=loaded.filename, lines=loaded.lines)
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    out_file = output_dir / f"{run_id}_result.json"
    out_file.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "incident_count": len(result["incidents"]),
                "slack_status": result["slack_status"],
                "jira_status": result["jira_status"],
                "cookbook_markdown": result["cookbook_markdown"],
                "incidents": [item.model_dump() for item in result["incidents"]],
            },
            indent=2,
        )
    )
    print(f"Run ID: {run_id}")
    print(f"Incidents found: {len(result['incidents'])}")
    print(f"Slack: {result['slack_status']}")
    print(f"Jira: {result['jira_status']}")
    print(f"Output: {out_file}")


if __name__ == "__main__":
    main()
