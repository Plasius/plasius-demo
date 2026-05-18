from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.config import settings

# Use SQLite options only for SQLite URLs
is_sqlite = settings.database_url.startswith("sqlite://")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(settings.database_url, connect_args=connect_args)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _):
    # Only apply SQLite pragmas if using SQLite
    if is_sqlite:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend.models import stock, fundamentals, news, filings, events, scores  # noqa: F401
    Base.metadata.create_all(bind=engine)  # creates new tables (macro_events, ai_analyses) if missing
    _run_migrations()


def _run_migrations():
    """Apply additive schema changes that CREATE_ALL won't handle on existing DBs."""
    migrations = [
        # Add golden_cross_days to sma_snapshots (scoring v2)
        "ALTER TABLE sma_snapshots ADD COLUMN golden_cross_days INTEGER DEFAULT -1",
        # Add news_score and filing_score to recommendation_scores
        "ALTER TABLE recommendation_scores ADD COLUMN news_score REAL DEFAULT 0.5",
        "ALTER TABLE recommendation_scores ADD COLUMN filing_score REAL DEFAULT 0.5",
        # Add EPS TTM to fundamental_data
        "ALTER TABLE fundamental_data ADD COLUMN eps_ttm REAL DEFAULT 0.0",
        # Add current_price to recommendation_scores
        "ALTER TABLE recommendation_scores ADD COLUMN current_price REAL DEFAULT 0.0",
    ]
    with engine.connect() as conn:
        for sql in migrations:
            try:
                conn.execute(__import__("sqlalchemy").text(sql))
                conn.commit()
            except Exception:
                # Column already exists — ignore
                conn.rollback()
