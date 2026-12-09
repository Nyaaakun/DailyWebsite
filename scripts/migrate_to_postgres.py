import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import create_engine, func, select, text  # noqa: E402
from sqlmodel import SQLModel  # noqa: E402

from app.config import BACKEND_DIR, settings  # noqa: E402
from app.db import engine as target, init_db  # noqa: E402

SOURCE_URL = f"sqlite:///{(BACKEND_DIR / 'data' / 'app.db').as_posix()}"


def main() -> None:
    if not settings.database_url.startswith("postgresql"):
        sys.exit("DATABASE_URL must point to Postgres (set it in backend/.env).")
    source = create_engine(SOURCE_URL)
    init_db()
    tables = SQLModel.metadata.sorted_tables

    with target.begin() as dst:
        existing = sum(dst.execute(select(func.count()).select_from(t)).scalar_one() for t in tables)
        if existing and "--force" not in sys.argv:
            sys.exit(f"Target database already has {existing} rows. Re-run with --force to wipe and copy again.")
        for t in reversed(tables):
            dst.execute(t.delete())

        with source.connect() as src:
            for t in tables:
                rows = [dict(r._mapping) for r in src.execute(select(t))]
                if rows:
                    dst.execute(t.insert(), rows)
                print(f"{t.name}: {len(rows)} rows")

        for t in tables:
            if "id" in t.c:
                dst.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('\"{t.name}\"', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM \"{t.name}\"), 1), "
                    f"(SELECT MAX(id) FROM \"{t.name}\") IS NOT NULL)"
                ))
    print("Done.")


if __name__ == "__main__":
    main()
