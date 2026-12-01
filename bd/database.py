"""Conexión a SQLite con la estructura utilizada en clase."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm.session import sessionmaker

sqliteName = "movies.sqlite"
base_dir = os.path.dirname(os.path.realpath(__file__))
databaseUrl = f"sqlite:///{os.path.join(base_dir, sqliteName)}"

engine = create_engine(databaseUrl, echo=True,
                       connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)
Base = declarative_base()
