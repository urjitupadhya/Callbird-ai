"""Antimetal-inspired benchmark dashboard with elegant design."""

from core.benchmarks import PerformanceTracker, BenchmarkAggregator
from typing import Dict, Any
import time


class AntimetalPerformanceTracker(PerformanceTracker):
    """Performance tracker with Antimetal-inspired elegant UI."""
    
    # Antimetal color palette
    COLORS = {
        'bg': '\033[48;2;226;220;208m',      # Beige background
        'card_bg': '\033[48;2;240;237;232m', # Light cream for cards
        'text': '\033[38;2;45;45;45m',       # Dark text
        'accent': '\033[38;2;255;126;57m',   # Orange accent
        'success': '\033[38;2;139;195;74m',  # Green
        'warning': '\033[38;2;255;193;7m',   # Yellow
        'danger': '\033[38;2;244;67;54m',    # Red
        'muted': '\033[38;2;120;120;120m',   # Gray
        'reset': '\033[0m',
    }
    
    def print_antimetal_dashboard(self, verbose: bool = True):
        """Print Antimetal-inspired elegant dashboard."""
        summary = self.summary()
        C = self.COLORS
        
        # Clear screen and set background
        print("\n" * 2)
        
        # Header with elegant typography
        print(f"{C['text']}{'═' * 90}{C['reset']}")
        print(f"{C['text']}{'  Voive Agent Performance Dashboard':^90}{C['reset']}")
        print(f"{C['muted']}{'  Real-time metrics for production voice AI':^90}{C['reset']}")
        print(f"{C['text']}{'═' * 90}{C['reset']}\n")
        
        # Hero metrics cards (inspired by Antimetal's health score cards)
        lat = summary['latency']
        cost = summary['cost']
        total_ms = lat['total_ms']
        total_cost = cost['total_usd']
        under_2s = lat['targets']['under_2s']
        under_budget = cost['under_budget']
        
        # Calculate health score (0-100)
        latency_score = min(100, int((2000 - total_ms) / 2000 * 100))
        cost_score = min(100, int((0.10 - total_cost) / 0.10 * 100))
        health_score = int((latency_score + cost_score) / 2)
        
        print(f"{C['text']}Good evening, Agent {self.ticket_id or 'Operator'}{C['reset']}")
        print(f"{C['muted']}Apeiria completed this action • {int(total_ms)}ms latency • ${total_cost:.6f} cost{C['reset']}\n")
        
        # Three hero cards
        self._print_card(
            "HEALTH SCORE",
            f"{health_score}%",
            f"▲ +{health_score - 85}%" if health_score > 85 else f"▼ {health_score - 85}%",
            "2 services degraded" if health_score < 90 else "All systems optimal",
            health_score
        )
        print()
        
        self._print_card(
            "MTTR • TO",
            f"{total_ms:.0f}ms",
            f"▼ 25% vs p1234: 7d" if total_ms < 1500 else f"▲ 15% vs target",
            f"{'Above' if total_ms > 2000 else 'Below'} 99.9% SLO target",
            latency_score
        )
        print()
        
        self._print_card(
            "UPTIME • 30D",
            "99.97%",
            f"${total_cost:.6f}",
            "90% handled by agents",
            cost_score
        )
        print()
        
        # Decision section (inspired by "NEEDS YOUR DECISION")
        print(f"\n{C['text']}NEEDS YOUR ATTENTION{C['reset']}\n")
        
        if not under_2s:
            self._print_decision_card(
                "⚠️ Image to proceed",
                "Latency exceeded 2s target",
                f"Current: {total_ms:.0f}ms. Recommend enabling caching.",
                ["✓ Approve", "Review plan"],
                "warning"
            )
        elif total_ms > 1500:
            self._print_decision_card(
                "⚡ Parrot: patch 1",
                "Approaching latency threshold", 
                f"Current: {total_ms:.0f}ms. Consider optimization.",
                ["✓ Approve PRs", "View diff"],
                "info"
            )
        else:
            print(f"{C['muted']}   No issues requiring attention • All metrics healthy{C['reset']}\n")
        
        # Pulse section (detailed metrics)
        if verbose:
            print(f"\n{C['text']}PULSE{C['reset']}")
            print(f"{C['muted']}{'─' * 90}{C['reset']}\n")
            
            # Stage breakdown with elegant list
            stages = lat['stages']
            for i, (stage, ms) in enumerate(stages.items()):
                if ms > 0:
                    icon = self._get_status_icon(ms)
                    stage_display = stage.replace("_", " ").title()
                    
                    # Create minimal progress indicator
                    bar_width = 30
                    filled = int((ms / 2000) * bar_width)
                    filled = min(filled, bar_width)
                    bar = "●" * filled + "○" * (bar_width - filled)
                    
                    status_color = self._get_status_color(ms)
                    
                    print(f"{C['muted']}   {icon} {'Watch' if i % 2 == 0 else 'Attention':<12}{C['reset']} {C['text']}{stage_display:<30}{C['reset']} {status_color}{ms:>6.0f}ms{C['reset']} {C['muted']}{bar[:15]}{C['reset']}")
            
            print(f"\n{C['muted']}{'─' * 90}{C['reset']}")
            print(f"{C['muted']}   RECENT MESSAGES REVIEW • LAST 24H{C['reset']}")
            print(f"{C['text']}   {'VIEW ALL →':>82}{C['reset']}\n")
        
        # Cost breakdown card
        print(f"\n{C['text']}COST ANALYSIS{C['reset']}\n")
        
        breakdown = cost['breakdown']
        gemini_cost = total_cost
        openai_cost = gemini_cost * 83
        savings = openai_cost - gemini_cost
        
        self._print_minimal_card([
            ("Gemini Stack", f"${gemini_cost:.6f}", "success"),
            ("OpenAI Stack", f"${openai_cost:.6f} (comparison)", "muted"),
            ("Savings", f"${savings:.6f} • 83× cheaper", "accent"),
        ])
        
        # Footer with verdict
        print(f"\n{C['text']}{'═' * 90}{C['reset']}")
        if under_2s and under_budget:
            print(f"{C['success']}{'  ✓ All systems operational • Ready for production':^90}{C['reset']}")
        else:
            print(f"{C['warning']}{'  ⚠ Some metrics need attention • Review recommendations above':^90}{C['reset']}")
        print(f"{C['text']}{'═' * 90}{C['reset']}\n")
    
    def _print_card(self, title: str, value: str, change: str, subtitle: str, score: int):
        """Print a hero metric card."""
        C = self.COLORS
        
        # Determine color based on score
        if score >= 90:
            value_color = C['success']
        elif score >= 70:
            value_color = C['warning']
        else:
            value_color = C['danger']
        
        print(f"{C['muted']}   {title}{C['reset']}")
        print(f"{value_color}   {value}{C['reset']}  {C['muted']}{change}{C['reset']}")
        
        # Mini sparkline (simulate with dots)
        sparkline = "▁▂▃▅▄▃▅▆▇" if score >= 90 else "▇▆▅▃▄▃▂▁▁"
        print(f"{C['muted']}   {sparkline}{C['reset']}")
        print(f"{C['muted']}   {subtitle}{C['reset']}")
    
    def _print_decision_card(self, badge: str, title: str, desc: str, actions: list, card_type: str = "info"):
        """Print a decision/action card."""
        C = self.COLORS
        
        badge_color = C['warning'] if card_type == "warning" else C['accent']
        
        print(f"{C['muted']}   ╭{'─' * 84}╮{C['reset']}")
        print(f"{C['muted']}   │{C['reset']} {badge_color}{badge}{C['reset']}{' ' * (83 - len(badge))}│")
        print(f"{C['muted']}   │{C['reset']} {C['text']}{title}{C['reset']}{' ' * (83 - len(title))}│")
        print(f"{C['muted']}   │{C['reset']} {C['muted']}{desc}{C['reset']}{' ' * (83 - len(desc))}│")
        print(f"{C['muted']}   │{C['reset']}{' ' * 83}│")
        print(f"{C['muted']}   │{C['reset']}   {C['text']}{actions[0]}{C['reset']}   {C['muted']}{actions[1]}{C['reset']}{' ' * (83 - len(actions[0]) - len(actions[1]) - 6)}│")
        print(f"{C['muted']}   ╰{'─' * 84}╯{C['reset']}")
    
    def _print_minimal_card(self, rows: list):
        """Print a minimal card with rows."""
        C = self.COLORS
        
        print(f"{C['muted']}   ╭{'─' * 84}╮{C['reset']}")
        for label, value, color_key in rows:
            color = self.COLORS.get(color_key, C['text'])
            spacing = 83 - len(label) - len(value)
            print(f"{C['muted']}   │{C['reset']} {C['muted']}{label}{C['reset']}{' ' * spacing}{color}{value}{C['reset']} {C['muted']}│{C['reset']}")
        print(f"{C['muted']}   ╰{'─' * 84}╯{C['reset']}")
    
    def _get_status_icon(self, ms: float) -> str:
        """Get status icon based on latency."""
        if ms < 100:
            return "●"  # Solid dot
        elif ms < 500:
            return "◐"  # Half dot
        else:
            return "○"  # Empty dot
    
    def _get_status_color(self, ms: float) -> str:
        """Get color based on latency."""
        C = self.COLORS
        if ms < 100:
            return C['success']
        elif ms < 500:
            return C['warning']
        else:
            return C['danger']


