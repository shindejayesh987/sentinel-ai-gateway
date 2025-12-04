import logging
import sys
import json
import re
from typing import Any

def mask_pii(text: str) -> str:
    """
    Very simple PII masking:
    - Masks email addresses
    - Masks potential credit card numbers (long digit sequences)
    """
    if not text:
        return text
        
    # Mask emails
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED_EMAIL]', text)
    
    # Mask long number sequences (potential CCs, 12+ digits)
    text = re.sub(r'\b\d{12,}\b', '[REDACTED_NUMBER]', text)
    
    return text

class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_record = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields if present
        if hasattr(record, "tenant_id"):
            log_record["tenant_id"] = record.tenant_id
        if hasattr(record, "request_id"):
            log_record["request_id"] = record.request_id
        if hasattr(record, "model"):
            log_record["model"] = record.model
        if hasattr(record, "route"):
            log_record["route"] = record.route
            
        return json.dumps(log_record)

def setup_logging():
    """
    Configures the root logger for the application with JSON formatting.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Create a handler that writes to stdout
    handler = logging.StreamHandler(sys.stdout)
    
    # Use JSON Formatter
    formatter = JSONFormatter()
    handler.setFormatter(formatter)
    
    # Remove existing handlers to avoid duplicates
    if root_logger.handlers:
        root_logger.handlers = []
        
    root_logger.addHandler(handler)
    
    # TODO(dd): Sensitive Data Scanner in Datadog will add an extra layer of protection.
