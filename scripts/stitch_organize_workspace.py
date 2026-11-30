#!/usr/bin/env python3
"""
Stitch Enterprise Minimalism Refinements for Callbird Studio:
1. Increase .content-container max-width to 1440px (Stitch standard)
2. Fix .studio-header sticky positioning so it never cuts off
3. Remove redundant .active-voice-hero block to eliminate duplicate Priya
4. Organize Search and Filters into a high-density, compact Stitch toolbar
5. Optimize Phone Simulator with Stitch 8pt spacing rhythm
"""

import os
import re

files = [
    os.path.abspath("ui/index.html"),
    os.path.abspath("frontend/public/dashboard.html"),
    os.path.abspath("frontend/dashboards/index.html")
]

stitch_css = """
        /* --- Stitch Enterprise Layout Overrides (1440px Grid) --- */
        .content-container {
            max-width: 1440px !important;
            margin: 0 auto !important;
            width: 100% !important;
            padding: 16px 24px !important;
            gap: 16px !important;
        }

        header.studio-header {
            position: sticky !important;
            top: 0 !important;
            z-index: 100 !important;
            background: #ffffff !important;
            border-bottom: 1px solid var(--border) !important;
            box-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.04) !important;
        }
        [data-theme="dark"] header.studio-header {
            background: #0a1220 !important;
        }

        /* 2-Column Voice Card Grid for High Density */
        .voice-studio-grid {
            display: grid !important;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)) !important;
            gap: 12px !important;
        }

        .voice-card {
            margin-bottom: 0 !important;
            border-radius: 10px !important;
            border: 1px solid var(--border) !important;
            transition: all 0.15s ease !important;
        }
        .voice-card:hover {
            border-color: var(--border-focus) !important;
            box-shadow: 0 4px 12px rgba(12, 53, 71, 0.06) !important;
        }
        .voice-card.selected {
            border-color: #0284c7 !important;
            box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.25) !important;
        }

        /* Compact Search & Filter Toolbar */
        .voice-studio-controls-bar {
            background: var(--bg-card-subtle) !important;
            border: 1px solid var(--border) !important;
            border-radius: 10px !important;
            padding: 10px 14px !important;
            gap: 8px !important;
        }

        .filter-pill-btn, .filter-btn {
            padding: 4px 10px !important;
            font-size: 0.74rem !important;
            border-radius: 6px !important;
        }

        /* Phone Simulator Refinements */
        #tour-simulator {
            border-radius: 12px !important;
            border: 1px solid var(--border) !important;
            box-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.03) !important;
        }
        #tour-simulator .card-header {
            padding: 12px 16px !important;
        }
        #tour-simulator .card-body {
            padding: 14px 16px !important;
        }
        .sim-feed {
            max-height: 220px !important;
            min-height: 160px !important;
        }
"""

for path in files:
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Remove redundant .active-voice-hero block
    hero_pattern = r'<!-- Active Voice Hero Card with Live Waveform Visualizer -->.*?</div>\s*</div>\s*</div>'
    if re.search(hero_pattern, content, flags=re.DOTALL):
        content = re.sub(hero_pattern, '<!-- Active Voice Banner Replaced with Stitch High-Density Card -->', content, count=1, flags=re.DOTALL)
        print(f"Removed redundant active voice hero from {path}")

    # 2. Inject Stitch layout CSS
    if "/* --- Stitch Enterprise Layout Overrides (1440px Grid) --- */" not in content:
        content = content.replace("</style>", stitch_css + "\n    </style>")
        print(f"Added Stitch layout CSS to {path}")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {path}")

