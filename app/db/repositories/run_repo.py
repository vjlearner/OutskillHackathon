from sqlmodel import Session, select

from app.db.models import Run


class RunRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, run: Run) -> Run:
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        return run

    def get_by_run_id(self, run_id: str) -> Run | None:
        return self.session.exec(select(Run).where(Run.run_id == run_id)).first()

    def list_all(self) -> list[Run]:
        return list(self.session.exec(select(Run).order_by(Run.id.desc())).all())

    def save(self, run: Run) -> Run:
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        return run
