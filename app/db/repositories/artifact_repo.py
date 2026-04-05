from sqlmodel import Session, select

from app.db.models import Artifact


class ArtifactRepository:
    def __init__(self, session: Session):
        self.session = session

    def upsert(self, run_id: str, artifact_type: str, payload: str, content_type: str = "application/json") -> Artifact:
        row = self.session.exec(
            select(Artifact).where(Artifact.run_id == run_id, Artifact.artifact_type == artifact_type)
        ).first()
        if row is None:
            row = Artifact(run_id=run_id, artifact_type=artifact_type, payload=payload, content_type=content_type)
        else:
            row.payload = payload
            row.content_type = content_type
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return row

    def get(self, run_id: str, artifact_type: str) -> Artifact | None:
        return self.session.exec(
            select(Artifact).where(Artifact.run_id == run_id, Artifact.artifact_type == artifact_type)
        ).first()

    def list_for_run(self, run_id: str) -> list[Artifact]:
        return list(self.session.exec(select(Artifact).where(Artifact.run_id == run_id)).all())