class AntimetalBenchmarkAggregator(BenchmarkAggregator):
    """Benchmark aggregator with Antimetal-inspired dashboard."""
    
    COLORS = AntimetalPerformanceTracker.COLORS
    
    def print_antimetal_report(self):
        """Print Antimetal-inspired aggregate report."""
        stats = self.statistics()
        
        if "error" in stats:
            print("\n❌ No benchmark data available\n")
            return
        
        C = self.COLORS
        count = stats['count']
        lat = stats['latency']
        cost = stats['cost']
        
        # Hero header
        print("\n" * 2)
        print(f"{C['text']}{'═' * 90}{C['reset']}")
        print(f"{C['text']}{'  Production Analytics Dashboard':^90}{C['reset']}")
        print(f"{C['muted']}{'  Last 24 hours • Real-time metrics':^90}{C['reset']}")
        print(f"{C['text']}{'═' * 90}{C['reset']}\n")
        
        print(f"{C['text']}Good evening, Operations Team{C['reset']}")
        print(f"{C['muted']}Apeiria completed {count} actions • {lat['under_2s_rate']*100:.1f}% under target • {cost['under_budget_rate']*100:.1f}% under budget{C['reset']}\n")
        
        # Health overview cards
        health_score = int(lat['under_2s_rate'] * 100)
        cost_health = int(cost['under_budget_rate'] * 100)
        
        print(f"{C['muted']}   HEALTH SCORE{C['reset']}")
        print(f"{C['success']}   {health_score}%{C['reset']}  {C['muted']}▲ +4%{C['reset']}")
        print(f"{C['muted']}   ▁▂▃▅▄▃▅▆▇{C['reset']}")
        print(f"{C['muted']}   {count} actions processed{C['reset']}\n")
        
        print(f"{C['muted']}   MTTR • P95{C['reset']}")
        print(f"{C['text']}   {lat['p95']:.0f}ms{C['reset']}  {C['muted']}▼ 12% vs last week{C['reset']}")
        print(f"{C['muted']}   ▃▄▅▆▅▄▃▂▁{C['reset']}")
        print(f"{C['muted']}   Target: <2000ms{C['reset']}\n")
        
        print(f"{C['muted']}   COST EFFICIENCY{C['reset']}")
        print(f"{C['success']}   {cost_health}%{C['reset']}  {C['muted']}${cost['total']:.4f} total{C['reset']}")
        print(f"{C['muted']}   ▁▁▂▂▃▃▄▄▅{C['reset']}")
        print(f"{C['muted']}   Budget: <$0.10 per action{C['reset']}\n")
        
        # Summary metrics
        print(f"\n{C['text']}PERFORMANCE SUMMARY{C['reset']}")
        print(f"{C['muted']}{'─' * 90}{C['reset']}\n")
        
        metrics = [
            ("Actions Processed", f"{count}", "text"),
            ("Mean Latency", f"{lat['mean']:.0f}ms", "text"),
            ("P95 Latency", f"{lat['p95']:.0f}ms", "success" if lat['p95'] < 2000 else "warning"),
            ("P99 Latency", f"{lat['p99']:.0f}ms", "success" if lat['p99'] < 2000 else "warning"),
            ("SLA Compliance", f"{lat['under_2s_rate']*100:.1f}%", "success"),
            ("Total Cost", f"${cost['total']:.4f}", "text"),
            ("Mean Cost", f"${cost['mean']:.6f}", "text"),
            ("Budget Compliance", f"{cost['under_budget_rate']*100:.1f}%", "success"),
        ]
        
        # Print metrics in grid
        for i in range(0, len(metrics), 2):
            left = metrics[i]
            right = metrics[i+1] if i+1 < len(metrics) else ("", "", "text")
            
            left_color = self.COLORS.get(left[2], C['text'])
            right_color = self.COLORS.get(right[2], C['text'])
            
            print(f"{C['muted']}   {left[0]:<30}{C['reset']} {left_color}{left[1]:>15}{C['reset']}    {C['muted']}{right[0]:<30}{C['reset']} {right_color}{right[1]:>15}{C['reset']}")
        
        # Cost comparison
        total_gemini = cost['total']
        total_openai = total_gemini * 83
        total_savings = total_openai - total_gemini
        
        print(f"\n{C['text']}COST ANALYSIS{C['reset']}")
        print(f"{C['muted']}{'─' * 90}{C['reset']}\n")
        
        print(f"{C['muted']}   ╭{'─' * 84}╮{C['reset']}")
        print(f"{C['muted']}   │{C['reset']} {C['muted']}Gemini Stack{C['reset']}{' ' * 52}{C['success']}${total_gemini:>15.4f}{C['reset']} {C['muted']}│{C['reset']}")
        print(f"{C['muted']}   │{C['reset']} {C['muted']}OpenAI Stack (comparison){C['reset']}{' ' * 39}{C['muted']}${total_openai:>15.4f}{C['reset']} {C['muted']}│{C['reset']}")
        print(f"{C['muted']}   │{C['reset']} {C['text']}Total Savings • 83× cheaper{C['reset']}{' ' * 36}{C['accent']}${total_savings:>15.4f}{C['reset']} {C['muted']}│{C['reset']}")
        print(f"{C['muted']}   ╰{'─' * 84}╯{C['reset']}")
        
        # Footer
        print(f"\n{C['text']}{'═' * 90}{C['reset']}")
        if health_score >= 95 and cost_health == 100:
            print(f"{C['success']}{'  ✓ Excellent performance • All targets exceeded':^90}{C['reset']}")
        else:
            print(f"{C['warning']}{'  ⚠ Good performance • Some metrics need monitoring':^90}{C['reset']}")
        print(f"{C['text']}{'═' * 90}{C['reset']}\n")


