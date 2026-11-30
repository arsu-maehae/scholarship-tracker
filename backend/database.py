import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

from settings import app_mode, database_url

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

MODE = app_mode(os.environ)

engine = create_engine(
    database_url(os.environ),
    pool_pre_ping=True,
    # A hosted database that has gone to sleep needs longer to answer.
    connect_args={"connect_timeout": 15 if MODE == "public" else 5},
)
