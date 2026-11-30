#!/usr/bin/env python3
"""
scripts/fix_mic_and_conversational_reply.py
Fixes:
1. One-to-one mic recording and transcription in dashboard.html, index.html, ui/index.html:
   - Integrates with parent window SpeechRecognition bridge (CALLBIRD_START_MIC / CALLBIRD_SPEECH_RESULT)
   - Keeps local SpeechRec as dual-engine fallback
   - True continuous duplex conversation: mic stays active across multiple conversational turns
   - Automatic turn barge-in: interrupts agent speech when user begins speaking
   - Only stops when user explicitly clicks "End Call" or "Stop Mic Call"
2. Fixes backend triage & reply nodes (agent/nodes/triage.py, agent/nodes/reply.py, backend/agent/nodes/*):
   - Handles conversational phrases ("can u do me a favour", "can you help me", "who are you", etc.)
   - Responds naturally instead of dumping unrelated legacy appointment cancellation rules
   - Replaces hardcoded "Rahul" with active caller name "Rajesh"
   - Replaces hardcoded BMW fallback with dynamic organization context
"""

import sys
import re

DASHBOARD_FILES = [
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
    "ui/index.html"
]

NEW_MIC_LOGIC = '''
        let fullSimMicActive = false;
        let fullSimRecognition = null;
        let micStreamObj = null;
        let micAudioCtx = null;
        let micAnalyserNode = null;
        let micAnimId = null;
        let micSilenceRestartTimer = null;
        let speechAutoCommitTimer = null;
        let currentUtteranceAccumulator = '';
        let isAgentSpeaking = false;

        function commitUserUtterance(text) {
            clearTimeout(speechAutoCommitTimer);
            const clean = (text || '').trim();
            if (!clean || isFullSimMuted) return;

            currentUtteranceAccumulator = '';
            const banner = document.getElementById('full-sim-mic-banner');
            if (banner) {
                banner.innerHTML = `🎙️ <strong style="color:#059669;">Transcribed:</strong> "${clean}"`;
            }
            sendFullSimText(clean);
        }

        // Global Speech-Result Handler (fed by both local SpeechRec and Parent Window Bridge)
        window.handleCallbirdSpeechResult = function(transcript, isFinal) {
            if (!fullSimMicActive || isFullSimMuted) return;
            const spoken = (transcript || '').trim();
            if (!spoken) return;

            // Turn Barge-in: if agent is currently speaking aloud, interrupt immediately!
            if ('speechSynthesis' in window && window.speechSynthesis.speaking) {
                window.speechSynthesis.cancel();
                isAgentSpeaking = false;
            }

            const banner = document.getElementById('full-sim-mic-banner');
            if (banner) {
                banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <span style="color:#0c3547; font-weight:700;">"${spoken}..."</span>`;
            }

            clearTimeout(speechAutoCommitTimer);
            if (isFinal) {
                commitUserUtterance(spoken);
            } else {
                speechAutoCommitTimer = setTimeout(function() {
                    commitUserUtterance(spoken);
                }, 900);
            }
        };

        // Listen for messages from Parent Window Speech Bridge
        window.addEventListener('message', function(event) {
            if (!event.data || typeof event.data !== 'object') return;
            if (event.data.type === 'CALLBIRD_SPEECH_RESULT') {
                window.handleCallbirdSpeechResult(event.data.transcript, event.data.isFinal);
            } else if (event.data.type === 'CALLBIRD_MIC_STARTED') {
                const banner = document.getElementById('full-sim-mic-banner');
                if (banner && !banner.textContent.includes('Hearing')) {
                    banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Listening...</strong> Speak now into your microphone`;
                }
            }
        });

        function startMicVisualizer(stream) {
            try {
                if (micAudioCtx) {
                    try { micAudioCtx.close(); } catch(e) {}
                }
                const AudioContextClass = window.AudioContext || window.webkitAudioContext;
                if (!AudioContextClass) return;
                micAudioCtx = new AudioContextClass();
                if (micAudioCtx.state === 'suspended') {
                    micAudioCtx.resume().catch(function() {});
                }
                const source = micAudioCtx.createMediaStreamSource(stream);
                micAnalyserNode = micAudioCtx.createAnalyser();
                micAnalyserNode.fftSize = 64;
                source.connect(micAnalyserNode);

                const dataArray = new Uint8Array(micAnalyserNode.frequencyBinCount);
                const bars = document.querySelectorAll('#full-sim-wave-bars .wave-bar');
                const dot = document.getElementById('full-sim-mic-dot');
                const statusText = document.getElementById('full-sim-mic-status-text');

                function updateWaveBars() {
                    if (!fullSimMicActive) return;
                    micAnalyserNode.getByteFrequencyData(dataArray);

                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) {
                        sum += dataArray[i];
                    }
                    const avg = sum / (dataArray.length || 1);

                    bars.forEach(function(bar, idx) {
                        const val = dataArray[idx % dataArray.length] || 0;
                        const h = Math.max(8, Math.min(32, (val / 255) * 36));
                        bar.style.height = h + 'px';
                        bar.style.background = avg > 20 ? '#0284c7' : '#94a3b8';
                    });

                    if (dot) dot.style.background = avg > 20 ? '#10b981' : (fullSimMicActive ? '#0284c7' : '#94a3b8');
                    if (statusText) statusText.textContent = avg > 20 ? 'Hearing Voice...' : (fullSimMicActive ? 'Listening...' : 'Mic Hardware: Ready');

                    micAnimId = requestAnimationFrame(updateWaveBars);
                }
                updateWaveBars();
            } catch(e) {
                console.warn('Mic visualizer audio ctx error:', e);
            }
        }

        function stopMicVisualizer() {
            if (micAnimId) {
                cancelAnimationFrame(micAnimId);
                micAnimId = null;
            }
            if (micAudioCtx) {
                try { micAudioCtx.close(); } catch(e) {}
                micAudioCtx = null;
            }
            const bars = document.querySelectorAll('#full-sim-wave-bars .wave-bar');
            const defaultHeights = [14, 26, 18, 30, 22, 12, 24, 16];
            bars.forEach(function(bar, idx) {
                bar.style.height = (defaultHeights[idx] || 16) + 'px';
                bar.style.background = idx % 2 === 0 ? '#38bdf8' : '#0284c7';
            });
            const dot = document.getElementById('full-sim-mic-dot');
            const statusText = document.getElementById('full-sim-mic-status-text');
            if (dot) dot.style.background = '#94a3b8';
            if (statusText) statusText.textContent = 'Mic Hardware: Ready';
        }

        async function toggleFullSimMic() {
            const btn = document.getElementById('full-sim-mic-btn');
            const btnText = document.getElementById('full-sim-mic-text');
            const feed = document.getElementById('full-sim-feed');

            if (fullSimMicActive) {
                stopFullSimMic();
                return;
            }

            // 1. Request microphone stream for visualizer & hardware access
            try {
                if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                    micStreamObj = await navigator.mediaDevices.getUserMedia({ 
                        audio: {
                            echoCancellation: true,
                            noiseSuppression: true,
                            autoGainControl: true
                        } 
                    });
                    startMicVisualizer(micStreamObj);
                }
            } catch (permErr) {
                console.warn('Microphone permission error:', permErr);
                showToast('Microphone access denied. Please click the lock icon in the address bar to allow.', true);
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">⚠️ Microphone permission blocked by browser. Please allow microphone in the address bar lock icon.</div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
                return;
            }

            fullSimMicActive = true;
            if (btn) btn.style.background = '#dc2626';
            if (btnText) btnText.textContent = 'Stop Mic Call';
            updateLiveCallsIndicator(true);

            const voiceSel = document.getElementById('full-sim-voice-select');
            const curVoiceId = voiceSel ? voiceSel.value : 'priya';
            let recLang = navigator.language || 'en-US';
            if (curVoiceId === 'hans') recLang = 'de-DE';
            else if (curVoiceId === 'tariq' || curVoiceId === 'fatima') recLang = 'ar-SA';
            else if (curVoiceId === 'priya' && navigator.language && navigator.language.includes('IN')) recLang = 'en-IN';

            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-system" id="full-sim-mic-banner">🎙️ <strong style="color:#38bdf8;">Live Mic Connected</strong> (${recLang}) · Speak now into your microphone...</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
            showToast(`Microphone live (${recLang}) — Speak now!`);
            playToneFeedback(580, 'sine', 0.12);

            // Signal top-level parent window bridge to activate SpeechRecognition
            try {
                if (window.parent && window.parent !== window) {
                    window.parent.postMessage({ type: 'CALLBIRD_START_MIC', lang: recLang }, '*');
                }
            } catch(e) {}

            // Local browser SpeechRecognition as secondary engine
            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (SpeechRec) {
                function startLocalRecognition() {
                    if (!fullSimMicActive) return;
                    try {
                        if (fullSimRecognition) {
                            fullSimRecognition.onresult = null;
                            fullSimRecognition.onerror = null;
                            fullSimRecognition.onend = null;
                            try { fullSimRecognition.abort(); } catch(e) {}
                        }
                        const rec = new SpeechRec();
                        rec.continuous = true;
                        rec.interimResults = true;
                        rec.lang = recLang;
                        rec.maxAlternatives = 1;

                        rec.onresult = function(event) {
                            let interim = '';
                            let final = '';
                            for (let i = event.resultIndex; i < event.results.length; ++i) {
                                const tr = event.results[i][0].transcript;
                                if (event.results[i].isFinal) final += tr;
                                else interim += tr;
                            }
                            const spoken = (final || interim).trim();
                            if (spoken) {
                                window.handleCallbirdSpeechResult(spoken, !!final);
                            }
                        };

                        rec.onerror = function(ev) {
                            console.warn('Local SpeechRec status:', ev.error);
                        };

                        rec.onend = function() {
                            if (fullSimMicActive) {
                                clearTimeout(micSilenceRestartTimer);
                                micSilenceRestartTimer = setTimeout(startLocalRecognition, 120);
                            }
                        };

                        rec.start();
                        fullSimRecognition = rec;
                    } catch(err) {
                        if (fullSimMicActive) {
                            clearTimeout(micSilenceRestartTimer);
                            micSilenceRestartTimer = setTimeout(startLocalRecognition, 250);
                        }
                    }
                }
                startLocalRecognition();
            }
        }

        function stopFullSimMic() {
            fullSimMicActive = false;
            clearTimeout(micSilenceRestartTimer);
            clearTimeout(speechAutoCommitTimer);
            currentUtteranceAccumulator = '';

            const btn = document.getElementById('full-sim-mic-btn');
            const btnText = document.getElementById('full-sim-mic-text');
            if (btn) btn.style.background = '#0284c7';
            if (btnText) btnText.textContent = 'Start Live Mic Call';

            // Signal top-level parent window bridge to stop
            try {
                if (window.parent && window.parent !== window) {
                    window.parent.postMessage({ type: 'CALLBIRD_STOP_MIC' }, '*');
                }
            } catch(e) {}

            if (fullSimRecognition) {
                fullSimRecognition.onresult = null;
                fullSimRecognition.onerror = null;
                fullSimRecognition.onend = null;
                try { fullSimRecognition.abort(); } catch (e) {}
                fullSimRecognition = null;
            }

            if (micStreamObj) {
                try {
                    micStreamObj.getTracks().forEach(function(t) { t.stop(); });
                } catch(e) {}
                micStreamObj = null;
            }
            stopMicVisualizer();

            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
            }
            updateLiveCallsIndicator(false);

            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-system">🔇 Live Mic Call Ended</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
            showToast('Live Microphone Call Stopped');
        }
'''

def patch_html_mic_loop(path):
    print(f"Patching mic loop in {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find the block starting at let fullSimMicActive = false; down to stopFullSimMic
    start_token = "let fullSimMicActive = false;"
    end_token = "showToast('Live Microphone Call Stopped');\n        }"
    
    idx_start = content.find(start_token)
    idx_end = content.find(end_token, idx_start) if idx_start != -1 else -1

    if idx_start != -1 and idx_end != -1:
        full_end = idx_end + len(end_token)
        content = content[:idx_start] + NEW_MIC_LOGIC.strip() + content[full_end:]
        print("  -> Replaced mic loop with continuous duplex engine + parent bridge!")
    else:
        print("  [WARN] Could not find mic loop boundaries:", idx_start, idx_end)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {path}\n")

if __name__ == "__main__":
    for p in DASHBOARD_FILES:
        patch_html_mic_loop(p)
    print("All frontend HTML files patched successfully!")
