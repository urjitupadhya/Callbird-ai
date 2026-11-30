#!/usr/bin/env python3
"""Fix call timer continuing to run after ending call and unify call termination."""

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

    # 1. Update initial timer display in HTML from '00:24' to '00:00'
    content = content.replace(
        '<div style="font-size: 1.8rem; font-weight: 800; font-family: var(--font-mono); letter-spacing: 2px;" id="full-sim-timer">\n                                00:24\n                            </div>',
        '<div style="font-size: 1.8rem; font-weight: 800; font-family: var(--font-mono); letter-spacing: 2px;" id="full-sim-timer">\n                                00:00\n                            </div>'
    )
    content = content.replace(
        'id="full-sim-timer">\n                                00:24',
        'id="full-sim-timer">\n                                00:00'
    )

    # 2. Stop the auto-starting timer on page load
    old_timer_init = """        let fullSimTimerSec = 24;
        let fullSimTimerInterval = null;
        let isFullSimMuted = false;

        function startFullSimTimer() {
            if (fullSimTimerInterval) clearInterval(fullSimTimerInterval);
            fullSimTimerInterval = setInterval(() => {
                fullSimTimerSec++;
                const mins = String(Math.floor(fullSimTimerSec / 60)).padStart(2, '0');
                const secs = String(fullSimTimerSec % 60).padStart(2, '0');
                const timerEl = document.getElementById('full-sim-timer');
                if (timerEl) timerEl.textContent = `${mins}:${secs}`;
            }, 1000);
        }
        startFullSimTimer();"""

    new_timer_init = """        let fullSimTimerSec = 0;
        let fullSimTimerInterval = null;
        let isFullSimMuted = false;

        function startFullSimTimer() {
            if (fullSimTimerInterval) clearInterval(fullSimTimerInterval);
            if (typeof liveCallTimerId !== 'undefined' && liveCallTimerId) {
                clearInterval(liveCallTimerId);
                liveCallTimerId = null;
            }
            fullSimTimerSec = 0;
            const timerEl = document.getElementById('full-sim-timer');
            if (timerEl) timerEl.textContent = '00:00';

            fullSimTimerInterval = setInterval(() => {
                fullSimTimerSec++;
                const mins = String(Math.floor(fullSimTimerSec / 60)).padStart(2, '0');
                const secs = String(fullSimTimerSec % 60).padStart(2, '0');
                if (timerEl) timerEl.textContent = `${mins}:${secs}`;
            }, 1000);
        }
        // Do not auto-start on load; starts only when user clicks 'Start Live Call'"""

    if old_timer_init in content:
        content = content.replace(old_timer_init, new_timer_init)
        print("  ✓ Removed auto-starting timer on page load")

    # 3. Make endFullSimCall forward to endLiveSimulatorCall
    old_end_full_sim = """        function endFullSimCall() {
            stopFullSimMic();
            if (fullSimTimerInterval) {
                clearInterval(fullSimTimerInterval);
                fullSimTimerInterval = null;
            }
            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-system">📵 [Call Terminated by User] · Merkle Digest Committed: <span style="color:#0284c7; font-weight:700;">0x9b4f...a17c</span> ✓</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
        }"""

    new_end_full_sim = """        function endFullSimCall() {
            if (typeof endLiveSimulatorCall === 'function') {
                endLiveSimulatorCall();
            } else {
                stopFullSimMic();
                if (fullSimTimerInterval) {
                    clearInterval(fullSimTimerInterval);
                    fullSimTimerInterval = null;
                }
                if (typeof liveCallTimerId !== 'undefined' && liveCallTimerId) {
                    clearInterval(liveCallTimerId);
                    liveCallTimerId = null;
                }
                const callBtn = document.getElementById('full-sim-call-toggle-btn');
                if (callBtn) {
                    callBtn.style.background = '#059669';
                    callBtn.innerHTML = '<span>📞</span><span>Start Live Call</span>';
                }
                const feed = document.getElementById('full-sim-feed');
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">📵 [Call Terminated by User] · Merkle Digest Committed: <span style="color:#0284c7; font-weight:700;">0x9b4f...a17c</span> ✓</div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
            }
        }"""

    if old_end_full_sim in content:
        content = content.replace(old_end_full_sim, new_end_full_sim)
        print("  ✓ Unified endFullSimCall with endLiveSimulatorCall")

    # 4. In endLiveSimulatorCall, clear ALL timer intervals and stop all speech/mic
    old_end_live = """    window.endLiveSimulatorCall = function() {
        stopRingbackTone();
        if (liveCallTimerId) { clearInterval(liveCallTimerId); liveCallTimerId = null; }
        liveCallState = 'IDLE';"""

    new_end_live = """    window.endLiveSimulatorCall = function() {
        stopRingbackTone();
        // Clear all possible timer intervals
        if (typeof liveCallTimerId !== 'undefined' && liveCallTimerId) {
            clearInterval(liveCallTimerId);
            liveCallTimerId = null;
        }
        if (typeof fullSimTimerInterval !== 'undefined' && fullSimTimerInterval) {
            clearInterval(fullSimTimerInterval);
            fullSimTimerInterval = null;
        }
        liveCallState = 'IDLE';"""

    if old_end_live in content:
        content = content.replace(old_end_live, new_end_live)
        print("  ✓ Guaranteed all timer intervals cleared in endLiveSimulatorCall")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched!")
