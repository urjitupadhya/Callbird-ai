#!/usr/bin/env python3
"""
Retheme Callbird Voice Studio & Enterprise Console from green/emerald to Blue & White
matching the official Callbird marketing site design system:
- Deep Callbird Navy: #0c3547
- Vibrant Sky/Electric Blue: #0284c7 (rgb: 2, 132, 199)
- Pure White: #ffffff
- Clean Cool Slate Canvas: #f8fafc
- Cool Gray/Slate Borders: #e2e8f0, #cbd5e1
- Text Main: #0c3547
- Text Muted: #475569
- Text Faint: #64748b
- ZERO green!
"""

import os
import re

ui_path = os.path.abspath("ui/index.html")
dest_path = os.path.abspath("frontend/public/dashboard.html")
dash_path = os.path.abspath("frontend/dashboards/index.html")

with open(ui_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update Root CSS Variables in :root
root_old = """:root {
            --bg-canvas: #f7f9f5;
            --bg-sidebar: #ffffff;
            --bg-card: #ffffff;
            --bg-card-subtle: #f2f6f0;
            --bg-input: #ffffff;
            --border: #e2ece0;
            --border-subtle: #edf3ec;
            --border-focus: #257c52;
            --text-main: #14281e;
            --text-muted: #4b6656;
            --text-faint: #587461;
            --accent-primary: #257c52;
            --accent-secondary: #34d399;
            --accent-tertiary: #b45309;
            --accent-pink: #257c52;
            --accent-blue: #257c52;
            --accent-mint: #34d399;
            --accent-indigo: #1b5e3b;
            --accent-emerald: #257c52;
            --accent-amber: #b45309;
            --accent-rose: #e11d48;
            --card-shadow: 0 2px 8px -2px rgba(20, 40, 30, 0.04), 0 4px 16px -4px rgba(20, 40, 30, 0.03);
            --header-bg: rgba(255, 255, 255, 0.94);
            --font: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            --font-headline: 'Epilogue', Georgia, -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
        }"""

root_new = """:root {
            --bg-canvas: #f8fafc;
            --bg-sidebar: #ffffff;
            --bg-card: #ffffff;
            --bg-card-subtle: #f1f5f9;
            --bg-input: #ffffff;
            --border: #e2e8f0;
            --border-subtle: #f1f5f9;
            --border-focus: #0284c7;
            --text-main: #0c3547;
            --text-muted: #475569;
            --text-faint: #64748b;
            --accent-primary: #0c3547;
            --accent-secondary: #0284c7;
            --accent-tertiary: #b45309;
            --accent-pink: #0284c7;
            --accent-blue: #0284c7;
            --accent-mint: #0284c7;
            --accent-indigo: #0c3547;
            --accent-emerald: #0284c7;
            --accent-amber: #b45309;
            --accent-rose: #e11d48;
            --card-shadow: 0 2px 8px -2px rgba(12, 53, 71, 0.06), 0 4px 16px -4px rgba(12, 53, 71, 0.04);
            --header-bg: rgba(255, 255, 255, 0.96);
            --font: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            --font-headline: 'Epilogue', Georgia, -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
        }"""

if root_old in content:
    content = content.replace(root_old, root_new)

# 2. Update brand badge, pulse dot, and nav active items
replacements = [
    # Brand badge gradient
    ("background: linear-gradient(135deg, #10b981 0%, #059669 100%);", "background: linear-gradient(135deg, #0c3547 0%, #0284c7 100%);"),
    # Pulse dot
    ("background: #10b981;\n            box-shadow: 0 0 8px #10b981;", "background: #0284c7;\n            box-shadow: 0 0 8px #0284c7;"),
    ("background: #10b981;", "background: #0284c7;"),
    ("box-shadow: 0 0 8px #10b981;", "box-shadow: 0 0 8px #0284c7;"),
    # Nav item active
    ("background: linear-gradient(90deg, rgba(16, 185, 129, 0.14) 0%, rgba(16, 185, 129, 0.03) 100%);\n            color: #34d399;\n            font-weight: 600;\n            border-left: 3px solid #10b981;\n            box-shadow: inset 1px 0 0 rgba(16, 185, 129, 0.2);",
     "background: linear-gradient(90deg, rgba(2, 132, 199, 0.12) 0%, rgba(2, 132, 199, 0.02) 100%);\n            color: #0284c7;\n            font-weight: 600;\n            border-left: 3px solid #0284c7;\n            box-shadow: inset 1px 0 0 rgba(2, 132, 199, 0.2);"),
    (".nav-item:hover svg {\n            stroke: #34d399;\n        }", ".nav-item:hover svg {\n            stroke: #0284c7;\n        }"),
    (".nav-item.active svg {\n            stroke: #34d399;\n        }", ".nav-item.active svg {\n            stroke: #0284c7;\n        }"),
    # Nav badge new
    ("background: rgba(16, 185, 129, 0.16);\n            color: #34d399;\n            font-size: 0.65rem;\n            padding: 2px 7px;\n            border-radius: 999px;\n            font-weight: 700;\n            border: 1px solid rgba(16, 185, 129, 0.3);",
     "background: rgba(2, 132, 199, 0.1);\n            color: #0284c7;\n            font-size: 0.65rem;\n            padding: 2px 7px;\n            border-radius: 999px;\n            font-weight: 700;\n            border: 1px solid rgba(2, 132, 199, 0.25);"),
    # Agent avatar
    ("style=\"background: linear-gradient(135deg, #10b981, #059669); color: #fff;\"", "style=\"background: linear-gradient(135deg, #0c3547, #0284c7); color: #fff;\""),
    # Try call button
    ("background: linear-gradient(135deg, #10b981, #059669);", "background: #0c3547;"),
    # Phone simulator Speak / Send button
    ("style=\"background: #257c52;", "style=\"background: #0c3547;"),
    ("background: #257c52;", "background: #0c3547;"),
    # Replace all remaining emerald / mint green hexes
    ("#10b981", "#0284c7"),
    ("#059669", "#0369a1"),
    ("#34d399", "#0284c7"),
    ("#257c52", "#0c3547"),
    ("#065f46", "#0c3547"),
    ("#a7f3d0", "#bae6fd"),
    ("rgba(16, 185, 129,", "rgba(2, 132, 199,"),
    ("rgba(37, 124, 82,", "rgba(12, 53, 71,"),
    # Greenish canvas / card
    ("#f7f9f5", "#f8fafc"),
    ("#f2f6f0", "#f1f5f9"),
    ("#e2ece0", "#e2e8f0"),
    ("#edf3ec", "#f1f5f9"),
    ("#14281e", "#0c3547"),
    ("#4b6656", "#475569"),
    ("#587461", "#64748b")
]

for old, new in replacements:
    content = content.replace(old, new)

# Write back to ui/index.html and frontend/public/dashboard.html
with open(ui_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"Updated {ui_path} with Blue & White theme.")

with open(dest_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"Updated {dest_path} with Blue & White theme.")

with open(dash_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"Updated {dash_path} with Blue & White theme.")
