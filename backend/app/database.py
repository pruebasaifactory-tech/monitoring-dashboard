"""Database configuration layer for the FastAPI backend."""
from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Dict, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

Base = declarative_base()


def _env(key: str, default: str) -> str:
    """Reads environment variables with a safe fallback."""

    value = os.getenv(key)
    if value is None or not value.strip():
        logger.warning("Variable %s no definida, usando valor por defecto", key)
        return default
    return value


@dataclass(frozen=True)
class DatabaseConfig:
    """Container describing an engine configuration."""

    url: str
    echo: bool = False
    pool_size: int = 5
    max_overflow: int = 10
    future: bool = True

    def as_kwargs(self) -> Dict[str, object]:
        return {
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "echo": self.echo,
            "future": self.future,
        }


PRIMARY_CONFIG = DatabaseConfig(
    url=_env(
        "PRIMARY_DATABASE_URL",
        "postgresql+psycopg2://tickets:tickets123@localhost:5432/tickets",
    ),
    echo=_env("SQL_ECHO", "false").lower() == "true",
)

AUDIT_CONFIG = DatabaseConfig(
    url=_env(
        "AUDIT_DATABASE_URL",
        "postgresql+psycopg2://tickets:tickets123@localhost:5432/tickets",
    ),
    echo=_env("SQL_ECHO", "false").lower() == "true",
)

_engines: Dict[str, Engine] = {
    "primary": create_engine(PRIMARY_CONFIG.url, **PRIMARY_CONFIG.as_kwargs()),
    "audit": create_engine(AUDIT_CONFIG.url, **AUDIT_CONFIG.as_kwargs()),
}

_sessions: Dict[str, sessionmaker] = {
    name: sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)
    for name, engine in _engines.items()
}


def get_engine(target: str = "primary") -> Engine:
    """Returns an SQLAlchemy engine by name."""

    try:
        return _engines[target]
    except KeyError as exc:
        raise KeyError(f"Engine '{target}' no encontrado. Disponibles: {list(_engines)}") from exc


def get_session_factory(target: str = "primary") -> sessionmaker:
    """Returns the session factory for the requested engine."""

    try:
        return _sessions[target]
    except KeyError as exc:
        raise KeyError(f"Session factory '{target}' no encontrada.") from exc


@contextmanager
def session_scope(target: str = "primary") -> Generator[Session, None, None]:
    """Database session context manager used across services."""

    session = get_session_factory(target)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Error durante transacción %s", target)
        raise
    finally:
        session.close()


def healthcheck(target: str = "primary") -> bool:
    """Runs a lightweight `SELECT 1` healthcheck."""

    engine = get_engine(target)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.exception("Fallo en healthcheck para %s", target)
        return False


__all__ = [
    "Base",
    "DatabaseConfig",
    "get_engine",
    "get_session_factory",
    "session_scope",
    "healthcheck",
]
