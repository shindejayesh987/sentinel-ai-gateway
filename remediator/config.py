import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    SENTINEL_WEBHOOK_SECRET = os.getenv("SENTINEL_WEBHOOK_SECRET", "your-sentinel-webhook-secret")
    SENTINEL_ENV = os.getenv("SENTINEL_ENV", "dev")

settings = Settings()
