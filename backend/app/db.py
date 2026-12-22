from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine

from app.config import ON_VERCEL, settings

if settings.database_url.startswith("sqlite:///"):
    Path(settings.database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
elif ON_VERCEL:
    engine = create_engine(settings.database_url, poolclass=NullPool)
else:
    engine = create_engine(settings.database_url, pool_pre_ping=True)


def now() -> datetime:
    return datetime.now().astimezone()


def init_db() -> None:
    from app.modules.anime import models as _anime  # noqa: F401
    from app.modules.news import models as _news  # noqa: F401
    from app.modules.acg import models as _acg  # noqa: F401
    from app.ingest import models as _ingest  # noqa: F401
    from app.auth import models as _auth  # noqa: F401
    from app.notify import models as _notify  # noqa: F401
    from app.alerts import models as _alerts  # noqa: F401
    from app.maintenance import models as _maintenance  # noqa: F401
    from app.feedback import models as _feedback  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _add_missing_columns()
    _fill_null_defaults("acg_item", {"sale_note": ""})


def _add_missing_columns() -> None:
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in existing:
                    col_type = col.type.compile(dialect=engine.dialect)
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col_type}'))
                    # Existing rows get NULL; fill them with the model default so non-null fields stay valid.
                    default = getattr(col.default, "arg", None)
                    if isinstance(default, (str, int, float, bool)):
                        conn.execute(text(f'UPDATE "{table.name}" SET "{col.name}" = :v'), {"v": default})


def _fill_null_defaults(table: str, columns: dict) -> None:
    """One-off repair for columns that were added before _add_missing_columns filled defaults."""
    with engine.begin() as conn:
        for name, value in columns.items():
            conn.execute(text(f'UPDATE "{table}" SET "{name}" = :v WHERE "{name}" IS NULL'), {"v": value})


def get_session():
    with Session(engine) as session:
        yield session
