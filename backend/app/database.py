from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def migrate_schema() -> None:
    """给已存在的 SQLite 库补齐新增列（create_all 不会修改旧表）。"""
    insp = inspect(engine)
    if "beats" not in insp.get_table_names():
        return
    columns = {c["name"] for c in insp.get_columns("beats")}
    ddl = []
    if "body" not in columns:
        ddl.append("ALTER TABLE beats ADD COLUMN body TEXT DEFAULT ''")
    if "prediction_id" not in columns:
        ddl.append("ALTER TABLE beats ADD COLUMN prediction_id INTEGER")
    if ddl:
        with engine.begin() as conn:
            for stmt in ddl:
                conn.execute(text(stmt))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
