"""Structured JSON logging for Voive Agent.

Provides centralized logging configuration with:
- JSON formatting for easy parsing
- Contextual fields (tenant_id, call_id, trace_id)
- Log level filtering
- Secret redaction
- Integration with OpenTelemetry tracing
"""

import logging
import json
import sys
import re
from datetime import datetime
from typing import Any, Dict, Optional
from pythonjsonlogger import jsonlogger

from core.tracing import get_current_trace_id, get_current_span_id

# ============================================================================
# CONFIGURATION
# ============================================================================

LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(timestamp)s %(level)s %(message)s %(tenant_id)s %(call_id)s %(trace_id)s"

# Patterns for secret redaction
SECRET_PATTERNS = [
    (re.compile(r'(api[_-]?key["\']?\s*[:=]\s*["\']?)([a-zA-Z0-9_\-]+)'), r'\1***REDACTED***'),
    (re.compile(r'(token["\']?\s*[:=]\s*["\']?)([a-zA-Z0-9_\-\.]+)'), r'\1***REDACTED***'),
    (re.compile(r'(password["\']?\s*[:=]\s*["\']?)([^\s"\']+)'), r'\1***REDACTED***'),
    (re.compile(r'(secret["\']?\s*[:=]\s*["\']?)([a-zA-Z0-9_\-]+)'), r'\1***REDACTED***'),
    (re.compile(r'(authorization:\s*bearer\s+)([a-zA-Z0-9_\-\.]+)', re.IGNORECASE), r'\1***REDACTED***'),
]

# ============================================================================
# CUSTOM JSON FORMATTER
# ============================================================================

class VoiveJSONFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional context fields."""
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]):
        """Add custom fields to log record."""
        super().add_fields(log_record, record, message_dict)
        
        # Add timestamp
        log_record['timestamp'] = datetime.utcnow().isoformat() + 'Z'
        
        # Add log level
        log_record['level'] = record.levelname
        
        # Add logger name
        log_record['logger'] = record.name
        
        # Add module and function
        log_record['module'] = record.module
        log_record['function'] = record.funcName
        log_record['line'] = record.lineno
        
        # Add trace context from OpenTelemetry
        trace_id = get_current_trace_id()
        span_id = get_current_span_id()
        
        if trace_id:
            log_record['trace_id'] = trace_id
        if span_id:
            log_record['span_id'] = span_id
        
        # Add contextual fields from extra
        if hasattr(record, 'tenant_id'):
            log_record['tenant_id'] = record.tenant_id
        if hasattr(record, 'call_id'):
            log_record['call_id'] = record.call_id
        if hasattr(record, 'user_id'):
            log_record['user_id'] = record.user_id
        if hasattr(record, 'ticket_id'):
            log_record['ticket_id'] = record.ticket_id
        
        # Redact secrets
        if 'message' in log_record:
            log_record['message'] = redact_secrets(str(log_record['message']))

# ============================================================================
# SECRET REDACTION
# ============================================================================

def redact_secrets(text: str) -> str:
    """
    Redact sensitive information from log messages.
    
    Args:
        text: Log message text
        
    Returns:
        Text with secrets redacted
    """
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text

# ============================================================================
# LOGGER CONFIGURATION
# ============================================================================

def configure_logging(
    level: int = LOG_LEVEL,
    json_format: bool = True,
    log_file: Optional[str] = None
):
    """
    Configure application logging.
    
    Args:
        level: Log level (logging.DEBUG, INFO, WARNING, ERROR)
        json_format: Use JSON formatting
        log_file: Optional file path for file logging
    """
    # Create root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    
    if json_format:
        # JSON formatter for structured logging
        formatter = VoiveJSONFormatter(
            '%(timestamp)s %(level)s %(name)s %(message)s'
        )
    else:
        # Human-readable formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Add file handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Set third-party library log levels
    logging.getLogger('uvicorn').setLevel(logging.WARNING)
    logging.getLogger('fastapi').setLevel(logging.INFO)
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('opentelemetry').setLevel(logging.WARNING)

# ============================================================================
# CONTEXTUAL LOGGER
# ============================================================================

class ContextLogger:
    """Logger with automatic context injection."""
    
    def __init__(
        self,
        name: str,
        tenant_id: Optional[str] = None,
        call_id: Optional[str] = None,
        user_id: Optional[str] = None,
        ticket_id: Optional[str] = None
    ):
        """
        Initialize contextual logger.
        
        Args:
            name: Logger name
            tenant_id: Tenant identifier
            call_id: Call identifier
            user_id: User identifier
            ticket_id: Ticket identifier
        """
        self.logger = logging.getLogger(name)
        self.context = {
            'tenant_id': tenant_id,
            'call_id': call_id,
            'user_id': user_id,
            'ticket_id': ticket_id,
        }
    
    def _log(self, level: int, message: str, **kwargs):
        """Internal logging method with context."""
        extra = {**self.context, **kwargs}
        # Remove None values
        extra = {k: v for k, v in extra.items() if v is not None}
        self.logger.log(level, message, extra=extra)
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self._log(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self._log(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self._log(logging.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self._log(logging.CRITICAL, message, **kwargs)
    
    def exception(self, message: str, **kwargs):
        """Log exception with traceback."""
        extra = {**self.context, **kwargs}
        extra = {k: v for k, v in extra.items() if v is not None}
        self.logger.exception(message, extra=extra)
    
    def with_context(self, **kwargs) -> 'ContextLogger':
        """
        Create new logger with additional context.
        
        Returns:
            New ContextLogger with merged context
        """
        new_context = {**self.context, **kwargs}
        return ContextLogger(
            self.logger.name,
            tenant_id=new_context.get('tenant_id'),
            call_id=new_context.get('call_id'),
            user_id=new_context.get('user_id'),
            ticket_id=new_context.get('ticket_id'),
        )

# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def get_logger(
    name: str,
    tenant_id: Optional[str] = None,
    call_id: Optional[str] = None,
    **kwargs
) -> ContextLogger:
    """
    Get contextual logger instance.
    
    Args:
        name: Logger name
        tenant_id: Tenant identifier
        call_id: Call identifier
        **kwargs: Additional context fields
        
    Returns:
        ContextLogger instance
    """
    return ContextLogger(name, tenant_id=tenant_id, call_id=call_id, **kwargs)

# ============================================================================
# AUDIT LOGGING
# ============================================================================

class AuditLogger:
    """Specialized logger for audit events."""
    
    def __init__(self):
        self.logger = logging.getLogger('voive.audit')
    
    def log_event(
        self,
        event_type: str,
        actor: str,
        action: str,
        resource: str,
        result: str,
        tenant_id: Optional[str] = None,
        **kwargs
    ):
        """
        Log audit event.
        
        Args:
            event_type: Type of event (e.g., 'policy_check', 'approval')
            actor: Who performed the action
            action: What action was performed
            resource: What resource was affected
            result: Result of the action
            tenant_id: Tenant identifier
            **kwargs: Additional context
        """
        extra = {
            'event_type': event_type,
            'actor': actor,
            'action': action,
            'resource': resource,
            'result': result,
            'tenant_id': tenant_id,
            **kwargs
        }
        extra = {k: v for k, v in extra.items() if v is not None}
        
        self.logger.info(
            f"Audit: {event_type} - {actor} {action} {resource} -> {result}",
            extra=extra
        )

# Global audit logger
audit_logger = AuditLogger()

# ============================================================================
# INITIALIZATION
# ============================================================================

# Configure logging on import
configure_logging()

# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    print("Structured Logging Demo")
    print("=" * 80)
    
    # Configure with DEBUG level
    configure_logging(level=logging.DEBUG)
    
    # Create contextual logger
    logger = get_logger(
        "voive.demo",
        tenant_id="acme-corp",
        call_id="CALL-12345"
    )
    
    # Log various levels
    logger.debug("Debug message", component="stt")
    logger.info("Processing call", status="started")
    logger.warning("High latency detected", latency_ms=1500)
    logger.error("API call failed", error_type="timeout", retry_count=3)
    
    # Test secret redaction
    logger.info("API key is: api_key=sk_test_123456789")
    logger.info("Token: token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9")
    
    # Test exception logging
    try:
        raise ValueError("Demo exception")
    except Exception:
        logger.exception("Caught exception")
    
    # Test audit logging
    audit_logger.log_event(
        event_type="policy_check",
        actor="system",
        action="check",
        resource="policy:refund",
        result="approved",
        tenant_id="acme-corp",
        ticket_id="TICK-001"
    )
    
    print("\n✓ Logs written in JSON format above")
    print("✓ Secrets automatically redacted")
    print("✓ Trace context automatically included")
