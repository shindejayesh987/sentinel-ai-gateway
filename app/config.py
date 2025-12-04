import os
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

class Config:
    GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
    GCP_LOCATION = os.getenv("GCP_LOCATION")
    GEMINI_MODEL_ID = os.getenv("GEMINI_MODEL_ID", "gemini-1.5-flash")
    PORT = int(os.getenv("PORT", "8080"))
    MOCK_LLM = os.getenv("USE_MOCK_LLM", "false").lower() == "true"

    # Datadog Config
    DD_SERVICE = os.getenv("DD_SERVICE", "sentinel-gateway")
    DD_ENV = os.getenv("DD_ENV", "dev")
    DD_VERSION = os.getenv("DD_VERSION", "0.1.0")
    
    # StatsD Config
    DATADOG_STATSD_HOST = os.getenv("DATADOG_STATSD_HOST", "127.0.0.1")
    DATADOG_STATSD_PORT = int(os.getenv("DATADOG_STATSD_PORT", "8125"))
    DATADOG_ENABLED = os.getenv("DATADOG_ENABLED", "true").lower() == "true"

    # Pricing Config (Approximate)
    GEMINI_PRICE_INPUT_PER_1M_TOKENS = float(os.getenv("GEMINI_PRICE_INPUT_PER_1M_TOKENS", "1.25"))
    GEMINI_PRICE_OUTPUT_PER_1M_TOKENS = float(os.getenv("GEMINI_PRICE_OUTPUT_PER_1M_TOKENS", "5.00"))

    @classmethod
    def estimate_gemini_cost(cls, input_tokens: int, output_tokens: int) -> float:
        """
        Estimate cost in USD based on token usage.
        """
        input_cost = (input_tokens / 1_000_000) * cls.GEMINI_PRICE_INPUT_PER_1M_TOKENS
        output_cost = (output_tokens / 1_000_000) * cls.GEMINI_PRICE_OUTPUT_PER_1M_TOKENS
        return input_cost + output_cost

    @classmethod
    def validate(cls):
        missing = []
        if not cls.GCP_PROJECT_ID:
            missing.append("GCP_PROJECT_ID")
        if not cls.GCP_LOCATION:
            missing.append("GCP_LOCATION")
        
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

# Validate config on import (fail fast)
# Note: We might want to delay this if we want to allow importing Config without crashing,
# but for this MVP, failing fast is good.
try:
    Config.validate()
except ValueError as e:
    # We print and re-raise to ensure it's visible in logs even if logging isn't set up yet
    print(f"Configuration Error: {e}")
    # We don't raise here to allow build/test phases that might not have env vars set
    # but the app startup will likely fail or we should check in main.py
    pass
