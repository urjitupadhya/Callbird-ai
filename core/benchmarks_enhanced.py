"""Enhanced benchmark display with beautiful terminal UI."""

from core.benchmarks import PerformanceTracker, BenchmarkAggregator
from typing import Dict, Any


class EnhancedPerformanceTracker(PerformanceTracker):
    """Performance tracker with enhanced visual output."""
    
    def print_summary_enhanced(self, verbose: bool = True):
        """Print beautifully formatted performance summary.
        
        Args:
            verbose: Show detailed breakdown with progress bars (default: True)
        """
        summary = self.summary()
        
        # Header with border
        print("\n╔" + "═"*78 + "╗")
        print("║" + f"  📊 PERFORMANCE DASHBOARD: {self.ticket_id or 'N/A'}".center(78) + "║")
        print("╚" + "═"*78 + "╝")
        
        # Latency Section
        lat = summary['latency']
        total_ms = lat['total_ms']
        under_2s = lat['targets']['under_2s']
        status_icon = "✅" if under_2s else "❌"
        status_text = "PASS" if under_2s else "FAIL"
        
        print(f"\n⏱️  LATENCY ANALYSIS")
        print("┌" + "─"*78 + "┐")
        print(f"│  Total Time:  {total_ms:>6.0f}ms".ljust(80) + "│")
        print(f"│  Target:      <2000ms".ljust(80) + "│")
        print(f"│  Status:      {status_icon} {status_text}".ljust(80) + "│")
        print("└" + "─"*78 + "┘")
        
        if verbose and total_ms > 0:
            print("\n  📍 Stage Breakdown:")
            print("  ┌" + "─"*76 + "┐")
            
            stages = lat['stages']
            for stage, ms in stages.items():
                if ms > 0:
                    # Color-code based on performance
                    if ms < 100:
                        icon = "🟢"
                    elif ms < 500:
                        icon = "🟡"
                    elif ms < 1000:
                        icon = "🟠"
                    else:
                        icon = "🔴"
                    
                    # Create progress bar (max 2000ms = full bar)
                    bar_width = 35
                    filled = int((ms / 2000) * bar_width)
                    filled = min(filled, bar_width)
                    bar = "█" * filled + "░" * (bar_width - filled)
                    
                    # Format stage name
                    stage_display = stage.replace("_", " ").title()
                    
                    print(f"  │ {icon} {stage_display:23} {ms:>6.0f}ms │{bar}│")
            
            print("  └" + "─"*76 + "┘")
        
        # Cost Section
        cost = summary['cost']
        total_cost = cost['total_usd']
        under_budget = cost['under_budget']
        status_icon = "✅" if under_budget else "❌"
        status_text = "PASS" if under_budget else "FAIL"
        
        # Calculate savings
        gemini_cost = total_cost
        openai_cost = gemini_cost * 83  # 83x more expensive
        savings = openai_cost - gemini_cost
        savings_pct = ((openai_cost - gemini_cost) / openai_cost * 100) if openai_cost > 0 else 0
        
        print(f"\n💰 COST ANALYSIS")
        print("┌" + "─"*78 + "┐")
        print(f"│  Total Cost:  ${total_cost:>10.6f}".ljust(80) + "│")
        print(f"│  Budget:      <$0.10".ljust(80) + "│")
        print(f"│  Status:      {status_icon} {status_text}".ljust(80) + "│")
        
        if openai_cost > 0:
            print("│  " + "─"*76 + "  │")
            print(f"│  💎 Gemini Stack:  ${gemini_cost:>10.6f}".ljust(80) + "│")
            print(f"│  🤖 OpenAI Stack:  ${openai_cost:>10.6f} (comparison)".ljust(80) + "│")
            print(f"│  💵 Savings:       ${savings:>10.6f} ({savings_pct:.1f}% cheaper!)".ljust(80) + "│")
        
        print("└" + "─"*78 + "┘")
        
        if verbose and total_cost > 0:
            print("\n  💵 Cost Breakdown:")
            print("  ┌" + "─"*76 + "┐")
            
            breakdown = cost['breakdown']
            for component, amount in breakdown.items():
                if amount > 0:
                    pct = (amount / total_cost * 100) if total_cost > 0 else 0
                    
                    # Create cost bar (max $0.0003 = full bar)
                    bar_width = 30
                    filled = int((amount / 0.0003) * bar_width)
                    filled = min(filled, bar_width)
                    bar = "█" * filled + "░" * (bar_width - filled)
                    
                    # Component display
                    comp_display = component.upper()
                    
                    print(f"  │ {comp_display:15} ${amount:>10.6f} ({pct:>5.1f}%) │{bar}│")
            
            print("  └" + "─"*76 + "┘")
        
        # Usage Section
        if self.cost.input_tokens > 0 or self.cost.output_tokens > 0:
            print(f"\n📝 RESOURCE USAGE")
            print("┌" + "─"*78 + "┐")
            
            if self.cost.input_tokens > 0:
                print(f"│  Input Tokens:   {self.cost.input_tokens:>8,} tokens".ljust(80) + "│")
            
            if self.cost.output_tokens > 0:
                print(f"│  Output Tokens:  {self.cost.output_tokens:>8,} tokens".ljust(80) + "│")
            
            if self.cost.audio_seconds > 0:
                print(f"│  Audio Duration: {self.cost.audio_seconds:>8.1f}s".ljust(80) + "│")
            
            total_tokens = self.cost.input_tokens + self.cost.output_tokens
            if total_tokens > 0:
                print(f"│  Total Tokens:   {total_tokens:>8,} tokens".ljust(80) + "│")
            
            print("└" + "─"*78 + "┘")
        
        # Final Verdict
        overall_pass = under_2s and under_budget
        verdict_icon = "🎉" if overall_pass else "⚠️"
        verdict_text = "ALL CHECKS PASSED" if overall_pass else "SOME CHECKS FAILED"
        verdict_color = "✅" if overall_pass else "❌"
        
        print("\n╔" + "═"*78 + "╗")
        print("║" + f"  {verdict_icon} VERDICT: {verdict_color} {verdict_text}".center(78) + "║")
        print("╚" + "═"*78 + "╝\n")


