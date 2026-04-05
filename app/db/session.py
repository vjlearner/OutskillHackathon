from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings


database_url = settings.storage.database_url
if database_url.startswith("sqlite:///"):
    db_file = database_url.replace("sqlite:///", "")
    Path(db_file).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(database_url, echo=False)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
