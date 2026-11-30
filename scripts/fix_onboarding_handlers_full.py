#!/usr/bin/env python3
"""
Fully fix Setup Wizard functionality across all dashboards and console page:
1. Inject all required Sarvam Onboarding functions directly into the script block of:
   - frontend/dashboards/index.html
   - frontend/public/dashboard.html
   - ui/index.html
2. Ensure updateSarvamStepperUI, selectSarvamRole, selectSarvamVoice, setAgentPromptExample,
   generateAgentFromPrompt, applyTemplate, openOnboardingWizard, closeOnboardingWizard,
   nextOnboardingStep, and prevOnboardingStep are defined in global scope.
3. In frontend/app/console/page.tsx:
   - When clicking "Setup Wizard ✨", if activeTab === 'vehicle', switch to 'studio' first,
     then dispatch OPEN_ONBOARDING.
"""

import sys

TARGET_HTML = [
    'frontend/dashboards/index.html',
    'frontend/public/dashboard.html',
    'ui/index.html'
]

SARVAM_ONBOARDING_JS_BLOCK = """
    // =========================================================================
    // Callbird AI Studio - Sarvam Split-Screen Onboarding Engine Handlers
    // =========================================================================
    var currentSarvamRole = 'automotive';
    var selectedObVoiceKey = 'priya';
    var currentObStep = 1;

    window.selectSarvamRole = function(cardEl, roleKey, defaultOrgName) {
        document.querySelectorAll('.sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        currentSarvamRole = roleKey;
        var nameInput = document.getElementById('ob-org-name');
        if (nameInput && defaultOrgName) nameInput.value = defaultOrgName;
        if (typeof showToast === 'function') showToast('Configured for ' + (defaultOrgName || roleKey), 'info');
    };

    window.selectSarvamVoice = function(cardEl, voiceKey) {
        document.querySelectorAll('#ob-pane-3 .sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        selectedObVoiceKey = voiceKey;
        var summary = document.getElementById('ob-summary-voice');
        if (summary) summary.textContent = voiceKey.toUpperCase() + ' (Selected)';
        if (typeof showToast === 'function') showToast('Voice set to ' + voiceKey.toUpperCase(), 'info');
    };

    window.setAgentPromptExample = function(type) {
        var ta = document.getElementById('ob-agent-prompt');
        if (!ta) return;
        if (type === 'roadside') {
            ta.value = "Build a 24/7 Roadside Assistance agent for BMW ConnectedDrive. Diagnose battery, tire pressure, and engine alerts, dispatch authorized towing, and enforce our $250 repair ceiling.";
        } else if (type === 'service') {
            ta.value = "Build an Aftersales Service Booking agent that schedules routine maintenance, recall checks, and reserves loaner vehicles with automated calendar sync.";
        } else if (type === 'warranty') {
            ta.value = "Build a Warranty Claims Escrow agent that validates customer VINs, approves repairs under $250, and requests supervisor approval for larger claims.";
        } else if (type === 'ev') {
            ta.value = "Build an EV Fleet Telematics assistant that triages low battery warnings, routes drivers to high-speed DC charging stations, and updates fleet telemetry.";
        }
    };

    window.generateAgentFromPrompt = function() {
        var ta = document.getElementById('ob-agent-prompt');
        var promptText = (ta ? ta.value.trim() : '') || 'Roadside Assistance';
        if (typeof showToast === 'function') showToast('Synthesizing LangGraph agent & AST policies...', 'info');
        setTimeout(function() {
            if (typeof showToast === 'function') showToast('✨ Agent synthesized from description!', 'success');
            goToOnboardingStep(3);
        }, 500);
    };

    window.applyTemplate = function(tplKey, cardEl) {
        document.querySelectorAll('.sarvam-template-card').forEach(function(el) { el.classList.remove('active-template'); });
        if (cardEl) cardEl.classList.add('active-template');
        if (tplKey === 'bmw_roadside') {
            setAgentPromptExample('roadside');
            selectedObVoiceKey = 'priya';
        } else if (tplKey === 'service_booking') {
            setAgentPromptExample('service');
            selectedObVoiceKey = 'rachel';
        } else if (tplKey === 'warranty_escrow') {
            setAgentPromptExample('warranty');
            selectedObVoiceKey = 'hans';
        } else if (tplKey === 'ev_telematics') {
            setAgentPromptExample('ev');
            selectedObVoiceKey = 'tariq';
        }
        if (typeof showToast === 'function') showToast('Applied ' + tplKey.replace('_', ' ') + ' template', 'success');
    };

    window.updateSarvamStepperUI = function() {
        for (var i = 1; i <= 5; i++) {
            var dot = document.getElementById('sarvam-dot-' + i);
            var pane = document.getElementById('ob-pane-' + i);
            if (dot) {
                dot.classList.toggle('active', i === currentObStep);
                dot.classList.toggle('complete', i < currentObStep);
            }
            if (pane) pane.classList.toggle('active', i === currentObStep);
        }
        var lbl = document.getElementById('sarvam-step-label');
        if (lbl) lbl.textContent = 'Step ' + currentObStep + ' of 5';
        var backBtn = document.getElementById('ob-btn-back');
        if (backBtn) backBtn.style.visibility = (currentObStep === 1) ? 'hidden' : 'visible';
        var nextBtn = document.getElementById('ob-btn-next');
        if (nextBtn) {
            if (currentObStep === 5) {
                nextBtn.style.display = 'none';
            } else {
                nextBtn.style.display = 'inline-block';
                nextBtn.textContent = 'Next Step →';
            }
        }
        if (currentObStep === 5) {
            var org = document.getElementById('ob-org-name')?.value || 'BMW ConnectedDrive Concierge';
            var sOrg = document.getElementById('ob-summary-org');
            var sVoice = document.getElementById('ob-summary-voice');
            if (sOrg) sOrg.textContent = org;
            if (sVoice) sVoice.textContent = selectedObVoiceKey.toUpperCase() + ' (Selected)';
        }
    };

    window.openOnboardingWizard = function() {
        console.log('Opening Onboarding Wizard (Split-Screen Mode)...');
        currentObStep = 1;
        if (typeof updateSarvamStepperUI === 'function') updateSarvamStepperUI();
        if (typeof updateOnboardingUI === 'function') updateOnboardingUI();
        var modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
        if (typeof switchStudioMode === 'function') switchStudioMode('onboarding');
        var pane = document.getElementById('pane-onboarding');
        if (pane) {
            pane.style.display = 'block';
            pane.classList.add('active');
        }
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    window.closeOnboardingWizard = function() {
        var modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
        if (typeof switchStudioMode === 'function') switchStudioMode('home');
    };

    window.goToOnboardingStep = function(step) {
        if (step >= 1 && step <= 5) {
            currentObStep = step;
            if (typeof updateSarvamStepperUI === 'function') updateSarvamStepperUI();
            if (typeof updateOnboardingUI === 'function') updateOnboardingUI();
        }
    };

    window.nextOnboardingStep = function() {
        if (currentObStep < 5) {
            currentObStep++;
            if (typeof updateSarvamStepperUI === 'function') updateSarvamStepperUI();
            if (typeof updateOnboardingUI === 'function') updateOnboardingUI();
        } else {
            launchTrialAndTestCall();
        }
    };

    window.prevOnboardingStep = function() {
        if (currentObStep > 1) {
            currentObStep--;
            if (typeof updateSarvamStepperUI === 'function') updateSarvamStepperUI();
            if (typeof updateOnboardingUI === 'function') updateOnboardingUI();
        }
    };
"""

