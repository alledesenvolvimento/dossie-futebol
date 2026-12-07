from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Classe base para os modelos SQLAlchemy."""


def get_db() -> Generator[Session, None, None]:
    """Fornece uma sessão de banco por requisição FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Executa uma consulta simples para validar a conexão com o PostgreSQL."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True
