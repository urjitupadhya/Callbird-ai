"""Custom Prometheus metrics for Voive Agent monitoring.

Provides counters, histograms, and gauges for tracking:
- Call volumes and status
- Latency across pipeline stages
- Cost tracking per provider
- Active calls by tenant
- Integration with existing benchmarks
"""

from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, REGISTRY
from prometheus_client.core import CollectorRegistry
from typing import Optional, Dict, Any
import time
from functools import wraps

# Create custom registry for isolation
custom_registry = CollectorRegistry()

# ============================================================================
# CALL METRICS
# ============================================================================

voive_calls_total = Counter(
    'voive_calls_total',
    'Total number of voice calls processed',
    ['tenant', 'status', 'language'],
    registry=custom_registry
)

voive_call_duration_seconds = Histogram(
    'voive_call_duration_seconds',
    'End-to-end call duration in seconds',
    ['tenant', 'language'],
    buckets=(0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, float('inf')),
    registry=custom_registry
)

voive_active_calls = Gauge(
    'voive_active_calls',
    'Number of currently active calls',
    ['tenant'],
    registry=custom_registry
)

# ============================================================================
# LATENCY METRICS
# ============================================================================

voive_llm_latency_seconds = Histogram(
    'voive_llm_latency_seconds',
    'LLM inference latency in seconds',
    ['provider', 'model', 'stage'],
    buckets=(0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, float('inf')),
    registry=custom_registry
)

voive_stt_latency_seconds = Histogram(
    'voive_stt_latency_seconds',
    'Speech-to-text latency in seconds',
    ['provider', 'language'],
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 5.0, float('inf')),
    registry=custom_registry
)

voive_tts_latency_seconds = Histogram(
    'voive_tts_latency_seconds',
    'Text-to-speech latency in seconds',
    ['provider', 'voice', 'language'],
    buckets=(0.05, 0.1, 0.2, 0.4, 0.8, 1.5, 3.0, 5.0, float('inf')),
    registry=custom_registry
)

voive_pipeline_stage_duration_seconds = Histogram(
    'voive_pipeline_stage_duration_seconds',
    'Duration of individual pipeline stages',
    ['stage', 'tenant'],
    buckets=(0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, float('inf')),
    registry=custom_registry
)

# ============================================================================
# COST METRICS
# ============================================================================

voive_cost_total = Counter(
    'voive_cost_total',
    'Total cost in USD',
    ['provider', 'service', 'tenant'],
    registry=custom_registry
)

voive_token_usage_total = Counter(
    'voive_token_usage_total',
    'Total tokens used',
    ['provider', 'model', 'direction', 'tenant'],
    registry=custom_registry
)

voive_audio_seconds_total = Counter(
    'voive_audio_seconds_total',
    'Total audio seconds processed',
    ['service', 'provider', 'tenant'],
    registry=custom_registry
)

# ============================================================================
# SYSTEM HEALTH METRICS
# ============================================================================

voive_errors_total = Counter(
    'voive_errors_total',
    'Total errors by type',
    ['error_type', 'severity', 'component'],
    registry=custom_registry
)

voive_quota_usage = Gauge(
    'voive_quota_usage',
    'Current quota usage for tenant',
    ['tenant', 'quota_type'],
    registry=custom_registry
)

voive_system_info = Info(
    'voive_system',
    'System information',
    registry=custom_registry
)

# Set system info
voive_system_info.info({
    'version': '0.2.0',
    'service': 'voive-agent',
    'environment': 'production'
})

# ============================================================================
# AGENT WORKFLOW METRICS
# ============================================================================

voive_agent_node_duration_seconds = Histogram(
    'voive_agent_node_duration_seconds',
    'Duration of agent workflow nodes',
    ['node_name', 'workflow', 'tenant'],
    buckets=(0.01, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, float('inf')),
    registry=custom_registry
)

voive_agent_node_executions_total = Counter(
    'voive_agent_node_executions_total',
    'Total executions of agent nodes',
    ['node_name', 'workflow', 'status', 'tenant'],
    registry=custom_registry
)

voive_approval_requests_total = Counter(
    'voive_approval_requests_total',
    'Total approval requests',
    ['tenant', 'decision', 'policy_type'],
    registry=custom_registry
)

# ============================================================================
# INTEGRATION WITH BENCHMARKS
# ============================================================================

