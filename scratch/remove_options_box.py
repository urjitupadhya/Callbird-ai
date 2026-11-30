#!/usr/bin/env python3
"""Remove the redundant dark options box (.microfx-section) from ui/index.html and frontend/dashboards/index.html.
The 12 micro-interactions are now natively active directly on the actual UI components.
"""

from pathlib import Path
import re

FILES = [
    Path("/Users/urjitupadhyay/Desktop/Voive agent/ui/index.html"),
    Path("/Users/urjitupadhyay/Desktop/Voive agent/frontend/dashboards/index.html"),
]

for filepath in FILES:
    if not filepath.exists():
        continue
    content = filepath.read_text(encoding="utf-8")

    # 1. Remove the dark microfx-section HTML block
    # Pattern matching from <!-- 12 Micro-Interactions Component Matrix ... to </div>\n            </div>
    microfx_pattern = r'<!-- 12 Micro-Interactions Component Matrix.*?<div class="microfx-section" id="micro-fx-showcase">.*?</div>\s*</div>\s*</div>'
    content = re.sub(microfx_pattern, '', content, flags=re.DOTALL)

    # In case comment was different or slightly altered:
    if 'id="micro-fx-showcase"' in content:
        # Match from <div class="microfx-section" to its closing tags
        alt_pattern = r'<div class="microfx-section" id="micro-fx-showcase">.*?</div>\s*</div>\s*</div>'
        content = re.sub(alt_pattern, '', content, flags=re.DOTALL)

    # 2. Remove the sidebar nav link
    sidebar_link_pattern = r'<a class="nav-item"[^>]*id="nav-microfx"[^>]*>.*?</a>\s*'
    content = re.sub(sidebar_link_pattern, '', content, flags=re.DOTALL)

    filepath.write_text(content, encoding="utf-8")
    print(f"[✓] Removed dark options box from {filepath.name}")
