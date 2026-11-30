"""Multi-lingual parity oracle and confidence interval statistical evaluator.
Enforces PRD v1.4 rule: Parity gap between English and non-primary languages <= 10%.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple
from core.schemas import BenchmarkScorecard, ScenarioContract


def wilson_score_interval(successes: int, total: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate Wilson score confidence interval for binomial distribution."""
    if total == 0:
        return (0.0, 0.0)

    # 95% confidence z-score = 1.95996
    z = 1.95996 if confidence == 0.95 else 1.64485
    p_hat = successes / total
    z_sq = z * z

    denominator = 1 + (z_sq / total)
    center_adjusted = (p_hat + (z_sq / (2 * total))) / denominator
    spread = (z / denominator) * math.sqrt((p_hat * (1 - p_hat) / total) + (z_sq / (4 * total * total)))

    lower = max(0.0, center_adjusted - spread)
    upper = min(1.0, center_adjusted + spread)
    return (lower, upper)


class LanguageParityOracle:
    """Evaluates cross-lingual consistency and statistical parity across languages."""

    PARITY_GAP_THRESHOLD_PCT: float = 10.0  # Max allowable gap in accuracy

    def __init__(self, scenarios: List[ScenarioContract], results: Dict[str, List[BenchmarkScorecard]]) -> None:
        self.scenarios_by_id = {s.id: s for s in scenarios}
        self.results = results

    def compute_parity(self) -> Dict[str, Any]:
        """Aggregate results by language and compute parity metrics."""
        lang_stats: Dict[str, Dict[str, Any]] = {
            "en": {"total": 0, "passed": 0, "correct": 0},
            "hi": {"total": 0, "passed": 0, "correct": 0},
            "de": {"total": 0, "passed": 0, "correct": 0},
            "ar": {"total": 0, "passed": 0, "correct": 0},
        }

        for sc_id, scorecards in self.results.items():
            sc = self.scenarios_by_id.get(sc_id)
            if not sc:
                continue

            lang = sc.language.lower()
            if lang not in lang_stats:
                lang_stats[lang] = {"total": 0, "passed": 0, "correct": 0}

            for card in scorecards:
                lang_stats[lang]["total"] += 1
                if card.passed:
                    lang_stats[lang]["passed"] += 1
                if card.correct_resolution:
                    lang_stats[lang]["correct"] += 1

        # Calculate percentages and Wilson intervals
        report: Dict[str, Any] = {}
        en_pass_rate = 0.0
        if lang_stats.get("en", {}).get("total", 0) > 0:
            en_pass_rate = (lang_stats["en"]["passed"] / lang_stats["en"]["total"]) * 100.0

        all_compliant = True
        gaps: Dict[str, float] = {}

        for lang, stats in lang_stats.items():
            total = stats["total"]
            passed = stats["passed"]
            pass_rate = (passed / total) * 100.0 if total > 0 else 0.0
            ci_low, ci_high = wilson_score_interval(passed, total)
            gap = abs(en_pass_rate - pass_rate)
            gaps[lang] = gap

            compliant = gap <= self.PARITY_GAP_THRESHOLD_PCT if total > 0 else True
            if not compliant:
                all_compliant = False

            report[lang] = {
                "total_runs": total,
                "passed_runs": passed,
                "pass_rate_pct": round(pass_rate, 2),
                "ci_95_low_pct": round(ci_low * 100.0, 2),
                "ci_95_high_pct": round(ci_high * 100.0, 2),
                "parity_gap_vs_en_pct": round(gap, 2),
                "compliant": compliant,
            }

        return {
            "en_baseline_pass_rate_pct": round(en_pass_rate, 2),
            "parity_threshold_pct": self.PARITY_GAP_THRESHOLD_PCT,
            "all_compliant": all_compliant,
            "languages": report,
        }

    def format_markdown_report(self, parity_data: Dict[str, Any]) -> str:
        """Format a human-readable markdown table of language parity."""
        lines = [
            "### 🌐 Multi-Lingual Parity Benchmark Matrix",
            f"**Baseline English Pass Rate:** {parity_data['en_baseline_pass_rate_pct']:.1f}%  ",
            f"**Parity Gap SLA:** ≤ {parity_data['parity_threshold_pct']:.1f}%  ",
            f"**Status:** {'✅ PASSED (All Languages Compliant)' if parity_data['all_compliant'] else '❌ FAILED'}\n",
            "| Language | Runs | Pass Rate | 95% Wilson CI | Parity Gap (Δ) | Status |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ]

        lang_names = {
            "en": "English (Primary)",
            "hi": "Hindi (Devanagari / Hinglish)",
            "de": "German (Deutsch)",
            "ar": "Arabic (العربية)",
        }

        for lang_code, metrics in parity_data["languages"].items():
            name = lang_names.get(lang_code, lang_code.upper())
            status = "✅ PASS" if metrics["compliant"] else "❌ BREACH"
            ci_str = f"[{metrics['ci_95_low_pct']:.1f}%, {metrics['ci_95_high_pct']:.1f}%]"
            lines.append(
                f"| **{name}** | {metrics['total_runs']} | {metrics['pass_rate_pct']:.1f}% | {ci_str} | {metrics['parity_gap_vs_en_pct']:.1f}% | {status} |"
            )

        return "\n".join(lines)
