#!/usr/bin/env python3
"""
Make Callbird Studio Top Sub-Header ultra-concise:
- Remove verbose paragraph ("Governed LangGraph Core · Coded Policy v1.3 · Sub-280ms Telephony Channel")
- Remove bloated avatar and demo environment sub-pills
- Simplify mode tabs to "Workbench", "Governance", "Analytics"
- Remove redundant status capsule ("Demo · Rachel · $250 Bound")
- Remove tour pill from top bar
- Streamline primary CTA to "📞 Test Call"
- Enforce crisp 44px height with zero horizontal overflow
"""

import os
import re

files = [
    os.path.abspath("ui/index.html"),
    os.path.abspath("frontend/public/dashboard.html"),
    os.path.abspath("frontend/dashboards/index.html")
]

concise_header_html = """        <header class="studio-header">
            <button
                class="mobile-menu-btn"
                id="studio-menu-btn"
                type="button"
                onclick="openStudioSidebar()"
                aria-label="Open navigation"
                aria-controls="studio-sidebar"
                aria-expanded="false"
            >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round">
                    <line x1="3" y1="6" x2="21" y2="6"></line>
                    <line x1="3" y1="12" x2="21" y2="12"></line>
                    <line x1="3" y1="18" x2="21" y2="18"></line>
                </svg>
            </button>

            <!-- Left: Concise Studio Title -->
            <div class="agent-title-row" style="gap: 8px;">
                <span style="font-size: 1.05rem; font-weight: 800; color: var(--text-main); letter-spacing: -0.015em;">Voice Studio</span>
                <span style="font-size: 0.68rem; font-weight: 600; background: var(--bg-card-subtle); color: var(--text-muted); border: 1px solid var(--border); padding: 2px 7px; border-radius: 999px;">Demo</span>
            </div>

            <!-- Center: Mode Switcher (Concise Tabs) -->
            <div class="studio-mode-switcher" id="studio-mode-switcher">
                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Workbench</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-governance" onclick="switchStudioMode('governance')">
                    <span class="mode-tab-icon">🛡️</span>
                    <span>Governance</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-telephony" onclick="switchStudioMode('telephony')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Analytics</span>
                </button>
            </div>

            <!-- Right: Concise Primary Action -->
            <div class="header-right-actions">
                <button class="btn-try-call" onclick="openTestCallModal()" title="Simulate a real call with your agent">
                    <span>📞</span>
                    <span>Test Call</span>
                </button>
            </div>
        </header>"""

css_compact = """
        /* --- Concise Stitch Studio Header --- */
        header.studio-header, body.is-embedded .studio-header {
            padding: 6px 20px !important;
            height: 46px !important;
            min-height: 46px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            background: var(--header-bg) !important;
            border-bottom: 1px solid var(--border) !important;
        }
        .studio-mode-switcher {
            gap: 4px !important;
            padding: 3px !important;
        }
        .mode-tab-btn {
            padding: 5px 12px !important;
            font-size: 0.78rem !important;
        }
        .btn-try-call {
            padding: 6px 14px !important;
            font-size: 0.78rem !important;
        }
"""

for path in files:
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Replace <header class="studio-header">...</header>
    pattern = r'<header class="studio-header">.*?</header>'
    if re.search(pattern, content, flags=re.DOTALL):
        content = re.sub(pattern, concise_header_html, content, count=1, flags=re.DOTALL)
        print(f"Replaced header in {path}")

    if "/* --- Concise Stitch Studio Header --- */" not in content:
        content = content.replace("</style>", css_compact + "\n    </style>")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved concise header to {path}")

