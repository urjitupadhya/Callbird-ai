"""Tests for monitoring stack components.

Tests:
- Prometheus metrics collection
- OpenTelemetry tracing
- Structured logging
- Alert rules
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import time
import json
import logging
from io import StringIO

# Import monitoring components
from core.metrics import (
    MetricsIntegration,
    voive_calls_total,
    voive_call_duration_seconds,
    voive_active_calls,
    voive_cost_total,
    get_metrics_text,
)
from core.tracing import (
    create_span,
    trace_llm_call,
    trace_stt_call,
    trace_tts_call,
    trace_agent_node,
    get_current_trace_id,
)
from core.logging import (
    configure_logging,
    get_logger,
    redact_secrets,
    audit_logger,
)
from core.benchmarks import PerformanceTracker


class TestMetrics:
    """Test Prometheus metrics collection."""
    
    def test_metrics_integration_with_benchmark(self):
        """Test metrics are recorded from PerformanceTracker."""
        # Create tracker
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
        initial_metrics = get_metrics_text()
        MetricsIntegration.record_from_benchmark(tracker, tenant="test")
        updated_metrics = get_metrics_text()
        
        # Verify metrics were recorded
        assert "voive_calls_total" in updated_metrics
        assert "voive_call_duration_seconds" in updated_metrics
        assert len(updated_metrics) > len(initial_metrics)
        
        print("✓ Metrics integration test passed")
    
    def test_active_calls_tracking(self):
        """Test active call gauge tracking."""
        # Start call
        MetricsIntegration.track_active_call("test_tenant", delta=1)
        metrics = get_metrics_text()
        assert "voive_active_calls" in metrics
        
        # End call
        MetricsIntegration.track_active_call("test_tenant", delta=-1)
        
        print("✓ Active calls tracking test passed")
    
    def test_llm_latency_recording(self):
        """Test LLM latency metric recording."""
        MetricsIntegration.record_llm_call(
            duration_seconds=0.18,
            provider="gemini",
            model="gemini-2.0-flash",
            stage="decide"
        )
        
        metrics = get_metrics_text()
        assert "voive_llm_latency_seconds" in metrics
        
        print("✓ LLM latency recording test passed")
    
    def test_stt_latency_recording(self):
        """Test STT latency metric recording."""
        MetricsIntegration.record_stt_call(
            duration_seconds=0.25,
            provider="sarvam",
            language="en"
        )
        
        metrics = get_metrics_text()
        assert "voive_stt_latency_seconds" in metrics
        
        print("✓ STT latency recording test passed")
    
    def test_tts_latency_recording(self):
        """Test TTS latency metric recording."""
        MetricsIntegration.record_tts_call(
            duration_seconds=0.35,
            provider="sarvam",
            voice="meera",
            language="en"
        )
        
        metrics = get_metrics_text()
        assert "voive_tts_latency_seconds" in metrics
        
        print("✓ TTS latency recording test passed")
    
    def test_error_recording(self):
        """Test error metric recording."""
        MetricsIntegration.record_error(
            error_type="timeout",
            severity="error",
            component="api"
        )
        
        metrics = get_metrics_text()
        assert "voive_errors_total" in metrics
        
        print("✓ Error recording test passed")
    
    def test_quota_usage_update(self):
        """Test quota usage gauge update."""
        MetricsIntegration.update_quota_usage(
            tenant="test_tenant",
            quota_type="calls_monthly",
            usage=850
        )
        
        metrics = get_metrics_text()
        assert "voive_quota_usage" in metrics
        
        print("✓ Quota usage update test passed")
    
    def test_metrics_performance(self):
        """Test that metrics collection has low overhead (<1ms)."""
        tracker = PerformanceTracker(ticket_id="PERF-001")
        tracker.latency.decide = 100
        tracker.cost.llm_cost = 0.00001
        
        start = time.time()
        for _ in range(100):
            MetricsIntegration.record_from_benchmark(tracker, tenant="perf")
        duration = time.time() - start
        
        avg_duration_ms = (duration / 100) * 1000
        assert avg_duration_ms < 1.0, f"Metrics overhead too high: {avg_duration_ms}ms"
        
        print(f"✓ Metrics performance test passed ({avg_duration_ms:.3f}ms avg)")


class TestTracing:
    """Test OpenTelemetry tracing."""
    
    def test_create_span(self):
        """Test basic span creation."""
        with create_span("test_operation", {"test": "value"}):
            time.sleep(0.01)
        
        # Span should complete without errors
        print("✓ Span creation test passed")
    
    def test_trace_id_generation(self):
        """Test trace ID is generated and accessible."""
        with create_span("test_trace_id"):
            trace_id = get_current_trace_id()
            # Trace ID should be hex string or None (if tracing disabled)
            if trace_id:
                assert len(trace_id) == 32
                assert all(c in '0123456789abcdef' for c in trace_id)
        
        print("✓ Trace ID generation test passed")
    
    def test_llm_tracing_decorator(self):
        """Test LLM call tracing decorator."""
        @trace_llm_call(provider="gemini", model="gemini-2.0-flash", stage="decide")
        def mock_llm_call():
            time.sleep(0.01)
            return {"tokens": 500}
        
        result = mock_llm_call()
        assert result["tokens"] == 500
        
        print("✓ LLM tracing decorator test passed")
    
    def test_stt_tracing_decorator(self):
        """Test STT tracing decorator."""
        @trace_stt_call(provider="sarvam", language="en")
        def mock_stt_call():
            time.sleep(0.01)
            return {"duration": 3.5, "text": "Hello"}
        
        result = mock_stt_call()
        assert result["text"] == "Hello"
        
        print("✓ STT tracing decorator test passed")
    
    def test_tts_tracing_decorator(self):
        """Test TTS tracing decorator."""
        @trace_tts_call(provider="sarvam", voice="meera", language="en")
        def mock_tts_call():
            time.sleep(0.01)
            return {"audio_length": 4096, "characters": 100}
        
        result = mock_tts_call()
        assert result["characters"] == 100
        
        print("✓ TTS tracing decorator test passed")
    
    def test_agent_node_tracing(self):
        """Test agent node tracing decorator."""
        @trace_agent_node("triage_node", workflow="helpdesk")
        def mock_agent_node(state):
            time.sleep(0.01)
            return {"next_step": "gather"}
        
        result = mock_agent_node({"input": "test"})
        assert result["next_step"] == "gather"
        
        print("✓ Agent node tracing test passed")
    
    def test_nested_spans(self):
        """Test nested span creation."""
        with create_span("outer_span"):
            time.sleep(0.01)
            with create_span("inner_span"):
                time.sleep(0.01)
        
        print("✓ Nested spans test passed")


class TestLogging:
    """Test structured JSON logging."""
    
    def test_logger_creation(self):
        """Test contextual logger creation."""
        logger = get_logger(
            "test.module",
            tenant_id="test_tenant",
            call_id="CALL-001"
        )
        
        assert logger is not None
        assert logger.context["tenant_id"] == "test_tenant"
        assert logger.context["call_id"] == "CALL-001"
        
        print("✓ Logger creation test passed")
    
    def test_log_levels(self):
        """Test all log levels work."""
        logger = get_logger("test.levels")
        
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")
        
        print("✓ Log levels test passed")
    
    def test_secret_redaction(self):
        """Test that secrets are redacted from logs."""
        test_cases = [
            ("api_key=sk_test_123456", "***REDACTED***"),
            ("token=eyJhbGciOiJIUzI1NiIs", "***REDACTED***"),
            ("password=secret123", "***REDACTED***"),
            ("Authorization: Bearer abc123", "***REDACTED***"),
        ]
        
        for input_text, expected_redacted in test_cases:
            redacted = redact_secrets(input_text)
            assert expected_redacted in redacted
            assert "sk_test_123456" not in redacted or "sk_test_123456" == "***REDACTED***"
        
        print("✓ Secret redaction test passed")
    
    def test_json_format(self):
        """Test that logs are in JSON format."""
        # Capture log output
        stream = StringIO()
        handler = logging.StreamHandler(stream)
        
        from core.logging import VoiveJSONFormatter
        formatter = VoiveJSONFormatter()
        handler.setFormatter(formatter)
        
        logger = logging.getLogger("test.json")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        
        logger.info("Test message", extra={"tenant_id": "test"})
        
        output = stream.getvalue()
        if output:
            # Try to parse as JSON
            log_entry = json.loads(output.strip())
            assert "message" in log_entry
            assert "timestamp" in log_entry
            assert "level" in log_entry
        
        print("✓ JSON format test passed")
    
    def test_context_propagation(self):
        """Test that context is propagated in logs."""
        logger = get_logger(
            "test.context",
            tenant_id="tenant1",
            call_id="CALL-001"
        )
        
        # Create child logger with additional context
        child_logger = logger.with_context(user_id="user123")
        
        assert child_logger.context["tenant_id"] == "tenant1"
        assert child_logger.context["call_id"] == "CALL-001"
        assert child_logger.context["user_id"] == "user123"
        
        print("✓ Context propagation test passed")
    
    def test_audit_logging(self):
        """Test audit logger."""
        audit_logger.log_event(
            event_type="policy_check",
            actor="system",
            action="check",
            resource="policy:refund",
            result="approved",
            tenant_id="test_tenant",
            ticket_id="TICK-001"
        )
        
        print("✓ Audit logging test passed")


class TestAlertRules:
    """Test alert rule validation."""
    
    def test_alert_rules_exist(self):
        """Test that alert rules file exists and is valid YAML."""
        import yaml
        import os
        
        alerts_path = "/Users/urjitupadhyay/Desktop/Voive agent/monitoring/alerts.yml"
        assert os.path.exists(alerts_path), "Alert rules file missing"
        
        with open(alerts_path) as f:
            alerts = yaml.safe_load(f)
        
        assert "groups" in alerts
        assert len(alerts["groups"]) > 0
        
        # Check that key alerts exist
        alert_names = []
        for group in alerts["groups"]:
            for rule in group.get("rules", []):
                if "alert" in rule:
                    alert_names.append(rule["alert"])
        
        expected_alerts = [
            "HighLatencyP95",
            "HighErrorRate",
            "DailyCostExceeded",
            "ServiceDown",
            "TenantQuotaExceeded"
        ]
        
        for expected in expected_alerts:
            assert expected in alert_names, f"Missing alert: {expected}"
        
        print(f"✓ Alert rules test passed ({len(alert_names)} alerts defined)")


class TestIntegration:
    """Integration tests combining multiple components."""
    
    def test_end_to_end_monitoring(self):
        """Test complete monitoring flow."""
        # Create logger
        logger = get_logger("test.integration", tenant_id="test", call_id="INT-001")
        logger.info("Starting test call")
        
        # Track active call
        MetricsIntegration.track_active_call("test", delta=1)
        
        # Create span for operation
        with create_span("test_call", {"tenant": "test"}):
            # Simulate LLM call
            with create_span("llm_call"):
                time.sleep(0.01)
                MetricsIntegration.record_llm_call(0.01, "gemini", "gemini-2.0-flash", "decide")
            
            # Simulate STT call
            with create_span("stt_call"):
                time.sleep(0.01)
                MetricsIntegration.record_stt_call(0.01, "sarvam", "en")
            
            # Simulate TTS call
            with create_span("tts_call"):
                time.sleep(0.01)
                MetricsIntegration.record_tts_call(0.01, "sarvam", "meera", "en")
        
        # Create benchmark and record
        tracker = PerformanceTracker(ticket_id="INT-001")
        tracker.latency.speech_to_text = 10
        tracker.latency.decide = 10
        tracker.latency.text_to_speech = 10
        tracker.cost.llm_cost = 0.00001
        MetricsIntegration.record_from_benchmark(tracker, tenant="test")
        
        # Track call end
        MetricsIntegration.track_active_call("test", delta=-1)
        
        logger.info("Test call completed")
        
        # Verify metrics were collected
        metrics = get_metrics_text()
        assert "voive_calls_total" in metrics
        assert "voive_llm_latency_seconds" in metrics
        
        print("✓ End-to-end monitoring test passed")


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*80)
    print("MONITORING STACK TESTS")
    print("="*80 + "\n")
    
    test_classes = [
        TestMetrics,
        TestTracing,
        TestLogging,
        TestAlertRules,
        TestIntegration,
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for test_class in test_classes:
        print(f"\n{test_class.__name__}")
        print("-" * 40)
        
        instance = test_class()
        test_methods = [m for m in dir(instance) if m.startswith("test_")]
        
        for method_name in test_methods:
            total_tests += 1
            try:
                method = getattr(instance, method_name)
                method()
                passed_tests += 1
            except Exception as e:
                print(f"✗ {method_name} failed: {e}")
    
    print("\n" + "="*80)
    print(f"RESULTS: {passed_tests}/{total_tests} tests passed")
    print("="*80 + "\n")
    
    return passed_tests == total_tests


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
