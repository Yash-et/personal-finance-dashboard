import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")

APP_NAME = os.getenv(
    "APP_NAME",
    "Personal Finance Dashboard",
)

APP_ENV = os.getenv("APP_ENV", "development")

DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "INR")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{ROOT_DIR / 'data' / 'finance.db'}",
)
