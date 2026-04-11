"""
database.py — PostgreSQL connection + session management.

Uses SQLAlchemy 2.x with a synchronous engine.
Every FastAPI endpoint that needs the DB calls get_db()
as a dependency to receive a managed session.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# ---------------------------------------------------------------------------
# Engine: the low-level DB connection pool.
# pool_pre_ping=True drops dead connections automatically.
# ---------------------------------------------------------------------------
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# ---------------------------------------------------------------------------
# SessionLocal: factory for individual DB sessions.
# autocommit=False → we control commit/rollback manually.
# autoflush=False  → changes are not written until we flush/commit.
# ---------------------------------------------------------------------------
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)

# ---------------------------------------------------------------------------
# Base: all ORM models inherit from this class so SQLAlchemy
# can track them and generate the corresponding SQL tables.
# ---------------------------------------------------------------------------
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a database session.

    Yields a fresh SQLAlchemy Session for each request and
    guarantees the session is closed even if an exception occurs.

    Usage in a route:
        @router.get("/...")
        def my_endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
