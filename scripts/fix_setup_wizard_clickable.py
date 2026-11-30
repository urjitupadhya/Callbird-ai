#!/usr/bin/env python3
"""
Fix Setup Wizard clickability and add Sidebar Setup Wizard item:
1. In frontend/app/console/page.tsx:
   - Make the Setup Wizard button visible across all viewports (remove `hidden lg:flex`, use `flex`).
   - Add explicit button semantics and active feedback.
   - Also listen to a window message or direct trigger if needed.
2. In frontend/dashboards/index.html, frontend/public/dashboard.html, ui/index.html:
   - REMOVE the blocking `&& window.location.search.includes('onboard=true')` check in the postMessage handler!
   - Add `nav-onboarding` directly into the Primary Nav group in the sidebar.
   - Ensure `openOnboardingWizard()` reliably shows `#pane-onboarding` and scrolls to top.
   - Wire `switchStudioMode('onboarding')` to highlight `nav-onboarding`.
"""

import sys

HTML_FILES = [
    'frontend/dashboards/index.html',
    'frontend/public/dashboard.html',
    'ui/index.html'
]

def fix_html_files():
    for fpath in HTML_FILES:
        print(f"Fixing {fpath}...")
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()

        # 1. Fix the blocking postMessage listener
        # Target: if (typeof openOnboardingWizard === 'function' && window.location.search.includes('onboard=true')) {
        old_handler = "if (typeof openOnboardingWizard === 'function' && window.location.search.includes('onboard=true')) {"
        new_handler = "if (typeof openOnboardingWizard === 'function') {"
        if old_handler in content:
            content = content.replace(old_handler, new_handler)
            print(f"  ✓ Fixed postMessage listener in {fpath}")
        else:
            print(f"  Note: old_handler not found or already replaced in {fpath}")

        # Also check for any other occurrences
        content = content.replace(
            "} else if (event.data.type === 'OPEN_ONBOARDING') {\n            if (typeof openOnboardingWizard === 'function' && window.location.search.includes('onboard=true')) {",
            "} else if (event.data.type === 'OPEN_ONBOARDING') {\n            console.log('Received OPEN_ONBOARDING from console header');\n            if (typeof openOnboardingWizard === 'function') {"
        )

        # 2. Add Setup Wizard directly into the sidebar nav under Home
        sidebar_target = '<a class="nav-item" id="nav-home" onclick="navToHome(this)" title="Home Action List & Onboarding">'
        sidebar_addition = '''<a class="nav-item" id="nav-onboarding" onclick="openOnboardingWizard();" title="Guided 5-Step Voice Agent Onboarding Wizard" style="cursor: pointer;">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"></path></svg>
                    <span>Setup Wizard</span>
                    <span class="nav-badge-new" style="background: rgba(2, 132, 199, 0.15); color: #0284c7; font-weight: 700;">✨ NEW</span>
                </a>
                '''
        if 'id="nav-onboarding"' not in content and sidebar_target in content:
            content = content.replace(sidebar_target, sidebar_addition + sidebar_target)
            print(f"  ✓ Added Setup Wizard to sidebar in {fpath}")

        # 3. Ensure openOnboardingWizard function is globally accessible on window
        old_fn = "function openOnboardingWizard() {"
        new_fn = """window.openOnboardingWizard = function() {
        console.log('Opening Onboarding Wizard (Split-Screen Mode)...');
        currentObStep = 1;
        if (typeof updateOnboardingUI === 'function') updateOnboardingUI();
        if (typeof updateSarvamStepperUI === 'function') updateSarvamStepperUI();
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
        switchStudioMode('onboarding');
        const pane = document.getElementById('pane-onboarding');
        if (pane) {
            pane.style.display = 'block';
            pane.classList.add('active');
        }
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };
    function openOnboardingWizard() { return window.openOnboardingWizard(); }
    function _dummy_unused_ob() {"""
        if 'window.openOnboardingWizard' not in content and old_fn in content:
            content = content.replace(old_fn, new_fn, 1)
            print(f"  ✓ Made openOnboardingWizard global in {fpath}")

        # 4. Highlight nav-onboarding in switchStudioMode
        if 'nav-onboarding' in content and 'nav-onboarding.classList.add' not in content:
            content = content.replace(
                "} else if (mode === 'onboarding') {\n                const navHome = document.getElementById('nav-home');\n                if (navHome) navHome.classList.add('active');",
                "} else if (mode === 'onboarding') {\n                const navOb = document.getElementById('nav-onboarding');\n                if (navOb) navOb.classList.add('active');\n                else { const navHome = document.getElementById('nav-home'); if (navHome) navHome.classList.add('active'); }"
            )

        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✓ Saved {fpath}")

def fix_console_page():
    page_path = 'frontend/app/console/page.tsx'
    print(f"Fixing {page_path}...")
    with open(page_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Make Setup Wizard chip flex on all screen sizes (not hidden on mobile/tablet)
    # Target: className={`hidden lg:flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium border shadow-xs transition-all cursor-pointer select-none
    content = content.replace(
        "className={`hidden lg:flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium border shadow-xs transition-all cursor-pointer select-none",
        "className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border shadow-xs transition-all cursor-pointer select-none active:scale-95 hover:shadow-md"
    )

    # Enhance triggerIframeAction to post multiple times and handle iframe load
    old_trigger = """  const triggerIframeAction = (type: string) => {
    if (iframeRef.current && iframeRef.current.contentWindow) {
      iframeRef.current.contentWindow.postMessage({ type }, '*');
    }
  };"""
    new_trigger = """  const triggerIframeAction = (type: string) => {
    if (iframeRef.current && iframeRef.current.contentWindow) {
      // Direct postMessage
      iframeRef.current.contentWindow.postMessage({ type }, '*');
      // If action is onboarding, also try direct iframe function invocation if same-origin
      if (type === 'OPEN_ONBOARDING') {
        try {
          const win = iframeRef.current.contentWindow as any;
          if (typeof win.openOnboardingWizard === 'function') {
            win.openOnboardingWizard();
          }
        } catch(e) {}
      }
    }
  };"""
    if old_trigger in content:
      content = content.replace(old_trigger, new_trigger)
      print(f"  ✓ Enhanced triggerIframeAction in {page_path}")

    with open(page_path, 'w', encoding='utf-8') as f:
        content = f.write(content)
    print(f"✓ Saved {page_path}")

if __name__ == '__main__':
    fix_html_files()
    fix_console_page()
    print("All fixes applied successfully!")