class EnhancedBenchmarkAggregator(BenchmarkAggregator):
    """Benchmark aggregator with enhanced visual reporting."""
    
    def print_report_enhanced(self):
        """Print beautifully formatted aggregate report."""
        stats = self.statistics()
        
        if "error" in stats:
            print("\n❌ No benchmark data available\n")
            return
        
        count = stats['count']
        lat = stats['latency']
        cost = stats['cost']
        
        # Header
        print("\n╔" + "═"*78 + "╗")
        print("║" + f"  📊 AGGREGATE BENCHMARK REPORT ({count} calls)".center(78) + "║")
        print("╚" + "═"*78 + "╝")
        
        # Latency Statistics
        print(f"\n⏱️  LATENCY STATISTICS")
        print("┌" + "─"*78 + "┐")
        print(f"│  Mean:         {lat['mean']:>8.0f}ms".ljust(80) + "│")
        print(f"│  Median:       {lat['median']:>8.0f}ms".ljust(80) + "│")
        print(f"│  p95:          {lat['p95']:>8.0f}ms (target: <2000ms)".ljust(80) + "│")
        print(f"│  p99:          {lat['p99']:>8.0f}ms".ljust(80) + "│")
        print(f"│  Range:        {lat['min']:>8.0f}ms - {lat['max']:.0f}ms".ljust(80) + "│")
        
        under_2s_pct = lat['under_2s_rate'] * 100
        status_icon = "✅" if under_2s_pct >= 95 else "⚠️" if under_2s_pct >= 80 else "❌"
        print(f"│  Under 2s:     {status_icon} {under_2s_pct:>5.1f}%".ljust(80) + "│")
        print("└" + "─"*78 + "┘")
        
        # Cost Statistics
        print(f"\n💰 COST STATISTICS")
        print("┌" + "─"*78 + "┐")
        print(f"│  Mean:         ${cost['mean']:>10.6f}".ljust(80) + "│")
        print(f"│  Median:       ${cost['median']:>10.6f}".ljust(80) + "│")
        print(f"│  Total:        ${cost['total']:>10.4f}".ljust(80) + "│")
        print(f"│  Range:        ${cost['min']:>10.6f} - ${cost['max']:.6f}".ljust(80) + "│")
        
        under_budget_pct = cost['under_budget_rate'] * 100
        status_icon = "✅" if under_budget_pct == 100 else "⚠️" if under_budget_pct >= 95 else "❌"
        print(f"│  Under Budget: {status_icon} {under_budget_pct:>5.1f}%".ljust(80) + "│")
        print("└" + "─"*78 + "┘")
        
        # Savings Calculation
        total_gemini = cost['total']
        total_openai = total_gemini * 83
        total_savings = total_openai - total_gemini
        
        print(f"\n💵 COST COMPARISON")
        print("┌" + "─"*78 + "┐")
        print(f"│  💎 Gemini Stack:    ${total_gemini:>10.4f}".ljust(80) + "│")
        print(f"│  🤖 OpenAI Stack:    ${total_openai:>10.4f} (if we used OpenAI)".ljust(80) + "│")
        print(f"│  💵 Total Savings:   ${total_savings:>10.4f} (83x cheaper!)".ljust(80) + "│")
        print("└" + "─"*78 + "┘")
        
        # Final Summary
        all_pass = under_2s_pct >= 95 and under_budget_pct == 100
        verdict_icon = "🎉" if all_pass else "⚠️"
        verdict_text = "EXCELLENT PERFORMANCE" if all_pass else "NEEDS ATTENTION"
        
        print("\n╔" + "═"*78 + "╗")
        print("║" + f"  {verdict_icon} {verdict_text}".center(78) + "║")
        print("╚" + "═"*78 + "╝\n")


# Helper function for easy testing
def create_demo_report():
    """Create a demo report to show the UI."""
    from time import sleep
    import random
    
    print("\n" + "🎨"*40)
    print("VOIVE AGENT - ENHANCED BENCHMARK DEMO")
    print("🎨"*40 + "\n")
    
    # Create tracker
    tracker = EnhancedPerformanceTracker(ticket_id="DEMO-001")
    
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
            sleep(duration * 0.01)  # Fast demo
    
    # Add usage data
    tracker.record_llm_usage(input_tokens=1000, output_tokens=500, provider="gemini")
    tracker.record_stt_usage(audio_seconds=3.5, provider="sarvam")
    tracker.record_tts_usage(characters=200, provider="sarvam")
    
    # Print enhanced summary
    tracker.print_summary_enhanced(verbose=True)
    
    print("\n" + "─"*80)
    print("✨ This is how your benchmark reports will look!")
    print("─"*80 + "\n")


if __name__ == "__main__":
    create_demo_report()
