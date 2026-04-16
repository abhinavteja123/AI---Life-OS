"""SQLAlchemy engine and session setup — supports SQLite and Supabase PostgreSQL."""
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.config import DATABASE_URL, PROJECT_ROOT


class Base(DeclarativeBase):
    pass


def get_engine():
    u = make_url(DATABASE_URL)
    connect_args = {}

    if u.drivername.startswith("sqlite"):
        # SQLite — disable same-thread check for FastAPI async compatibility
        connect_args["check_same_thread"] = False
        return create_engine(DATABASE_URL, echo=False, connect_args=connect_args)

    # PostgreSQL / Supabase — require SSL, set connect timeout
    connect_args = {
        "sslmode": "require",
        "connect_timeout": 10,
    }
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        connect_args=connect_args,
        pool_pre_ping=True,        # verify connection before use
        pool_size=3,               # small pool for Supabase free tier
        max_overflow=5,
        pool_timeout=30,
        pool_recycle=1800,         # recycle every 30 min
    )
    return engine


engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Create all tables if they don't exist."""
    from backend.database import models_orm  # noqa: F401

    u = make_url(DATABASE_URL)
    if u.drivername == "sqlite" and u.database:
        db_path = Path(u.database)
        if not db_path.is_absolute():
            db_path = PROJECT_ROOT / db_path
        parent = db_path.parent
        if str(parent) not in (".", ""):
            parent.mkdir(parents=True, exist_ok=True)

    Base.metadata.create_all(bind=engine)
