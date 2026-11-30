#!/usr/bin/env python3
"""Fix live microphone recording, transcription, and real-time audio visualizer."""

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

    # 1. Add class="wave-bar" to the waveform bars
    old_wave_markup = """                            <!-- Waveform Bars -->
                            <div style="display: flex; align-items: center; justify-content: center; gap: 4px; height: 32px; margin-top: 12px;">
                                <span style="width: 4px; height: 14px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 26px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 18px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 30px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 22px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 12px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 24px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 16px; background: #0284c7; border-radius: 2px;"></span>
                            </div>"""

    new_wave_markup = """                            <!-- Waveform Bars with Live Audio Reactivity -->
                            <div id="full-sim-wave-bars" style="display: flex; align-items: center; justify-content: center; gap: 4px; height: 32px; margin-top: 12px;">
                                <span class="wave-bar" style="width: 4px; height: 14px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 26px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 18px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 30px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 22px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 12px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 24px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 16px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                            </div>"""

    if old_wave_markup in content:
        content = content.replace(old_wave_markup, new_wave_markup)
        print("  ✓ Updated wave bar markup with IDs and smooth height transitions")

    # 2. Complete overhaul of toggleFullSimMic and speech recognition engine
    mic_engine_code = """        let fullSimMicActive = false;
        let fullSimRecognition = null;
        let micStreamObj = null;
        let micAudioCtx = null;
        let micAnalyserNode = null;
        let micAnimId = null;
        let micSilenceRestartTimer = null;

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
                showToast('Microphone access denied. Please click the lock/camera icon in your address bar and allow Microphone.', true);
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">⚠️ Microphone permission blocked by browser. Please enable microphone access or type your message below.</div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
                return;
            }

            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {
                showToast('Browser Speech Recognition not supported. Try Google Chrome or type below.', true);
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-system">ℹ️ Live Speech-to-Text requires Chrome or Edge. You can type or click the Quick Test Injections below!</div>`;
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
                    let finalTranscript = '';
                    let interimTranscript = '';

                    for (let i = event.resultIndex; i < event.results.length; ++i) {
                        const tr = event.results[i][0].transcript;
                        if (event.results[i].isFinal) {
                            finalTranscript += tr;
                        } else {
                            interimTranscript += tr;
                        }
                    }

                    const banner = document.getElementById('full-sim-mic-banner');
                    if (banner && interimTranscript) {
                        banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <span style="color:#0c3547; font-weight:700;">"${interimTranscript}..."</span>`;
                    }

                    if (finalTranscript.trim()) {
                        // User spoke! Interrupt agent if agent was speaking
                        if (window.speechSynthesis && window.speechSynthesis.speaking) {
                            window.speechSynthesis.cancel();
                        }

                        if (!isFullSimMuted) {
                            if (banner) {
                                banner.innerHTML = `🎙️ <strong style="color:#059669;">Transcribed:</strong> "${finalTranscript.trim()}"`;
                            }
                            sendFullSimText(finalTranscript.trim());
                        }
                    }
                };

                rec.onerror = (ev) => {
                    console.log('SpeechRec status:', ev.error);
                    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') {
                        stopFullSimMic();
                        showToast('Microphone permission denied by browser.', true);
                    }
                };

                rec.onend = () => {
                    // Chrome ends recognition after pauses. Reconnect instantly so mic NEVER stops listening!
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

    # Replace the old toggleFullSimMic and stopFullSimMic blocks
    pattern = r"let fullSimMicActive = false;.*?function stopFullSimMic\(\) \{.*?showToast\('Live Microphone Call Stopped'\);\s+\}"
    content = re.sub(pattern, mic_engine_code, content, flags=re.DOTALL)
    print("  ✓ Replaced toggleFullSimMic with self-healing continuous speech recognition & live VU visualizer")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched!")
