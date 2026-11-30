#!/usr/bin/env python3
"""Implement bulletproof conversational turn-taking auto-submit speech engine."""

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

    # Self-healing Speech Engine with auto-submit on pause (handles both interim and final speech)
    new_mic_engine = """        let fullSimMicActive = false;
        let fullSimRecognition = null;
        let micStreamObj = null;
        let micAudioCtx = null;
        let micAnalyserNode = null;
        let micAnimId = null;
        let micSilenceRestartTimer = null;
        let speechAutoCommitTimer = null;
        let currentUtteranceAccumulator = '';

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

        function startMicVisualizer(stream) {
            try {
                if (micAudioCtx) {
                    try { micAudioCtx.close(); } catch(e) {}
                }
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                micAudioCtx = new AudioCtx();
                const source = micAudioCtx.createMediaStreamSource(stream);
                micAnalyserNode = micAudioCtx.createAnalyser();
                micAnalyserNode.fftSize = 32;
                source.connect(micAnalyserNode);

                const dataArray = new Uint8Array(micAnalyserNode.frequencyBinCount);
                const bars = document.querySelectorAll('#full-sim-wave-bars .wave-bar');

                function updateWave() {
                    if (!fullSimMicActive) return;
                    micAnimId = requestAnimationFrame(updateWave);
                    micAnalyserNode.getByteFrequencyData(dataArray);

                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
                    const avg = Math.round(sum / dataArray.length);

                    const dot = document.getElementById('full-sim-mic-dot');
                    const statusText = document.getElementById('full-sim-mic-status-text');

                    if (avg > 15) {
                        if (dot) dot.style.background = '#38bdf8';
                        if (statusText) statusText.innerHTML = `<strong style="color:#38bdf8;">🎙️ Speaking Detected (${avg}%)</strong>`;
                    } else {
                        if (dot) dot.style.background = '#059669';
                        if (statusText) statusText.innerHTML = `<span style="color:#059669;">● Mic Live · Listening</span>`;
                    }

                    bars.forEach((bar, idx) => {
                        const val = dataArray[idx % dataArray.length] || 0;
                        const h = Math.max(6, Math.min(32, (val / 255) * 36 + 6));
                        bar.style.height = h + 'px';
                        if (val > 25) {
                            bar.style.background = '#38bdf8';
                        } else {
                            bar.style.background = idx % 2 === 0 ? '#38bdf8' : '#0284c7';
                        }
                    });
                }
                updateWave();
            } catch(e) {
                console.warn('startMicVisualizer error:', e);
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
            bars.forEach((bar, idx) => {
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

            // 1. Request and retain microphone stream for live volume & speech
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
                showToast('Microphone access denied. Please allow microphone access in your address bar.', true);
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">⚠️ Microphone permission blocked by browser. Please click the lock icon in the address bar to allow Microphone, or use the Speak/Send bar below.</div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
                return;
            }

            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {
                showToast('Speech recognition not supported in this browser. You can type or use Quick Injections below!', true);
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">ℹ️ Speech-to-Text requires Chrome or Edge. You can type or click the Quick Test Injections below to hear voice replies!</div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
                return;
            }

            fullSimMicActive = true;
            if (btn) btn.style.background = '#dc2626';
            if (btnText) btnText.textContent = 'Stop Mic Call';
            updateLiveCallsIndicator(true);

            // Universal language detection (matches user's system + selected voice)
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

            // Self-Healing Continuous Speech Recognition Manager
            function startNewRecognitionInstance() {
                if (!fullSimMicActive) return;

                try {
                    if (fullSimRecognition) {
                        fullSimRecognition.onresult = null;
                        fullSimRecognition.onerror = null;
                        fullSimRecognition.onend = null;
                        try { fullSimRecognition.abort(); } catch(e) {}
                    }
                } catch(e) {}

                const rec = new SpeechRec();
                rec.continuous = true;
                rec.interimResults = true;
                rec.lang = recLang;
                rec.maxAlternatives = 1;

                rec.onstart = () => {
                    const banner = document.getElementById('full-sim-mic-banner');
                    if (banner && !banner.textContent.includes('Hearing')) {
                        banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Listening...</strong> Speak now into your microphone`;
                    }
                };

                rec.onresult = (event) => {
                    let interim = '';
                    for (let i = event.resultIndex; i < event.results.length; ++i) {
                        const tr = event.results[i][0].transcript;
                        if (event.results[i].isFinal) {
                            currentUtteranceAccumulator = (currentUtteranceAccumulator + ' ' + tr).trim();
                        } else {
                            interim += tr;
                        }
                    }

                    const liveSpokenText = (currentUtteranceAccumulator + ' ' + interim).trim();

                    const banner = document.getElementById('full-sim-mic-banner');
                    if (banner && liveSpokenText) {
                        banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <span style="color:#0c3547; font-weight:700;">"${liveSpokenText}..."</span>`;
                    }

                    // Interrupt agent speech when user speaks
                    if (liveSpokenText && window.speechSynthesis && window.speechSynthesis.speaking) {
                        window.speechSynthesis.cancel();
                    }

                    // Conversational pause commit: after 1000ms silence, submit utterance to agent
                    clearTimeout(speechAutoCommitTimer);
                    if (liveSpokenText) {
                        speechAutoCommitTimer = setTimeout(() => {
                            commitUserUtterance(liveSpokenText);
                        }, 1000);
                    }
                };

                rec.onerror = (ev) => {
                    console.log('SpeechRec error:', ev.error);
                    const banner = document.getElementById('full-sim-mic-banner');
                    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#ef4444;">Microphone blocked by Chrome:</strong> Click lock icon in address bar to allow Microphone.`;
                        stopFullSimMic();
                        showToast('Microphone blocked by browser. Please allow in address bar.', true);
                    } else if (ev.error === 'network') {
                        if (banner) banner.innerHTML = `⚠️ <strong style="color:#f59e0b;">Speech server unreachable:</strong> You can type or click the Quick Test Injections below!`;
                    }
                };

                rec.onend = () => {
                    // If an utterance was accumulating when recognition ended, commit it now
                    if (currentUtteranceAccumulator.trim()) {
                        commitUserUtterance(currentUtteranceAccumulator.trim());
                    }
                    if (fullSimMicActive) {
                        clearTimeout(micSilenceRestartTimer);
                        micSilenceRestartTimer = setTimeout(startNewRecognitionInstance, 120);
                    }
                };

                try {
                    rec.start();
                    fullSimRecognition = rec;
                } catch(err) {
                    console.warn('SpeechRec start error:', err);
                    if (fullSimMicActive) {
                        clearTimeout(micSilenceRestartTimer);
                        micSilenceRestartTimer = setTimeout(startNewRecognitionInstance, 250);
                    }
                }
            }

            startNewRecognitionInstance();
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

            if (fullSimRecognition) {
                fullSimRecognition.onresult = null;
                fullSimRecognition.onerror = null;
                fullSimRecognition.onend = null;
                try { fullSimRecognition.abort(); } catch (e) {}
                fullSimRecognition = null;
            }

            if (micStreamObj) {
                try {
                    micStreamObj.getTracks().forEach(t => t.stop());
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
                feed.innerHTML += `<div class="sim-bubble sim-system">🔇 Live Mic Call Paused / Ended</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
            showToast('Live Microphone Call Stopped');
        }"""

    # Replace the existing toggleFullSimMic and stopFullSimMic code
    pattern = r"let fullSimMicActive = false;.*?function stopFullSimMic\(\) \{.*?showToast\('Live Microphone Call Stopped'\);\s+\}"
    content = re.sub(pattern, new_mic_engine, content, flags=re.DOTALL)
    print("  ✓ Replaced speech engine with conversational auto-commit turn-taking")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched!")
