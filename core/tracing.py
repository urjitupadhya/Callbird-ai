"""OpenTelemetry distributed tracing for Voive Agent.

Provides automatic tracing for:
- FastAPI requests
- LLM calls
- STT/TTS operations
- Agent workflow nodes
- Database operations

Exports traces to Jaeger or OTLP-compatible backends.
"""

import os
from typing import Optional, Dict, Any, Callable
from functools import wraps
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
try:
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
except ImportError:
    OTLPSpanExporter = None

try:
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
except ImportError:
    JaegerExporter = None

try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
except ImportError:
    FastAPIInstrumentor = None
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

# ============================================================================
# CONFIGURATION
# ============================================================================

JAEGER_ENDPOINT = os.getenv("JAEGER_ENDPOINT", "http://localhost:14268/api/traces")
OTLP_ENDPOINT = os.getenv("OTLP_ENDPOINT", "http://localhost:4317")
SERVICE_NAME_VALUE = os.getenv("SERVICE_NAME", "voive-agent")
SERVICE_VERSION_VALUE = os.getenv("SERVICE_VERSION", "0.2.0")
TRACING_ENABLED = os.getenv("TRACING_ENABLED", "true").lower() == "true"
DEFAULT_EXPORTER = "otlp" if os.getenv("ENVIRONMENT", "development").lower() == "production" else "console"
EXPORTER_TYPE = os.getenv("TRACE_EXPORTER", DEFAULT_EXPORTER)  # jaeger, otlp, console

# ============================================================================
# TRACER INITIALIZATION
# ============================================================================

def init_tracing() -> trace.Tracer:
    """
    Initialize OpenTelemetry tracing.
    
    Returns:
        Configured tracer instance
    """
    if not TRACING_ENABLED:
        # Return no-op tracer
        return trace.get_tracer(__name__)
    
    # Create resource with service information
    resource = Resource(attributes={
        SERVICE_NAME: SERVICE_NAME_VALUE,
        SERVICE_VERSION: SERVICE_VERSION_VALUE,
        "deployment.environment": os.getenv("ENVIRONMENT", "production"),
        "service.instance.id": os.getenv("INSTANCE_ID", "unknown"),
    })
    
    # Create tracer provider
    provider = TracerProvider(resource=resource)
    
    # Configure exporter based on type
    if EXPORTER_TYPE == "jaeger" and JaegerExporter is not None:
        exporter = JaegerExporter(
            collector_endpoint=JAEGER_ENDPOINT,
        )
    elif EXPORTER_TYPE == "otlp" and OTLPSpanExporter is not None:
        exporter = OTLPSpanExporter(
            endpoint=OTLP_ENDPOINT,
            insecure=True,  # Use TLS in production
        )
    else:  # console
        exporter = ConsoleSpanExporter()
    
    # Console output is synchronous in local development; this avoids a worker
    # thread trying to write to a closed test/process stream. Remote exporters
    # use batching for production throughput.
    processor = SimpleSpanProcessor(exporter) if EXPORTER_TYPE == "console" else BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)
    
    # Set as global tracer provider
    trace.set_tracer_provider(provider)
    
    return trace.get_tracer(__name__)

# Global tracer instance
tracer = init_tracing()


def shutdown_tracing() -> None:
    """Flush and stop the batch exporter before process logging is closed."""
    provider = trace.get_tracer_provider()
    shutdown = getattr(provider, "shutdown", None)
    if callable(shutdown):
        shutdown()

# ============================================================================
# FASTAPI INSTRUMENTATION
# ============================================================================

def instrument_fastapi(app):
    """
    Automatically instrument FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    if TRACING_ENABLED:
        FastAPIInstrumentor.instrument_app(app)

# ============================================================================
# TRACE CONTEXT PROPAGATION
# ============================================================================

propagator = TraceContextTextMapPropagator()

def extract_trace_context(headers: Dict[str, str]) -> Any:
    """
    Extract trace context from HTTP headers.
    
    Args:
        headers: HTTP headers dictionary
        
    Returns:
        Trace context
    """
    return propagator.extract(headers)

def inject_trace_context(headers: Dict[str, str]) -> Dict[str, str]:
    """
    Inject trace context into HTTP headers.
    
    Args:
        headers: HTTP headers dictionary
        
    Returns:
        Headers with trace context
    """
    propagator.inject(headers)
    return headers

# ============================================================================
# CUSTOM SPANS
# ============================================================================

@contextmanager
def create_span(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL
):
    """
    Create a custom span.
    
    Usage:
        with create_span("llm_call", {"model": "gemini-2.0-flash"}):
            result = call_llm(prompt)
    
    Args:
        name: Span name
        attributes: Span attributes
        kind: Span kind
    """
    with tracer.start_as_current_span(name, kind=kind) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        try:
            yield span
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise

# ============================================================================
# LLM TRACING
# ============================================================================

def trace_llm_call(
    provider: str = "gemini",
    model: str = "gemini-2.0-flash",
    stage: str = "decide"
):
    """
    Decorator to trace LLM calls.
    
    Usage:
        @trace_llm_call(provider="gemini", model="gemini-2.0-flash", stage="decide")
        def call_gemini(prompt):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with create_span(
                f"llm.{stage}",
                attributes={
                    "llm.provider": provider,
                    "llm.model": model,
                    "llm.stage": stage,
                },
                kind=trace.SpanKind.CLIENT
            ) as span:
                result = func(*args, **kwargs)
                
                # Add result metadata if available
                if isinstance(result, dict):
                    if "tokens" in result:
                        span.set_attribute("llm.tokens.total", result["tokens"])
                    if "input_tokens" in result:
                        span.set_attribute("llm.tokens.input", result["input_tokens"])
                    if "output_tokens" in result:
                        span.set_attribute("llm.tokens.output", result["output_tokens"])
                
                return result
        return wrapper
    return decorator

