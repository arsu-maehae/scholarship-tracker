import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

from settings import app_mode, database_url, engine_options

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

MODE = app_mode(os.environ)

engine = create_engine(database_url(os.environ), **engine_options(os.environ))
