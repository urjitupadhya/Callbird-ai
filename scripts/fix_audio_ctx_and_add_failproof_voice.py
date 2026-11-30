#!/usr/bin/env python3
"""Resume AudioContext, add visual mic diagnostics and failproof caller speech."""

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

    # 1. Resume AudioContext in startMicVisualizer
    old_start_vis = """                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                micAudioCtx = new AudioCtx();
                const source = micAudioCtx.createMediaStreamSource(stream);"""

    new_start_vis = """                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                micAudioCtx = new AudioCtx();
                if (micAudioCtx.state === 'suspended') {
                    micAudioCtx.resume().catch(e => console.warn('micAudioCtx resume error:', e));
                }
                const source = micAudioCtx.createMediaStreamSource(stream);"""

    if old_start_vis in content:
        content = content.replace(old_start_vis, new_start_vis)
        print("  ✓ Added micAudioCtx.resume() to startMicVisualizer")

    # 2. Also ensure toggleLiveSimulatorCall resumes micAudioCtx and unlocks AudioContext
    old_toggle_live = """    window.toggleLiveSimulatorCall = function() {
        getAudioContext();
        if (liveCallState === 'CONNECTED' || liveCallState === 'RINGING') {"""

    new_toggle_live = """    window.toggleLiveSimulatorCall = function() {
        if (typeof getAudioContext === 'function') getAudioContext();
        if (typeof micAudioCtx !== 'undefined' && micAudioCtx && micAudioCtx.state === 'suspended') {
            micAudioCtx.resume().catch(e => {});
        }
        if (liveCallState === 'CONNECTED' || liveCallState === 'RINGING') {"""

    if old_toggle_live in content:
        content = content.replace(old_toggle_live, new_toggle_live)
        print("  ✓ Updated toggleLiveSimulatorCall with micAudioCtx resume")

    # 3. Add visible error reporting in rec.onerror
    old_rec_error = """                rec.onerror = (ev) => {
                    console.log('SpeechRec error:', ev.error);
                    const banner = document.getElementById('full-sim-mic-banner');
                    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#ef4444;">Microphone blocked by Chrome:</strong> Click lock icon in address bar to allow Microphone.`;
                        stopFullSimMic();
                        showToast('Microphone blocked by browser. Please allow in address bar.', true);
                    } else if (ev.error === 'network') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#f59e0b;">Speech server unreachable:</strong> You can type or click the Quick Test Injections below!`;
                    }
                };"""

    new_rec_error = """                rec.onerror = (ev) => {
                    console.warn('SpeechRec error status:', ev.error);
                    const banner = document.getElementById('full-sim-mic-banner');
                    const feed = document.getElementById('full-sim-feed');
                    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#ef4444;">Microphone Blocked:</strong> Click the tune/lock icon in your address bar to Allow Microphone.`;
                        if (feed) {
                            feed.innerHTML += `<div class="sim-bubble sim-system" style="border-left: 3px solid #ef4444;">⚠️ <strong>Microphone Permission Blocked:</strong> Chrome blocked mic access. Please click the icon next to the URL in your address bar, toggle <em>Microphone: Allow</em>, and refresh. You can also tap the Quick Injections below!</div>`;
                            feed.scrollTop = feed.scrollHeight;
                        }
                        stopFullSimMic();
                        showToast('Microphone permission blocked by browser.', true);
                    } else if (ev.error === 'network') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#f59e0b;">Google Speech Cloud Offline:</strong> Cloud speech engine unreachable. Use Quick Injections or type below!`;
                        if (feed && !document.getElementById('full-sim-net-err')) {
                            feed.innerHTML += `<div id="full-sim-net-err" class="sim-bubble sim-system" style="border-left: 3px solid #f59e0b;">ℹ️ <strong>Google Cloud Speech Network Error:</strong> Chrome's cloud speech service is unreachable on your network. Tap any of the <strong>⚡ Quick Test Injections</strong> below to speak to Priya!</div>`;
                            feed.scrollTop = feed.scrollHeight;
                        }
                    }
                };"""

    if old_rec_error in content:
        content = content.replace(old_rec_error, new_rec_error)
        print("  ✓ Added explicit in-stream error reporting for mic/network issues")

    # 4. Enhance injectFullSimQuery to speak aloud as caller if desired
    old_inject = """        function injectFullSimQuery(q) {
            const input = document.getElementById('full-sim-input');
            if (input) {
                input.value = q;
                sendFullSimMessage();
            }
        }"""

    new_inject = """        function injectFullSimQuery(q) {
            const input = document.getElementById('full-sim-input');
            if (input) {
                input.value = q;
            }
            sendFullSimText(q);
        }"""

    if old_inject in content:
        content = content.replace(old_inject, new_inject)
        print("  ✓ Streamlined injectFullSimQuery")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched!")
