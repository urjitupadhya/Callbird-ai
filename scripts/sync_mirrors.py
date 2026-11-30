#!/usr/bin/env python3
"""
Sync triple mirrors of Callbird AI Studio.
Canonical source: frontend/public/dashboard.html
Mirrors:
  - frontend/dashboards/index.html
  - ui/index.html
"""

import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANONICAL = ROOT / "frontend" / "public" / "dashboard.html"
DESTS = [
    ROOT / "frontend" / "dashboards" / "index.html",
    ROOT / "ui" / "index.html",
]

def main():
    if not CANONICAL.exists():
        print(f"Error: Canonical source {CANONICAL} does not exist!", file=sys.stderr)
        sys.exit(1)

    print(f"Reading canonical source: {CANONICAL.relative_to(ROOT)} ({CANONICAL.stat().st_size} bytes)")
    for dest in DESTS:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CANONICAL, dest)
        print(f"Synced -> {dest.relative_to(ROOT)}")

    print("Triple mirrors successfully synchronized!")

if __name__ == "__main__":
    main()