def patch_html_file(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # If SARVAM_ONBOARDING_JS_BLOCK already present, replace it; else insert before </script>
    marker = "// Callbird AI Studio - Sarvam Split-Screen Onboarding Engine Handlers"
    if marker in content:
        # Remove old block up to the next block marker or closing
        start_idx = content.find(marker)
        # find end
        end_idx = content.find("// Detect embedded iframe mode", start_idx)
        if end_idx == -1:
            end_idx = content.find("window.addEventListener('message'", start_idx)
        if end_idx != -1:
            content = content[:start_idx] + SARVAM_ONBOARDING_JS_BLOCK.strip() + "\n\n    " + content[end_idx:]
    else:
        # Insert right before window.addEventListener('message'
        msg_idx = content.find("window.addEventListener('message'")
        if msg_idx != -1:
            content = content[:msg_idx] + SARVAM_ONBOARDING_JS_BLOCK + "\n\n    " + content[msg_idx:]
        else:
            # Insert before </script>
            last_script = content.rfind('</script>')
            content = content[:last_script] + SARVAM_ONBOARDING_JS_BLOCK + "\n    </script>" + content[last_script+9:]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Successfully patched {filepath}")

def patch_console_page():
    fpath = 'frontend/app/console/page.tsx'
    print(f"Patching {fpath}...")
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Update onClick for the 14-Day Free Enterprise Trial Chip
    target_block = """          {/* 14-Day Free Enterprise Trial Chip */}
          <div
            onClick={() => triggerIframeAction('OPEN_ONBOARDING')}"""
    
    replacement_block = """          {/* 14-Day Free Enterprise Trial Chip */}
          <div
            onClick={() => {
              if (activeTab !== 'studio') {
                setActiveTab('studio');
              }
              setTimeout(() => triggerIframeAction('OPEN_ONBOARDING'), 120);
              triggerIframeAction('OPEN_ONBOARDING');
            }}"""

    if target_block in content:
        content = content.replace(target_block, replacement_block)
        print("  ✓ Updated header chip click handler in console/page.tsx")
    else:
        print("  Note: target block already updated or modified in console/page.tsx")

    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Saved {fpath}")

def main():
    for f in TARGET_HTML:
        patch_html_file(f)
    patch_console_page()
    print("Done!")

if __name__ == '__main__':
    main()
