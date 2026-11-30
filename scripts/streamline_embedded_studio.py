#!/usr/bin/env python3
"""
Streamline Callbird Studio subheader when embedded inside Next.js console.
Eliminates duplicate Theme, Setup Wizard, and 14-Day Free Trial pills in the sub-header.
"""

import os

files = [
    os.path.abspath("ui/index.html"),
    os.path.abspath("frontend/public/dashboard.html"),
    os.path.abspath("frontend/dashboards/index.html")
]

embedded_css = """
        /* --- Stitch Embedded Studio Refinements --- */
        body.is-embedded .studio-header {
            padding: 8px 20px;
            height: 52px;
            background: rgba(255, 255, 255, 0.98);
            border-bottom: 1px solid var(--border);
        }
        body.is-embedded .studio-header #trial-header-pill,
        body.is-embedded .studio-header .btn-onboarding-pill,
        body.is-embedded .studio-header button[onclick*="openThemeCustomizer"] {
            display: none !important;
        }
        body.is-embedded #studio-sidebar {
            height: 100vh;
        }
"""

embedded_js = """
    // Detect embedded iframe mode to streamline sub-header
    if (window.self !== window.top) {
        document.body.classList.add('is-embedded');
    }
"""

for path in files:
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    if "/* --- Stitch Embedded Studio Refinements --- */" not in content:
        content = content.replace("</style>", embedded_css + "\n    </style>")

    if "document.body.classList.add('is-embedded');" not in content:
        content = content.replace("</script>", embedded_js + "\n    </script>")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {path} with Stitch embedded refinements.")

