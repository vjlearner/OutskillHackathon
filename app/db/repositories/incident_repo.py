import json

from sqlmodel import Session, select

from app.db.models import Incident
from app.schemas.incident import IncidentRecord


class IncidentRepository:
    def __init__(self, session: Session):
        self.session = session

    def replace_for_run(self, run_id: str, incidents: list[IncidentRecord]) -> None:
        existing = list(self.session.exec(select(Incident).where(Incident.run_id == run_id)).all())
        for row in existing:
            self.session.delete(row)
        for incident in incidents:
            self.session.add(
                Incident(
                    incident_id=incident.incident_id,
                    run_id=run_id,
                    payload_json=incident.model_dump_json(),
                )
            )
        self.session.commit()

    def list_for_run(self, run_id: str) -> list[IncidentRecord]:
        rows = list(self.session.exec(select(Incident).where(Incident.run_id == run_id)).all())
        return [IncidentRecord(**json.loads(row.payload_json)) for row in rows]
