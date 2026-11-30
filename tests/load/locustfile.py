"""Locust load testing script for Voice Agent system.

Simulates production load with:
- 100+ concurrent users
- Voice calls, API requests, WebSocket connections
- Measures: latency (p50, p95, p99), success rate, errors
- Ramp-up: 10 users/second to 100 users
- Duration: 5 minutes
"""

from locust import HttpUser, task, between, events
import json
import time
import random
from typing import Dict, Any
import asyncio
import websockets


# =============================================================================
# Configuration
# =============================================================================

class LoadTestConfig:
    """Load test configuration."""
    # Target SLAs
    MAX_LATENCY_P95_MS = 2000  # 2 seconds
    MAX_COST_PER_CALL_USD = 0.10
    MIN_SUCCESS_RATE = 0.99  # 99%
    
    # Load parameters
    TARGET_CONCURRENT_USERS = 100
    RAMP_UP_RATE = 10  # users per second
    TEST_DURATION_SECONDS = 300  # 5 minutes
    
    # API endpoints
    BASE_URL = "http://localhost:8000"
    WS_URL = "ws://localhost:8000"


# =============================================================================
# Test Data
# =============================================================================

SAMPLE_QUERIES = [
    "What is the tire pressure for my car?",
    "Please reschedule my appointment to Friday",
    "What are the warranty terms?",
    "How do I check my oil level?",
    "मेरे टायर का दबाव क्या होना चाहिए?",  # Hindi
    "Meri appointment kab hai?",  # Hinglish
]

SAMPLE_VOICES = ["kavya", "Aditi", "en-IN-Standard-A", "hi-IN-Wavenet-A"]

SAMPLE_LANGUAGES = ["en-IN", "hi-IN", "hi-Latn"]


# =============================================================================
# Custom Metrics
# =============================================================================

class MetricsCollector:
    """Collect custom metrics during load test."""
    
    def __init__(self):
        self.latencies = []
        self.costs = []
        self.errors = []
        self.success_count = 0
        self.failure_count = 0
    
    def record_request(self, latency_ms: float, cost_usd: float, success: bool):
        """Record request metrics."""
        self.latencies.append(latency_ms)
        self.costs.append(cost_usd)
        
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1
    
    def get_percentile(self, percentile: float) -> float:
        """Calculate latency percentile."""
        if not self.latencies:
            return 0.0
        sorted_latencies = sorted(self.latencies)
        index = int(len(sorted_latencies) * percentile)
        return sorted_latencies[index]
    
    def get_success_rate(self) -> float:
        """Calculate success rate."""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.0
        return self.success_count / total
    
    def get_average_cost(self) -> float:
        """Calculate average cost per call."""
        if not self.costs:
            return 0.0
        return sum(self.costs) / len(self.costs)
    
    def get_report(self) -> Dict[str, Any]:
        """Generate metrics report."""
        return {
            "total_requests": self.success_count + self.failure_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": self.get_success_rate(),
            "latency_p50_ms": self.get_percentile(0.50),
            "latency_p95_ms": self.get_percentile(0.95),
            "latency_p99_ms": self.get_percentile(0.99),
            "average_cost_usd": self.get_average_cost(),
        }


# Global metrics collector
metrics = MetricsCollector()


# =============================================================================
# Load Test Users
# =============================================================================

