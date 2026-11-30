"""
Automated Syntax, Sanity & Triple-Mirror Verification for Callbird AI Studio
Ensures dashboard.html script blocks are 100% free of JavaScript syntax errors
and that all three mirrored locations stay perfectly synchronized.
"""

import os
import re
import subprocess
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
MIRROR_FILES = [
    ROOT_DIR / "frontend" / "public" / "dashboard.html",
    ROOT_DIR / "frontend" / "dashboards" / "index.html",
    ROOT_DIR / "ui" / "index.html",
]


def test_triple_mirrors_exist_and_identical():
    """All three mirror files must exist and match 100% byte-for-byte."""
    contents = []
    for path in MIRROR_FILES:
        assert path.exists(), f"Mirror file not found: {path}"
        contents.append(path.read_bytes())

    for idx in range(1, len(contents)):
        assert contents[0] == contents[idx], (
            f"Mirror mismatch between {MIRROR_FILES[0]} and {MIRROR_FILES[idx]}! "
            f"Run scripts/sync_mirrors.py to synchronize."
        )


def test_javascript_syntax_validity():
    """Extract all inline scripts from dashboard.html and parse via Node vm.Script."""
    primary_html = MIRROR_FILES[0].read_text(encoding="utf-8")
    script_regex = re.compile(r"<script(?![^>]*src=)[^>]*>([\s\S]*?)</script>", re.IGNORECASE)
    matches = script_regex.findall(primary_html)

    assert len(matches) > 0, "No inline <script> tags found in dashboard.html"

    for idx, script_content in enumerate(matches, start=1):
        # Run node syntax verification using Node vm.Script
        node_script = """
const vm = require('vm');
const code = process.argv[1];
try {
  new vm.Script(code, { filename: 'dashboard_test.js' });
  process.exit(0);
} catch(e) {
  console.error(e.message);
  process.exit(1);
}
"""
        proc = subprocess.run(
            ["node", "-e", node_script, script_content],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, (
            f"JavaScript syntax error in dashboard.html script block #{idx}!\n"
            f"Error details:\n{proc.stderr}"
        )


def test_critical_studio_functions_exported():
    """Verify that essential studio functions are registered to window."""
    primary_html = MIRROR_FILES[0].read_text(encoding="utf-8")

    critical_exports = [
        "window.openOnboardingWizard",
        "window.closeOnboardingWizard",
        "window.updateSarvamStepperUI",
        "window.switchStudioMode",
        "window.selectVoice",
        "window.updateHeroPreviewState",
        "window.goToOnboardingStep",
        "window.nextOnboardingStep",
        "window.prevOnboardingStep",
    ]

    for export_name in critical_exports:
        assert export_name in primary_html, (
            f"Critical function export '{export_name}' is missing from dashboard.html!"
        )


def test_no_unclosed_callback_traps():
    """Verify no dangling logical operators preceding control statements."""
    primary_html = MIRROR_FILES[0].read_text(encoding="utf-8")

    # Guard against accidental cut-and-paste syntax regressions like '|| \n if'
    trap_pattern = re.compile(r"(\|\||\&\&)\s*\n\s*(if|for|while|return)\b")
    match = trap_pattern.search(primary_html)
    assert match is None, f"Dangerous syntax trap detected in dashboard.html: '{match.group(0)}'"
