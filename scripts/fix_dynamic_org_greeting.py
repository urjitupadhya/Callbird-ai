#!/usr/bin/env python3
"""Dynamically use the user's selected organization across all greetings and simulator views."""

import re

FILES = [
    "frontend/dashboards/index.html",
    "frontend/public/dashboard.html",
    "ui/index.html"
]

def patch_file(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add getActiveOrgName helper and updateSimulatorOrgBadge function
    org_helper_code = """    // Dynamic Organization & Brand Context Resolver
    window.getActiveOrgName = function() {
        try {
            const trial = JSON.parse(localStorage.getItem('callbird_trial_org') || '{}');
            if (trial && trial.orgName && trial.orgName.trim()) return trial.orgName.trim();
        } catch(e) {}
        const localOrg = localStorage.getItem('callbird_active_org');
        if (localOrg && localOrg.trim()) return localOrg.trim();
        const inputVal = document.getElementById('ob-org-name')?.value?.trim();
        if (inputVal) return inputVal;
        return 'Callbird Support';
    };

    window.updateSimulatorOrgBadge = function(orgName) {
        const name = (orgName || window.getActiveOrgName()).trim();
        const callerSub = document.querySelector('#full-sim-caller-name + div');
        if (callerSub) {
            callerSub.textContent = '+1 (555) 019-2834 · ' + name;
        }
        const summaryOrg = document.getElementById('ob-summary-org');
        if (summaryOrg) summaryOrg.textContent = name;
    };"""

    # 2. Update selectSarvamRole to persist selected organization and update simulator
    old_select_role = """    window.selectSarvamRole = function(cardEl, roleKey, defaultOrgName) {
        document.querySelectorAll('.sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        currentSarvamRole = roleKey;
        var nameInput = document.getElementById('ob-org-name');
        if (nameInput && defaultOrgName) nameInput.value = defaultOrgName;
        if (typeof showToast === 'function') showToast('Configured for ' + (defaultOrgName || roleKey), 'info');
    };"""

    new_select_role = """    window.selectSarvamRole = function(cardEl, roleKey, defaultOrgName) {
        document.querySelectorAll('.sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        currentSarvamRole = roleKey;
        var nameInput = document.getElementById('ob-org-name');
        if (nameInput && defaultOrgName) {
            nameInput.value = defaultOrgName;
        }
        try {
            localStorage.setItem('callbird_active_org', defaultOrgName || 'Callbird Support');
            localStorage.setItem('callbird_active_role', roleKey);
        } catch(e) {}
        if (typeof updateSimulatorOrgBadge === 'function') {
            updateSimulatorOrgBadge(defaultOrgName);
        }
        if (typeof showToast === 'function') showToast('Brand updated: ' + (defaultOrgName || roleKey), 'info');
    };"""

    if old_select_role in content:
        content = content.replace(old_select_role, org_helper_code + "\n\n" + new_select_role)
        print("  ✓ Added dynamic org resolver and updated selectSarvamRole")
    else:
        # If already patched or variation exists
        pattern = r"window\.selectSarvamRole = function\(cardEl, roleKey, defaultOrgName\) \{.*?\};"
        content = re.sub(pattern, org_helper_code + "\n\n" + new_select_role, content, flags=re.DOTALL)
        print("  ✓ Regex updated selectSarvamRole")

    # 3. In launchTrialAndTestCall, save organization and update simulator
    pattern_launch = r"(const orgName = document\.getElementById\('ob-org-name'\)\?\.value\.trim\(\) \|\| ')([^']+)'"
    content = re.sub(pattern_launch, r"\1Acme Corporation'", content)

    # Ensure localStorage stores active org on launch
    old_local_store = "localStorage.setItem('callbird_onboarding_completed', 'true');"
    new_local_store = "localStorage.setItem('callbird_onboarding_completed', 'true');\n            localStorage.setItem('callbird_active_org', orgName);\n            if (typeof updateSimulatorOrgBadge === 'function') updateSimulatorOrgBadge(orgName);"
    if old_local_store in content and "localStorage.setItem('callbird_active_org', orgName);" not in content:
        content = content.replace(old_local_store, new_local_store)
        print("  ✓ Persisted active org in launchTrialAndTestCall")

    # 4. Make Simulator greetings dynamically use activeOrg instead of hardcoded BMW
    old_greetings = """            // Agent speaks greeting aloud immediately
            const greetings = {
                'priya': "Hello! Thanks for calling Callbird BMW ConnectedDrive support. I am Priya, your vehicle service assistant. How can I help you today?",
                'rachel': "Hello! Thanks for calling Callbird BMW ConnectedDrive support. I'm Rachel. How can I assist with your vehicle today?",
                'hans': "Guten Tag! Willkommen beim BMW Kundenservice. Hier ist Hans. Wie kann ich Ihnen behilflich sein?",
                'tariq': "Hello! Welcome to Callbird service desk. I am Tariq. How may I assist you today?",
                'marcus': "Good day. Marcus speaking from executive desk support. How may I direct your call?"
            };"""

    new_greetings = """            // Agent speaks greeting aloud dynamically customized to selected organization
            const activeOrg = (typeof getActiveOrgName === 'function' ? getActiveOrgName() : null) || localStorage.getItem('callbird_active_org') || document.getElementById('ob-org-name')?.value?.trim() || 'Callbird Support';
            const greetings = {
                'priya': "Hello! Thanks for calling " + activeOrg + ". I am Priya, your AI service assistant. How can I help you today?",
                'rachel': "Hello! Thanks for calling " + activeOrg + ". I'm Rachel. How can I assist you today?",
                'hans': "Guten Tag! Willkommen bei " + activeOrg + ". Hier ist Hans. Wie kann ich Ihnen behilflich sein?",
                'tariq': "Hello! Welcome to " + activeOrg + " service desk. I am Tariq. How may I assist you today?",
                'marcus': "Good day. Marcus speaking from " + activeOrg + ". How may I direct your call?",
                'fatima': "Welcome to " + activeOrg + ". I am Fatima. How may I help you today?"
            };"""

    if old_greetings in content:
        content = content.replace(old_greetings, new_greetings)
        print("  ✓ Replaced hardcoded BMW greetings with dynamic organization greetings")
    else:
        # Regex replacement if whitespace differs
        pattern_g = r"const greetings = \{\s+'priya':.*?marcus':.*?\};"
        content = re.sub(pattern_g, new_greetings.strip(), content, flags=re.DOTALL)
        print("  ✓ Regex replaced hardcoded greetings")

    # 5. When voice dropdown changes in simulator, update active persona and greeting
    old_voice_change = """        function onFullSimVoiceChange(voiceId) {
            if (typeof selectVoice === 'function') {
                selectVoice(voiceId);
            }
            const voice = (typeof VOICE_CATALOG !== 'undefined' ? VOICE_CATALOG.find(v => v.id === voiceId) : null) || { name: voiceId, recommended: 'Custom' };
            const badge = document.getElementById('full-sim-agent-badge');
            if (badge) badge.textContent = `Connected to ${voice.name} (${voice.recommended || 'AI Support'})`;
        }"""

    new_voice_change = """        function onFullSimVoiceChange(voiceId) {
            if (typeof selectVoice === 'function') {
                selectVoice(voiceId);
            }
            selectedObVoiceKey = voiceId;
            activeVoiceId = voiceId;
            const voice = (typeof VOICE_CATALOG !== 'undefined' ? VOICE_CATALOG.find(v => v.id === voiceId) : null) || { name: voiceId, recommended: 'Custom' };
            const badge = document.getElementById('full-sim-agent-badge');
            if (badge) badge.textContent = `Connected to ${voice.name} (${voice.recommended || 'AI Support'})`;
            if (typeof showToast === 'function') showToast('Voice persona switched to ' + voice.name, 'info');
        }"""

    if old_voice_change in content:
        content = content.replace(old_voice_change, new_voice_change)
        print("  ✓ Updated onFullSimVoiceChange to sync active voice persona")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched for dynamic brand greetings!")
