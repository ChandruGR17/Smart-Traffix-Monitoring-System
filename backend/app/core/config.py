from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    APP_NAME: str = "Traffix API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite:///./traffix.db"

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    PROCESSED_DIR: Path = BASE_DIR / "processed"
    MODEL_DIR: Path = BASE_DIR / "ml" / "models"

    # Processing
    YOLO_MODEL: str = "yolov8n.pt"
    CONF_THRESHOLD: float = 0.4
    IOU_THRESHOLD: float = 0.5

    # Near-miss thresholds
    TTC_THRESHOLD: float = 1.5          # seconds
    PROXIMITY_THRESHOLD: float = 80.0   # pixels

    # Risk prediction
    RISK_WINDOW_MINUTES: int = 15

    class Config:
        env_file = ".env"


settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
