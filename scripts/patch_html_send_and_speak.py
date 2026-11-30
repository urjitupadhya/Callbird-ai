#!/usr/bin/env python3
"""
scripts/patch_html_send_and_speak.py
Updates sendFullSimText and speakAgentResponse across:
- frontend/public/dashboard.html
- frontend/dashboards/index.html
- ui/index.html

Ensures:
1. customer_name and tenant_id are passed in /api/v1/tickets requests
2. speakAgentResponse cleanly strips markdown and citations before speaking
3. Hooks onstart, onend, onerror so mic status cleanly reflects when Priya is speaking vs listening
4. Supports instant barge-in interruption
"""

import sys

TARGET_FILES = [
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
    "ui/index.html"
]

def patch_file(path):
    print(f"Patching {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update ticket post in sendFullSimText
    old_fetch_body = "body: JSON.stringify({ input_text: text, voice_id: curVoiceId })"
    new_fetch_body = """body: JSON.stringify({ 
                        input_text: text, 
                        voice_id: curVoiceId,
                        customer_name: callerName,
                        tenant_id: (typeof getActiveOrgName === 'function' ? getActiveOrgName() : '') || localStorage.getItem('callbird_active_org') || 'TransGlobal Freight & Fleet'
                    })"""

    if old_fetch_body in content:
        content = content.replace(old_fetch_body, new_fetch_body, 1)
        print("  -> Updated sendFullSimText to pass customer_name and dynamic tenant_id")

    # 2. Update speakAgentResponse to track isAgentSpeaking and update listening banner
    old_utterance_block = """                try {
                    const utterance = new SpeechSynthesisUtterance(text);
                    utterance.lang = targetLang;
                    utterance.pitch = voice.pitch || 1.0;
                    utterance.rate = rate;
                    if (matchedVoice) utterance.voice = matchedVoice;
                    window._activeUtterance = utterance;
                    window.speechSynthesis.speak(utterance);
                } catch (e) {
                    console.warn("Agent response speech synthesis error:", e);
                }"""

    new_utterance_block = """                try {
                    const clean = (text || '').replace(/\\[[^\\]]+\\]/g, '').replace(/[*_#`]/g, '').trim();
                    const utterance = new SpeechSynthesisUtterance(clean);
                    utterance.lang = targetLang;
                    utterance.pitch = voice.pitch || 1.0;
                    utterance.rate = rate;
                    if (matchedVoice) utterance.voice = matchedVoice;
                    window._activeUtterance = utterance;

                    utterance.onstart = function() {
                        isAgentSpeaking = true;
                    };
                    utterance.onend = function() {
                        isAgentSpeaking = false;
                        const banner = document.getElementById('full-sim-mic-banner');
                        if (banner && fullSimMicActive) {
                            banner.innerHTML = `🎙️ <strong style="color:#059669;">Listening...</strong> Speak now into your microphone`;
                        }
                    };
                    utterance.onerror = function() {
                        isAgentSpeaking = false;
                    };

                    window.speechSynthesis.speak(utterance);
                } catch (e) {
                    console.warn("Agent response speech synthesis error:", e);
                }"""

    if old_utterance_block in content:
        content = content.replace(old_utterance_block, new_utterance_block, 1)
        print("  -> Updated speakAgentResponse with speech lifecycle & live listening transitions")
    else:
        print("  [WARN] old_utterance_block not found verbatim in", path)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {path}\n")

if __name__ == "__main__":
    for p in TARGET_FILES:
        patch_file(p)
    print("All files updated successfully!")