class MetricsIntegration:
    """Integration layer between benchmarks and Prometheus metrics."""
    
    @staticmethod
    def record_from_benchmark(tracker: Any, tenant: str = "default"):
        """
        Record metrics from PerformanceTracker.
        
        Args:
            tracker: PerformanceTracker instance from core.benchmarks
            tenant: Tenant identifier
        """
        # Get summary
        summary = tracker.summary()
        latency = summary['latency']
        cost = summary['cost']
        
        # Record call metrics
        status = "success" if summary['verdict'] == "✅ PASS" else "failed"
        language = tracker.latency.language
        
        voive_calls_total.labels(
            tenant=tenant,
            status=status,
            language=language
        ).inc()
        
        # Record total duration
        duration_seconds = latency['total_ms'] / 1000.0
        voive_call_duration_seconds.labels(
            tenant=tenant,
            language=language
        ).observe(duration_seconds)
        
        # Record stage durations
        for stage, duration_ms in latency['stages'].items():
            if duration_ms > 0:
                voive_pipeline_stage_duration_seconds.labels(
                    stage=stage,
                    tenant=tenant
                ).observe(duration_ms / 1000.0)
        
        # Record cost
        breakdown = cost['breakdown']
        for service, cost_usd in breakdown.items():
            if cost_usd > 0:
                provider = tracker.cost.provider
                voive_cost_total.labels(
                    provider=provider,
                    service=service,
                    tenant=tenant
                ).inc(cost_usd)
        
        # Record token usage
        if tracker.cost.input_tokens > 0:
            voive_token_usage_total.labels(
                provider=tracker.cost.provider,
                model="gemini-2.0-flash",
                direction="input",
                tenant=tenant
            ).inc(tracker.cost.input_tokens)
        
        if tracker.cost.output_tokens > 0:
            voive_token_usage_total.labels(
                provider=tracker.cost.provider,
                model="gemini-2.0-flash",
                direction="output",
                tenant=tenant
            ).inc(tracker.cost.output_tokens)
        
        # Record audio seconds
        if tracker.cost.audio_seconds > 0:
            voive_audio_seconds_total.labels(
                service="stt",
                provider="sarvam",
                tenant=tenant
            ).inc(tracker.cost.audio_seconds)
    
    @staticmethod
    def track_active_call(tenant: str, delta: int = 1):
        """
        Track active call count changes.
        
        Args:
            tenant: Tenant identifier
            delta: Change in active calls (+1 for start, -1 for end)
        """
        if delta > 0:
            voive_active_calls.labels(tenant=tenant).inc(delta)
        else:
            voive_active_calls.labels(tenant=tenant).dec(abs(delta))
    
    @staticmethod
    def record_llm_call(
        duration_seconds: float,
        provider: str = "gemini",
        model: str = "gemini-2.0-flash",
        stage: str = "decide"
    ):
        """Record LLM call latency."""
        voive_llm_latency_seconds.labels(
            provider=provider,
            model=model,
            stage=stage
        ).observe(duration_seconds)
    
    @staticmethod
    def record_stt_call(
        duration_seconds: float,
        provider: str = "sarvam",
        language: str = "en"
    ):
        """Record STT call latency."""
        voive_stt_latency_seconds.labels(
            provider=provider,
            language=language
        ).observe(duration_seconds)
    
    @staticmethod
    def record_tts_call(
        duration_seconds: float,
        provider: str = "sarvam",
        voice: str = "meera",
        language: str = "en"
    ):
        """Record TTS call latency."""
        voive_tts_latency_seconds.labels(
            provider=provider,
            voice=voice,
            language=language
        ).observe(duration_seconds)
    
    @staticmethod
    def record_error(
        error_type: str,
        severity: str = "error",
        component: str = "api"
    ):
        """Record error occurrence."""
        voive_errors_total.labels(
            error_type=error_type,
            severity=severity,
            component=component
        ).inc()
    
    @staticmethod
    def update_quota_usage(
        tenant: str,
        quota_type: str,
        usage: float
    ):
        """Update quota usage gauge."""
        voive_quota_usage.labels(
            tenant=tenant,
            quota_type=quota_type
        ).set(usage)

# ============================================================================
# DECORATORS FOR EASY INSTRUMENTATION
# ============================================================================

def track_latency(metric: Histogram, labels: Optional[Dict[str, str]] = None):
    """
    Decorator to automatically track function latency.
    
    Usage:
        @track_latency(voive_llm_latency_seconds, {"provider": "gemini", "model": "flash", "stage": "decide"})
        def call_llm(prompt):
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start
                if labels:
                    metric.labels(**labels).observe(duration)
                else:
                    metric.observe(duration)
        return wrapper
    return decorator

def count_calls(metric: Counter, labels: Optional[Dict[str, str]] = None, increment: float = 1.0):
    """
    Decorator to count function calls.
    
    Usage:
        @count_calls(voive_calls_total, {"tenant": "default", "status": "success", "language": "en"})
        def process_call():
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            if labels:
                metric.labels(**labels).inc(increment)
            else:
                metric.inc(increment)
            return result
        return wrapper
    return decorator

# ============================================================================
# METRICS EXPORT
# ============================================================================

def get_metrics() -> bytes:
    """
    Get metrics in Prometheus format.
    
    Returns:
        Metrics encoded as bytes
    """
    return generate_latest(custom_registry)

def get_metrics_text() -> str:
    """
    Get metrics as text string.
    
    Returns:
        Metrics as string
    """
    return get_metrics().decode('utf-8')

# ============================================================================
# TESTING UTILITIES
# ============================================================================

def reset_metrics():
    """Reset all metrics (for testing only)."""
    # Note: Prometheus client doesn't support resetting metrics easily
    # This is mainly for documentation
    pass

if __name__ == "__main__":
    # Demo usage
    from core.benchmarks import PerformanceTracker
    
    print("Voive Agent Prometheus Metrics")
    print("=" * 80)
    
    # Create sample tracker
    tracker = PerformanceTracker(ticket_id="TEST-001")
    tracker.latency.speech_to_text = 250
    tracker.latency.decide = 180
    tracker.latency.text_to_speech = 350
    tracker.cost.llm_cost = 0.00002
    tracker.cost.stt_cost = 0.0002
    tracker.cost.tts_cost = 0.0001
    tracker.cost.input_tokens = 500
    tracker.cost.output_tokens = 200
    tracker.cost.audio_seconds = 3.5
    
    # Record metrics
    MetricsIntegration.record_from_benchmark(tracker, tenant="demo")
    MetricsIntegration.track_active_call("demo", delta=1)
    
    # Export metrics
    print("\nSample Prometheus Metrics:")
    print("-" * 80)
    print(get_metrics_text()[:2000])  # First 2000 chars
    print("\n... (truncated)")
