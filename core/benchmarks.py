"""Real-time performance benchmarking and cost tracking for voice AI agents.

Inspired by MindBloom AI's latency budget approach with enhancements for
production monitoring, cost control, and multi-metric tracking.
"""

import time
import statistics
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class LatencyBenchmark:
    """Track latency for each stage of the voice pipeline."""
    
    # Stage timings (ms)
    audio_buffering: float = 0.0
    speech_to_text: float = 0.0
    triage: float = 0.0
    gather: float = 0.0
    decide: float = 0.0
    policy_check: float = 0.0
    approval: float = 0.0
    act: float = 0.0
    reply: float = 0.0
    text_to_speech: float = 0.0
    audio_streaming: float = 0.0
    
    # Metadata
    timestamp: datetime = field(default_factory=datetime.now)
    ticket_id: Optional[str] = None
    language: str = "en"
    
    def total(self) -> float:
        """Calculate total end-to-end latency."""
        return (
            self.audio_buffering +
            self.speech_to_text +
            self.triage +
            self.gather +
            self.decide +
            self.policy_check +
            self.approval +
            self.act +
            self.reply +
            self.text_to_speech +
            self.audio_streaming
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary."""
        return {
            "total_ms": self.total(),
            "stages": {
                "audio_buffering": self.audio_buffering,
                "speech_to_text": self.speech_to_text,
                "triage": self.triage,
                "gather": self.gather,
                "decide": self.decide,
                "policy_check": self.policy_check,
                "approval": self.approval,
                "act": self.act,
                "reply": self.reply,
                "text_to_speech": self.text_to_speech,
                "audio_streaming": self.audio_streaming,
            },
            "metadata": {
                "timestamp": self.timestamp.isoformat(),
                "ticket_id": self.ticket_id,
                "language": self.language,
            }
        }
    
    def check_targets(self) -> Dict[str, bool]:
        """Verify against performance targets."""
        total = self.total()
        
        return {
            "under_2s": total < 2000,  # Primary target
            "under_1_5s": total < 1500,  # Stretch goal
            "llm_under_500ms": (self.triage + self.decide) < 500,
            "stt_under_300ms": self.speech_to_text < 300,
            "tts_under_400ms": self.text_to_speech < 400,
        }


@dataclass
class CostBenchmark:
    """Track cost breakdown per ticket."""
    
    # API costs (USD)
    stt_cost: float = 0.0
    llm_cost: float = 0.0
    tts_cost: float = 0.0
    infrastructure_cost: float = 0.0
    
    # Usage metrics
    input_tokens: int = 0
    output_tokens: int = 0
    audio_seconds: float = 0.0
    
    # Metadata
    timestamp: datetime = field(default_factory=datetime.now)
    ticket_id: Optional[str] = None
    provider: str = "gemini"
    
    def total(self) -> float:
        """Calculate total cost."""
        return (
            self.stt_cost +
            self.llm_cost +
            self.tts_cost +
            self.infrastructure_cost
        )
    
    def check_budget(self) -> bool:
        """Verify we're under $0.10 budget."""
        return self.total() < 0.10
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary."""
        return {
            "total_usd": self.total(),
            "breakdown": {
                "stt": self.stt_cost,
                "llm": self.llm_cost,
                "tts": self.tts_cost,
                "infrastructure": self.infrastructure_cost,
            },
            "usage": {
                "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens,
                "audio_seconds": self.audio_seconds,
            },
            "metadata": {
                "timestamp": self.timestamp.isoformat(),
                "ticket_id": self.ticket_id,
                "provider": self.provider,
                "under_budget": self.check_budget(),
            }
        }


class PerformanceTracker:
    """Real-time performance tracking with context managers."""
    
    def __init__(self, ticket_id: Optional[str] = None):
        self.ticket_id = ticket_id
        self.latency = LatencyBenchmark(ticket_id=ticket_id)
        self.cost = CostBenchmark(ticket_id=ticket_id)
        self._stage_start: Optional[float] = None
        self._current_stage: Optional[str] = None
    
    @contextmanager
    def track(self, stage: str):
        """
        Context manager for tracking stage latency.
        
        Usage:
            tracker = PerformanceTracker("TKT-001")
            with tracker.track("triage"):
                result = triage_node(state)
        """
        self._current_stage = stage
        start_time = time.time()
        
        try:
            yield
        finally:
            duration_ms = (time.time() - start_time) * 1000
            
            # Record latency
            if hasattr(self.latency, stage):
                setattr(self.latency, stage, duration_ms)
            
            # Log for debugging
            status = "✅" if duration_ms < 500 else "⚠️" if duration_ms < 1000 else "❌"
            print(f"{status} {stage}: {duration_ms:.0f}ms")
            
            self._current_stage = None
    
    def record_llm_usage(
        self,
        input_tokens: int,
        output_tokens: int,
        provider: str = "gemini"
    ):
        """Record LLM token usage and calculate cost."""
        self.cost.input_tokens += input_tokens
        self.cost.output_tokens += output_tokens
        self.cost.provider = provider
        
        # Gemini 2.0 Flash pricing
        if provider == "gemini":
            # Input: Free (up to 1500 RPM)
            # Output: $0.01 per 1M tokens
            self.cost.llm_cost += (output_tokens / 1_000_000) * 0.01
        
        # OpenAI pricing (if used)
        elif provider == "openai":
            # GPT-4 Turbo: $10/$30 per 1M tokens
            self.cost.llm_cost += (input_tokens / 1_000_000) * 10
            self.cost.llm_cost += (output_tokens / 1_000_000) * 30
    
    def record_stt_usage(self, audio_seconds: float, provider: str = "sarvam"):
        """Record speech-to-text usage and cost."""
        self.cost.audio_seconds += audio_seconds
        
        if provider == "sarvam":
            # Estimated: $0.0002 per request
            self.cost.stt_cost += 0.0002
        elif provider == "deepgram":
            # $0.0043 per minute
            self.cost.stt_cost += (audio_seconds / 60) * 0.0043
    
    def record_tts_usage(self, characters: int, provider: str = "sarvam"):
        """Record text-to-speech usage and cost."""
        if provider == "sarvam":
            # Estimated: $0.0001 per request
            self.cost.tts_cost += 0.0001
        elif provider == "elevenlabs":
            # $0.30 per 1M characters
            self.cost.tts_cost += (characters / 1_000_000) * 0.30
    
    def summary(self) -> Dict[str, Any]:
        """Generate performance summary."""
        latency_checks = self.latency.check_targets()
        
        return {
            "ticket_id": self.ticket_id,
            "latency": {
                "total_ms": self.latency.total(),
                "targets": latency_checks,
                "passes": all(latency_checks.values()),
                "stages": self.latency.to_dict()["stages"],
            },
            "cost": {
                "total_usd": self.cost.total(),
                "under_budget": self.cost.check_budget(),
                "breakdown": self.cost.to_dict()["breakdown"],
            },
            "verdict": "✅ PASS" if latency_checks["under_2s"] and self.cost.check_budget() else "❌ FAIL"
        }
    
    def print_summary(self):
        """Print human-readable summary."""
        summary = self.summary()
        
        print("\n" + "="*80)
        print(f"📊 PERFORMANCE SUMMARY: {self.ticket_id or 'N/A'}")
        print("="*80)
        
        # Latency
        print(f"\n⏱️  LATENCY: {self.latency.total():.0f}ms")
        print(f"   Target: <2000ms | {'✅ PASS' if summary['latency']['targets']['under_2s'] else '❌ FAIL'}")
        
        print("\n   Stage Breakdown:")
        for stage, duration in summary['latency']['stages'].items():
            if duration > 0:
                status = "✅" if duration < 500 else "⚠️" if duration < 1000 else "❌"
                print(f"   {status} {stage:20s} {duration:6.0f}ms")
        
        # Cost
        print(f"\n💰 COST: ${self.cost.total():.6f}")
        print(f"   Budget: <$0.10 | {'✅ PASS' if summary['cost']['under_budget'] else '❌ FAIL'}")
        
        print("\n   Cost Breakdown:")
        for component, cost in summary['cost']['breakdown'].items():
            if cost > 0:
                print(f"   • {component:20s} ${cost:.6f}")
        
        # Usage
        if self.cost.input_tokens > 0:
            print(f"\n📝 USAGE:")
            print(f"   • Input tokens:  {self.cost.input_tokens:,}")
            print(f"   • Output tokens: {self.cost.output_tokens:,}")
            print(f"   • Audio seconds: {self.cost.audio_seconds:.1f}s")
        
        print("\n" + "="*80)
        print(f"🎯 VERDICT: {summary['verdict']}")
        print("="*80 + "\n")


class BenchmarkAggregator:
    """Aggregate benchmarks across multiple calls for reporting."""
    
    def __init__(self):
        self.latencies: List[float] = []
        self.costs: List[float] = []
        self.trackers: List[PerformanceTracker] = []
    
    def add(self, tracker: PerformanceTracker):
        """Add a tracker's results."""
        self.latencies.append(tracker.latency.total())
        self.costs.append(tracker.cost.total())
        self.trackers.append(tracker)
    
    def statistics(self) -> Dict[str, Any]:
        """Calculate aggregate statistics."""
        if not self.latencies:
            return {"error": "No data"}
        
        return {
            "count": len(self.latencies),
            "latency": {
                "mean": statistics.mean(self.latencies),
                "median": statistics.median(self.latencies),
                "p95": statistics.quantiles(self.latencies, n=20)[18] if len(self.latencies) >= 20 else max(self.latencies),
                "p99": statistics.quantiles(self.latencies, n=100)[98] if len(self.latencies) >= 100 else max(self.latencies),
                "min": min(self.latencies),
                "max": max(self.latencies),
                "under_2s_rate": sum(1 for l in self.latencies if l < 2000) / len(self.latencies),
            },
            "cost": {
                "mean": statistics.mean(self.costs),
                "median": statistics.median(self.costs),
                "total": sum(self.costs),
                "min": min(self.costs),
                "max": max(self.costs),
                "under_budget_rate": sum(1 for c in self.costs if c < 0.10) / len(self.costs),
            }
        }
    
    def print_report(self):
        """Print aggregate report."""
        stats = self.statistics()
        
        if "error" in stats:
            print("❌ No benchmark data available")
            return
        
        print("\n" + "="*80)
        print(f"📊 AGGREGATE BENCHMARK REPORT ({stats['count']} calls)")
        print("="*80)
        
        print(f"\n⏱️  LATENCY STATISTICS:")
        print(f"   Mean:   {stats['latency']['mean']:.0f}ms")
        print(f"   Median: {stats['latency']['median']:.0f}ms")
        print(f"   p95:    {stats['latency']['p95']:.0f}ms")
        print(f"   p99:    {stats['latency']['p99']:.0f}ms")
        print(f"   Range:  {stats['latency']['min']:.0f}ms - {stats['latency']['max']:.0f}ms")
        print(f"   Under 2s: {stats['latency']['under_2s_rate']*100:.1f}%")
        
        print(f"\n💰 COST STATISTICS:")
        print(f"   Mean:   ${stats['cost']['mean']:.6f}")
        print(f"   Median: ${stats['cost']['median']:.6f}")
        print(f"   Total:  ${stats['cost']['total']:.4f}")
        print(f"   Range:  ${stats['cost']['min']:.6f} - ${stats['cost']['max']:.6f}")
        print(f"   Under budget: {stats['cost']['under_budget_rate']*100:.1f}%")
        
        print("="*80 + "\n")
    
    def export_json(self, filepath: str):
        """Export all results to JSON."""
        data = {
            "timestamp": datetime.now().isoformat(),
            "count": len(self.trackers),
            "statistics": self.statistics(),
            "details": [t.summary() for t in self.trackers]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Exported benchmark data to {filepath}")


# Convenience singleton for quick tracking
_global_tracker: Optional[PerformanceTracker] = None

def get_tracker(ticket_id: Optional[str] = None) -> PerformanceTracker:
    """Get or create global tracker."""
    global _global_tracker
    if _global_tracker is None or ticket_id != _global_tracker.ticket_id:
        _global_tracker = PerformanceTracker(ticket_id)
    return _global_tracker
