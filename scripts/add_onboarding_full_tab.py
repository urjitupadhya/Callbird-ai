#!/usr/bin/env python3
"""
Add #pane-onboarding as a full-tab view and link openOnboardingWizard() to switchStudioMode('onboarding').
Ensures that neither the virtual phone simulator nor the onboarding wizard ever opens as a popup window.
"""

import re

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

def add_onboarding_pane(path):
    print(f"Adding onboarding pane to {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract the onboarding card content if present
    match = re.search(r'<div class="onboarding-card">([\s\S]*?)</div>\s*</div>\s*<!-- Theme', content)
    if not match:
        print(f"Could not find onboarding card in {path}")
        return

    card_inner = match.group(1)

    onboarding_pane_html = f"""
        <!-- MODE: FULL-TAB GUIDED ONBOARDING (No Popup Modals) -->
        <div class="studio-mode-pane" id="pane-onboarding" style="display: none; padding: 12px 0 32px 0;">
            <div class="onboarding-card" style="max-width: 820px; margin: 0 auto; box-shadow: 0 4px 20px rgba(0,0,0,0.05); border: 1px solid #e2e8f0; border-radius: 16px; background: #ffffff;">
                {card_inner}
            </div>
        </div>
"""

    if 'id="pane-onboarding"' not in content:
        # Insert before pane-simulator
        content = content.replace('<!-- MODE: FULL-TAB VIRTUAL PHONE SIMULATOR', onboarding_pane_html + '\n        <!-- MODE: FULL-TAB VIRTUAL PHONE SIMULATOR')

    # Update openOnboardingWizard to switch to onboarding tab
    old_open_ob = """    function openOnboardingWizard() {
        currentObStep = 1;
        updateOnboardingUI();
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) { modal.style.display = 'none'; } switchStudioMode('home');
    }"""
    
    new_open_ob = """    function openOnboardingWizard() {
        currentObStep = 1;
        updateOnboardingUI();
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
        switchStudioMode('onboarding');
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }"""

    if old_open_ob in content:
        content = content.replace(old_open_ob, new_open_ob)
    else:
        # Regex replacement for openOnboardingWizard
        content = re.sub(
            r'function openOnboardingWizard\(\)\s*\{[\s\S]*?updateOnboardingUI\(\);[\s\S]*?\}',
            """function openOnboardingWizard() {
        currentObStep = 1;
        updateOnboardingUI();
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
        switchStudioMode('onboarding');
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }""",
            content
        )

    # In switchStudioMode, support 'onboarding'
    if "mode === 'onboarding'" not in content:
        content = content.replace(
            "else if (mode === 'simulator') {",
            "else if (mode === 'onboarding') {\n                const navHome = document.getElementById('nav-home');\n                if (navHome) navHome.classList.add('active');\n            } else if (mode === 'simulator') {"
        )

    # Also update auto-onboarding check:
    content = content.replace(
        "if (typeof openOnboardingWizard === 'function') {\n                openOnboardingWizard();\n            }",
        "if (typeof openOnboardingWizard === 'function' && window.location.search.includes('onboard=true')) {\n                openOnboardingWizard();\n            }"
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Successfully processed {path}!")

for p in FILES:
    add_onboarding_pane(p)

print("Done adding full tab onboarding!")