# ============================================================================
# STT/TTS TRACING
# ============================================================================

def trace_stt_call(provider: str = "sarvam", language: str = "en"):
    """
    Decorator to trace speech-to-text calls.
    
    Usage:
        @trace_stt_call(provider="sarvam", language="en")
        def transcribe_audio(audio_data):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with create_span(
                "stt.transcribe",
                attributes={
                    "stt.provider": provider,
                    "stt.language": language,
                },
                kind=trace.SpanKind.CLIENT
            ) as span:
                result = func(*args, **kwargs)
                
                # Add result metadata
                if isinstance(result, dict):
                    if "duration" in result:
                        span.set_attribute("stt.audio.duration", result["duration"])
                    if "text" in result:
                        span.set_attribute("stt.text.length", len(result["text"]))
                
                return result
        return wrapper
    return decorator

def trace_tts_call(provider: str = "sarvam", voice: str = "meera", language: str = "en"):
    """
    Decorator to trace text-to-speech calls.
    
    Usage:
        @trace_tts_call(provider="sarvam", voice="meera", language="en")
        def synthesize_speech(text):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with create_span(
                "tts.synthesize",
                attributes={
                    "tts.provider": provider,
                    "tts.voice": voice,
                    "tts.language": language,
                },
                kind=trace.SpanKind.CLIENT
            ) as span:
                result = func(*args, **kwargs)
                
                # Add result metadata
                if isinstance(result, dict):
                    if "audio_length" in result:
                        span.set_attribute("tts.audio.length", result["audio_length"])
                    if "characters" in result:
                        span.set_attribute("tts.text.characters", result["characters"])
                
                return result
        return wrapper
    return decorator

# ============================================================================
# AGENT WORKFLOW TRACING
# ============================================================================

def trace_agent_node(node_name: str, workflow: str = "helpdesk"):
    """
    Decorator to trace agent workflow nodes.
    
    Usage:
        @trace_agent_node("triage_node", workflow="helpdesk")
        def triage(state):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with create_span(
                f"agent.node.{node_name}",
                attributes={
                    "agent.node": node_name,
                    "agent.workflow": workflow,
                },
                kind=trace.SpanKind.INTERNAL
            ) as span:
                result = func(*args, **kwargs)
                
                # Add state metadata if available
                if len(args) > 0 and hasattr(args[0], 'get'):
                    state = args[0]
                    if "next_step" in state:
                        span.set_attribute("agent.next_step", state["next_step"])
                
                return result
        return wrapper
    return decorator

# ============================================================================
# DATABASE TRACING
# ============================================================================

def trace_db_operation(operation: str, table: str):
    """
    Decorator to trace database operations.
    
    Usage:
        @trace_db_operation("select", "tickets")
        def get_ticket(ticket_id):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with create_span(
                f"db.{operation}",
                attributes={
                    "db.operation": operation,
                    "db.table": table,
                    "db.system": "postgresql",
                },
                kind=trace.SpanKind.CLIENT
            ) as span:
                result = func(*args, **kwargs)
                
                # Add result count if available
                if isinstance(result, list):
                    span.set_attribute("db.rows.count", len(result))
                
                return result
        return wrapper
    return decorator

# ============================================================================
# UTILITIES
# ============================================================================

def get_current_trace_id() -> Optional[str]:
    """
    Get current trace ID.
    
    Returns:
        Trace ID as hex string or None
    """
    span = trace.get_current_span()
    if span:
        ctx = span.get_span_context()
        if ctx.is_valid:
            return format(ctx.trace_id, '032x')
    return None

def get_current_span_id() -> Optional[str]:
    """
    Get current span ID.
    
    Returns:
        Span ID as hex string or None
    """
    span = trace.get_current_span()
    if span:
        ctx = span.get_span_context()
        if ctx.is_valid:
            return format(ctx.span_id, '016x')
    return None

def add_event(name: str, attributes: Optional[Dict[str, Any]] = None):
    """
    Add event to current span.
    
    Args:
        name: Event name
        attributes: Event attributes
    """
    span = trace.get_current_span()
    if span:
        span.add_event(name, attributes or {})

# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    import time
    
    print("OpenTelemetry Tracing Demo")
    print("=" * 80)
    
    # Demo: LLM call
    @trace_llm_call(provider="gemini", model="gemini-2.0-flash", stage="decide")
    def demo_llm_call():
        time.sleep(0.1)
        return {"tokens": 500, "input_tokens": 300, "output_tokens": 200}
    
    # Demo: STT call
    @trace_stt_call(provider="sarvam", language="en")
    def demo_stt_call():
        time.sleep(0.05)
        return {"duration": 3.5, "text": "Hello world"}
    
    # Demo: Agent node
    @trace_agent_node("triage", workflow="helpdesk")
    def demo_agent_node(state):
        time.sleep(0.02)
        return {"next_step": "gather"}
    
    # Execute demo
    with create_span("demo_workflow", {"user_id": "demo"}):
        print("\n1. Calling LLM...")
        demo_llm_call()
        
        print("2. Calling STT...")
        demo_stt_call()
        
        print("3. Executing agent node...")
        demo_agent_node({"input": "test"})
        
        trace_id = get_current_trace_id()
        print(f"\n✓ Trace ID: {trace_id}")
        print("✓ Spans exported to", EXPORTER_TYPE)
        print("\nView traces at:")
        if EXPORTER_TYPE == "jaeger":
            print("  http://localhost:16686")
        else:
            print("  Console output above")
