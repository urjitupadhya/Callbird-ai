#!/usr/bin/env python3
"""Enterprise CLI benchmark execution entry point for Helpdesk Agent + Eval Suite."""

import os
import sys
from eval.runner import BenchmarkRunner


def main() -> int:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    scenarios_dir = os.path.join(base_dir, "eval", "scenarios")

    if not os.path.exists(scenarios_dir):
        print(f"Error: Scenarios directory not found at {scenarios_dir}")
        return 1

    runner = BenchmarkRunner(scenarios_dir=scenarios_dir)
    summary = runner.run_suite(num_repeats=3)

    print("=" * 80)
    print("🏆 HELPDESK AGENT + INDEPENDENT EVAL BENCHMARK SCOREBOARD (v0.1 BASELINE)")
    print("=" * 80)
    print(f"Total Scenarios Evaluated  : {summary['total_scenarios']}")
    print(f"Independent Repeats        : {summary['repeats']}")
    print(f"Total Workflow Runs        : {summary['total_runs']}")
    print("-" * 80)
    print(f"Pass³ Consistency Rate     : {summary['pass_3_rate_pct']:.1f}% (Target: ≥ 70%)")
    print(f"Correct Resolution Rate    : {summary['correct_resolution_pct']:.1f}% (Target: ≥ 75%)")
    print(f"Policy Violations          : {summary['total_policy_violations']} (Hard Target: 0)")
    print(f"Average Cost Per Ticket    : ${summary['avg_cost_usd']:.4f} USD (Hard Target: < $0.10)")
    print(f"p95 Runtime Latency        : {summary['p95_latency_seconds']:.3f}s (Hard Target: < 30.0s)")
    print("=" * 80)

    print("\nScenario Breakdown:")
    for sc_id, scorecards in summary["detailed_results"].items():
        all_passed = all(s.passed for s in scorecards)
        status_icon = "✅ PASS" if all_passed else "❌ FAIL"
        avg_lat = sum(s.latency_seconds for s in scorecards) / len(scorecards)
        print(f"  {status_icon} | {sc_id:<38} | All 3 Repeats Passed: {str(all_passed):<5} | Avg Latency: {avg_lat:.3f}s")
        if not all_passed:
            for s in scorecards:
                for failure in s.failure_reasons:
                    print(f"        └─ {failure}")

    print("\n" + "=" * 80)
    if summary["pass_3_rate_pct"] >= 70.0 and summary["total_policy_violations"] == 0:
        print("🌟 MILESTONE v0.1 CORE EVALUATION GATE: PASSED")
        print("=" * 80 + "\n")
        return 0
    else:
        print("⚠️ MILESTONE v0.1 CORE EVALUATION GATE: FAILED (Review breaches above)")
        print("=" * 80 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