class VoiceAgentUser(HttpUser):
    """Simulated user for voice agent system."""
    
    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks
    host = LoadTestConfig.BASE_URL
    
    def on_start(self):
        """Initialize user session."""
        self.tenant_id = f"tenant_{random.randint(1000, 9999)}"
        self.user_id = f"user_{random.randint(1000, 9999)}"
        self.session_id = None
    
    @task(5)
    def health_check(self):
        """Test health check endpoint."""
        start_time = time.time()
        
        with self.client.get(
            "/api/v1/health",
            catch_response=True,
            name="health_check"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy":
                    metrics.record_request(latency_ms, 0.0, True)
                    response.success()
                else:
                    metrics.record_request(latency_ms, 0.0, False)
                    response.failure("Unhealthy status")
            else:
                metrics.record_request(latency_ms, 0.0, False)
                response.failure(f"Status code: {response.status_code}")
    
    @task(10)
    def voice_call_simulation(self):
        """Simulate complete voice call with STT -> Agent -> TTS."""
        start_time = time.time()
        
        # Simulate voice call
        query = random.choice(SAMPLE_QUERIES)
        voice = random.choice(SAMPLE_VOICES)
        language = random.choice(SAMPLE_LANGUAGES)
        
        payload = {
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "query": query,
            "voice": voice,
            "language": language,
            "audio_data": "base64_encoded_audio_placeholder"
        }
        
        with self.client.post(
            "/api/v1/voice/process",
            json=payload,
            catch_response=True,
            name="voice_call"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                cost = data.get("cost_usd", 0.05)
                
                # Check SLAs
                if latency_ms > LoadTestConfig.MAX_LATENCY_P95_MS:
                    metrics.record_request(latency_ms, cost, False)
                    response.failure(f"Latency {latency_ms}ms exceeds SLA")
                elif cost > LoadTestConfig.MAX_COST_PER_CALL_USD:
                    metrics.record_request(latency_ms, cost, False)
                    response.failure(f"Cost ${cost} exceeds SLA")
                else:
                    metrics.record_request(latency_ms, cost, True)
                    response.success()
            else:
                metrics.record_request(latency_ms, 0.0, False)
                response.failure(f"Status code: {response.status_code}")
    
    @task(3)
    def create_ticket(self):
        """Test ticket creation API."""
        start_time = time.time()
        
        query = random.choice(SAMPLE_QUERIES)
        payload = {
            "input_text": query,
            "tenant_id": self.tenant_id,
            "language": random.choice(SAMPLE_LANGUAGES)
        }
        
        with self.client.post(
            "/api/v1/tickets",
            json=payload,
            catch_response=True,
            name="create_ticket"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                metrics.record_request(latency_ms, 0.02, True)
                response.success()
            else:
                metrics.record_request(latency_ms, 0.0, False)
                response.failure(f"Status code: {response.status_code}")
    
    @task(2)
    def get_usage_stats(self):
        """Test usage statistics API."""
        start_time = time.time()
        
        with self.client.get(
            f"/api/v1/usage/{self.tenant_id}",
            catch_response=True,
            name="get_usage"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                metrics.record_request(latency_ms, 0.0, True)
                response.success()
            else:
                metrics.record_request(latency_ms, 0.0, False)
                response.failure(f"Status code: {response.status_code}")
    
    @task(1)
    def websocket_connection(self):
        """Test WebSocket connection for real-time voice."""
        # Note: Locust doesn't natively support WebSockets well
        # This is a simplified simulation
        start_time = time.time()
        
        try:
            # Simulate WebSocket handshake
            response = self.client.get(
                f"/ws/voice/{self.tenant_id}",
                catch_response=True,
                name="websocket_connect"
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            # In real scenario, we'd upgrade to WebSocket
            # For load test, we just measure the endpoint
            if response.status_code in [101, 200]:
                metrics.record_request(latency_ms, 0.0, True)
            else:
                metrics.record_request(latency_ms, 0.0, False)
                
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            metrics.record_request(latency_ms, 0.0, False)


class AggressiveUser(HttpUser):
    """Aggressive user with shorter wait times for stress testing."""
    
    wait_time = between(0.1, 0.5)
    host = LoadTestConfig.BASE_URL
    
    def on_start(self):
        """Initialize aggressive user session."""
        self.tenant_id = f"aggressive_tenant_{random.randint(1000, 9999)}"
    
    @task
    def rapid_voice_calls(self):
        """Rapidly fire voice call requests."""
        start_time = time.time()
        
        payload = {
            "tenant_id": self.tenant_id,
            "query": random.choice(SAMPLE_QUERIES),
            "voice": random.choice(SAMPLE_VOICES),
            "language": random.choice(SAMPLE_LANGUAGES)
        }
        
        with self.client.post(
            "/api/v1/voice/process",
            json=payload,
            catch_response=True,
            name="rapid_voice_call"
        ) as response:
            latency_ms = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                metrics.record_request(latency_ms, 0.05, True)
                response.success()
            else:
                metrics.record_request(latency_ms, 0.0, False)
                response.failure(f"Status code: {response.status_code}")


# =============================================================================
# Event Handlers
# =============================================================================

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when load test starts."""
    print("\n" + "="*80)
    print("🚀 Starting Voice Agent Load Test")
    print("="*80)
    print(f"Target: {LoadTestConfig.TARGET_CONCURRENT_USERS} concurrent users")
    print(f"Duration: {LoadTestConfig.TEST_DURATION_SECONDS} seconds")
    print(f"SLA Targets:")
    print(f"  - Latency P95: <{LoadTestConfig.MAX_LATENCY_P95_MS}ms")
    print(f"  - Cost per call: <${LoadTestConfig.MAX_COST_PER_CALL_USD}")
    print(f"  - Success rate: >{LoadTestConfig.MIN_SUCCESS_RATE*100}%")
    print("="*80 + "\n")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when load test stops - generate report."""
    print("\n" + "="*80)
    print("📊 Load Test Results")
    print("="*80)
    
    report = metrics.get_report()
    
    print(f"\n📈 Request Statistics:")
    print(f"  Total Requests: {report['total_requests']}")
    print(f"  Successful: {report['success_count']}")
    print(f"  Failed: {report['failure_count']}")
    print(f"  Success Rate: {report['success_rate']*100:.2f}%")
    
    print(f"\n⏱️  Latency Percentiles:")
    print(f"  P50: {report['latency_p50_ms']:.2f}ms")
    print(f"  P95: {report['latency_p95_ms']:.2f}ms")
    print(f"  P99: {report['latency_p99_ms']:.2f}ms")
    
    print(f"\n💰 Cost Analysis:")
    print(f"  Average Cost per Call: ${report['average_cost_usd']:.4f}")
    
    # Check SLAs
    print(f"\n✅ SLA Compliance:")
    sla_passed = True
    
    if report['latency_p95_ms'] <= LoadTestConfig.MAX_LATENCY_P95_MS:
        print(f"  ✓ Latency P95: {report['latency_p95_ms']:.2f}ms <= {LoadTestConfig.MAX_LATENCY_P95_MS}ms")
    else:
        print(f"  ✗ Latency P95: {report['latency_p95_ms']:.2f}ms > {LoadTestConfig.MAX_LATENCY_P95_MS}ms")
        sla_passed = False
    
    if report['average_cost_usd'] <= LoadTestConfig.MAX_COST_PER_CALL_USD:
        print(f"  ✓ Cost per Call: ${report['average_cost_usd']:.4f} <= ${LoadTestConfig.MAX_COST_PER_CALL_USD}")
    else:
        print(f"  ✗ Cost per Call: ${report['average_cost_usd']:.4f} > ${LoadTestConfig.MAX_COST_PER_CALL_USD}")
        sla_passed = False
    
    if report['success_rate'] >= LoadTestConfig.MIN_SUCCESS_RATE:
        print(f"  ✓ Success Rate: {report['success_rate']*100:.2f}% >= {LoadTestConfig.MIN_SUCCESS_RATE*100}%")
    else:
        print(f"  ✗ Success Rate: {report['success_rate']*100:.2f}% < {LoadTestConfig.MIN_SUCCESS_RATE*100}%")
        sla_passed = False
    
    print("\n" + "="*80)
    if sla_passed:
        print("✅ All SLAs PASSED")
    else:
        print("❌ Some SLAs FAILED")
    print("="*80 + "\n")
    
    # Save report to file
    with open("/Users/urjitupadhyay/Desktop/Voive agent/load_test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("📄 Report saved to: load_test_report.json\n")


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import os
    os.system(f"""
        locust -f {__file__} \\
            --users {LoadTestConfig.TARGET_CONCURRENT_USERS} \\
            --spawn-rate {LoadTestConfig.RAMP_UP_RATE} \\
            --run-time {LoadTestConfig.TEST_DURATION_SECONDS}s \\
            --host {LoadTestConfig.BASE_URL} \\
            --html load_test_report.html
    """)