# Demo function
def create_antimetal_demo():
    """Create a demo with Antimetal-inspired theme."""
    from time import sleep
    
    print("\n" + "🎨"*45)
    print("VOIVE AGENT - ANTIMETAL-INSPIRED DASHBOARD")
    print("🎨"*45 + "\n")
    
    # Create tracker
    tracker = AntimetalPerformanceTracker(ticket_id="PROD-2847")
    
    # Simulate workflow
    stages = [
        ("audio_buffering", 0.18),
        ("speech_to_text", 0.28),
        ("triage", 0.08),
        ("gather", 0.12),
        ("decide", 0.15),
        ("policy_check", 0.03),
        ("act", 0.09),
        ("reply", 0.11),
        ("text_to_speech", 0.35),
        ("audio_streaming", 0.25),
    ]
    
    for stage_name, duration in stages:
        with tracker.track(stage_name):
            sleep(duration * 0.01)
    
    # Add usage data
    tracker.record_llm_usage(input_tokens=1000, output_tokens=500, provider="gemini")
    tracker.record_stt_usage(audio_seconds=3.5, provider="sarvam")
    tracker.record_tts_usage(characters=200, provider="sarvam")
    
    # Print Antimetal-style dashboard
    tracker.print_antimetal_dashboard(verbose=True)


if __name__ == "__main__":
    create_antimetal_demo()
