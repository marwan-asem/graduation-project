from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependency installed in normal app setup
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_env: str
    face_match_threshold: float
    camera_index: int


def get_settings() -> Settings:
    env_path = BASE_DIR / ".env"
    if load_dotenv and env_path.exists():
        load_dotenv(env_path)

    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://attendance_user:attendance_password@localhost:5432/attendance_app",
        ),
        app_env=os.getenv("APP_ENV", "development"),
        face_match_threshold=float(os.getenv("FACE_MATCH_THRESHOLD", "0.45")),
        camera_index=int(os.getenv("CAMERA_INDEX", "0")),
    )
