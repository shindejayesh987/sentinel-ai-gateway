import logging
from datadog import initialize, statsd
from app.config import Config

logger = logging.getLogger(__name__)

def setup_metrics():
    """
    Initialize Datadog StatsD client.
    """
    if not Config.DATADOG_ENABLED:
        logger.info("Datadog metrics disabled via config.")
        return

    options = {
        "statsd_host": Config.DATADOG_STATSD_HOST,
        "statsd_port": Config.DATADOG_STATSD_PORT
    }
    
    try:
        initialize(**options)
        logger.info(f"Datadog metrics initialized pointing to {Config.DATADOG_STATSD_HOST}:{Config.DATADOG_STATSD_PORT}")
    except Exception as e:
        logger.error(f"Failed to initialize Datadog metrics: {e}")

def record_llm_latency_ms(latency_ms: float, tags: list[str] = None):
    """
    Record LLM generation latency.
    """
    if not Config.DATADOG_ENABLED:
        return
    
    try:
        statsd.histogram('sentinel.llm.latency_ms', latency_ms, tags=tags)
    except Exception as e:
        logger.warning(f"Failed to record latency metric: {e}")

def record_llm_tokens(input_tokens: int, output_tokens: int, tags: list[str] = None):
    """
    Record LLM token usage.
    """
    if not Config.DATADOG_ENABLED:
        return

    try:
        statsd.count('sentinel.llm.tokens_input', input_tokens, tags=tags)
        statsd.count('sentinel.llm.tokens_output', output_tokens, tags=tags)
    except Exception as e:
        logger.warning(f"Failed to record token metrics: {e}")

def record_llm_cost_usd(cost: float, tags: list[str] = None):
    """
    Record estimated LLM cost.
    """
    if not Config.DATADOG_ENABLED:
        return

    try:
        statsd.distribution('sentinel.llm.cost_usd', cost, tags=tags)
    except Exception as e:
        logger.warning(f"Failed to record cost metric: {e}")
