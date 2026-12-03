"""Conexión a Neon en Vercel y a SQLite cuando se trabaja en local."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm.session import sessionmaker

base_dir = Path(__file__).resolve().parent
load_dotenv(base_dir.parent / ".env")
database_url = os.getenv("DATABASE_URL")

if database_url:
    postgres_url = make_url(database_url)
    if postgres_url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ValueError("DATABASE_URL debe apuntar a PostgreSQL")
    engine = create_engine(postgres_url.set(drivername="postgresql+psycopg"), pool_pre_ping=True)
else:
    if os.getenv("VERCEL") == "1":
        raise RuntimeError("Falta DATABASE_URL en Vercel")
    sqlite_url = URL.create("sqlite", database=str(base_dir / "movies.sqlite"))
    engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
Base = declarative_base()
