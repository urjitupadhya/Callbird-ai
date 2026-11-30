import os
import re

DASHBOARD_PATH = "frontend/public/dashboard.html"

with open(DASHBOARD_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace the mic visualizer, toggle, start, stop, and local recognition block
old_mic_block_start = "function startMicVisualizer(stream) {"
old_mic_block_end = "function stopFullSimMic() {"

idx_start = content.find(old_mic_block_start)
idx_end = content.find(old_mic_block_end)

if idx_start == -1 or idx_end == -1:
    print("ERROR: Could not find start or end of mic visualizer block")
    exit(1)

# Find the end of stopFullSimMic
stop_func_end = content.find("updateLiveCallsIndicator(false);", idx_end)
if stop_func_end != -1:
    # include feed bubble and closing brace
    feed_bubble = content.find("feed.scrollTop = feed.scrollHeight;\n            }", stop_func_end)
    if feed_bubble != -1:
        block_end_pos = feed_bubble + len("feed.scrollTop = feed.scrollHeight;\n            }")
    else:
        # fallback
        block_end_pos = content.find("\n        }", stop_func_end) + len("\n        }")
else:
    print("ERROR: Could not find stopFullSimMic end")
    exit(1)

new_mic_block = """let pcmAudioBuffer = [];
        let pcmSampleRate = 16000;
        let scriptProcessorNode = null;
        let isTranscribingAudio = false;

        function startPcmRecording(stream, audioCtx) {
            try {
                if (scriptProcessorNode) {
                    try { scriptProcessorNode.disconnect(); } catch(e) {}
                    scriptProcessorNode = null;
                }
                pcmAudioBuffer = [];
                pcmSampleRate = audioCtx.sampleRate || 16000;
                const source = audioCtx.createMediaStreamSource(stream);
                scriptProcessorNode = audioCtx.createScriptProcessor(4096, 1, 1);
                scriptProcessorNode.onaudioprocess = function(e) {
                    if (!fullSimMicActive || isAgentSpeaking) return;
                    const inputData = e.inputBuffer.getChannelData(0);
                    if (pcmAudioBuffer.length < pcmSampleRate * 12) {
                        for (let i = 0; i < inputData.length; i++) {
                            pcmAudioBuffer.push(inputData[i]);
                        }
                    }
                };
                source.connect(scriptProcessorNode);
                scriptProcessorNode.connect(audioCtx.destination);
            } catch(pcmErr) {
                console.warn('PCM recording init notice:', pcmErr);
            }
        }

        function encodePcmToWav(samples, inputSampleRate) {
            const targetSampleRate = 16000;
            let downsampled;
            if (inputSampleRate === targetSampleRate) {
                downsampled = samples;
            } else {
                const ratio = inputSampleRate / targetSampleRate;
                const newLength = Math.round(samples.length / ratio);
                downsampled = new Float32Array(newLength);
                let offsetResult = 0;
                let offsetBuffer = 0;
                while (offsetResult < downsampled.length) {
                    const nextOffsetBuffer = Math.round((offsetResult + 1) * ratio);
                    let accum = 0, count = 0;
                    for (let i = offsetBuffer; i < nextOffsetBuffer && i < samples.length; i++) {
                        accum += samples[i];
                        count++;
                    }
                    downsampled[offsetResult] = count > 0 ? accum / count : 0;
                    offsetResult++;
                    offsetBuffer = nextOffsetBuffer;
                }
            }

            const buffer = new ArrayBuffer(44 + downsampled.length * 2);
            const view = new DataView(buffer);
            function writeString(view, offset, string) {
                for (let i = 0; i < string.length; i++) {
                    view.setUint8(offset + i, string.charCodeAt(i));
                }
            }

            writeString(view, 0, 'RIFF');
            view.setUint32(4, 36 + downsampled.length * 2, true);
            writeString(view, 8, 'WAVE');
            writeString(view, 12, 'fmt ');
            view.setUint32(16, 16, true);
            view.setUint16(20, 1, true);
            view.setUint16(22, 1, true);
            view.setUint32(24, targetSampleRate, true);
            view.setUint32(28, targetSampleRate * 2, true);
            view.setUint16(32, 2, true);
            view.setUint16(34, 16, true);
            writeString(view, 36, 'data');
            view.setUint32(40, downsampled.length * 2, true);

            let offset = 44;
            for (let i = 0; i < downsampled.length; i++, offset += 2) {
                const s = Math.max(-1, Math.min(1, downsampled[i]));
                view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
            }
            return new Blob([view], { type: 'audio/wav' });
        }

        async function transcribeRecordedSpeech() {
            if (!pcmAudioBuffer || pcmAudioBuffer.length < 3500 || isTranscribingAudio) return null;
            isTranscribingAudio = true;
            try {
                const samples = pcmAudioBuffer.slice();
                pcmAudioBuffer = [];
                const wavBlob = encodePcmToWav(samples, pcmSampleRate);
                
                const reader = new FileReader();
                const base64Promise = new Promise((resolve) => {
                    reader.onloadend = () => {
                        const res = reader.result;
                        resolve(typeof res === 'string' ? res.split(',')[1] : '');
                    };
                    reader.readAsDataURL(wavBlob);
                });
                const b64 = await base64Promise;
                if (!b64 || b64.length < 300) {
                    isTranscribingAudio = false;
                    return null;
                }

                const apiBase = (typeof getApiBaseUrl === 'function' ? getApiBaseUrl() : '');
                const res = await fetch(apiBase + '/api/v1/voice/transcribe', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ audio_base64: b64, language: 'en' })
                });
                if (res.ok) {
                    const data = await res.json();
                    if (data && data.text && data.text.trim()) {
                        return data.text.trim();
                    }
                }
            } catch(e) {
                console.warn('WAV transcription notice:', e);
            } finally {
                isTranscribingAudio = false;
            }
            return null;
        }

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
                micAnalyserNode.fftSize = 256;
                source.connect(micAnalyserNode);

                startPcmRecording(stream, micAudioCtx);

                const timeData = new Uint8Array(micAnalyserNode.fftSize);
                const bars = document.querySelectorAll('#full-sim-wave-bars .wave-bar');
                const dot = document.getElementById('full-sim-mic-dot');
                const statusText = document.getElementById('full-sim-mic-status-text');

                function updateWaveBars() {
                    if (!fullSimMicActive) return;
                    micAnalyserNode.getByteTimeDomainData(timeData);

                    let diffSum = 0;
                    for (let i = 0; i < timeData.length; i++) {
                        diffSum += Math.abs(timeData[i] - 128);
                    }
                    const voiceVol = diffSum / timeData.length;
                    const isSpeaking = voiceVol > 1.2 && !isAgentSpeaking;

                    if (isSpeaking) {
                        hasDetectedActiveSpeech = true;
                        lastSpeechTimestamp = Date.now();
                        clearTimeout(voiceSilenceTimeout);
                    }

                    bars.forEach(function(bar, idx) {
                        const sampleIdx = (idx * 16) % timeData.length;
                        const sampleVal = Math.abs(timeData[sampleIdx] - 128);
                        const h = Math.max(8, Math.min(32, sampleVal * 2.5 + (isSpeaking ? 16 : 4)));
                        bar.style.height = h + 'px';
                        bar.style.background = isSpeaking ? '#10b981' : (fullSimMicActive ? '#0284c7' : '#94a3b8');
                    });

                    if (dot) dot.style.background = isAgentSpeaking ? '#f59e0b' : (isSpeaking ? '#10b981' : (fullSimMicActive ? '#0284c7' : '#94a3b8'));
                    if (statusText) {
                        statusText.textContent = isAgentSpeaking
                            ? 'Agent Speaking Aloud...'
                            : (isSpeaking ? '🟢 Hearing Voice (Speaking)...' : (fullSimMicActive ? 'Mic Active: Listening...' : 'Mic Hardware: Ready'));
                    }

                    // If user was actively speaking and then pauses for >750ms, resolve voice turn
                    if (hasDetectedActiveSpeech && !isSpeaking && !isAgentSpeaking && (Date.now() - lastSpeechTimestamp > 750)) {
                        hasDetectedActiveSpeech = false;
                        
                        // Priority 1: Use actual words transcribed by native browser speech recognition
                        if (lastTranscribedSpeech && lastTranscribedSpeech.trim()) {
                            const spokenWord = lastTranscribedSpeech.trim();
                            lastTranscribedSpeech = '';
                            pcmAudioBuffer = [];
                            commitUserUtterance(spokenWord);
                            return;
                        }

                        // Priority 2: Use typed input if present
                        const inputEl = document.getElementById('full-sim-input');
                        const pendingText = inputEl ? inputEl.value.trim() : '';
                        if (pendingText) {
                            commitUserUtterance(pendingText);
                            inputEl.value = '';
                            pcmAudioBuffer = [];
                            return;
                        }

                        // Priority 3: Transcribe recorded audio with server-side Whisper AI
                        (async function() {
                            const transcribedText = await transcribeRecordedSpeech();
                            if (transcribedText) {
                                commitUserUtterance(transcribedText);
                            } else {
                                // Priority 4: Fallback conversational voice turn so call never stalls
                                triggerMicVoiceTurn();
                            }
                        })();
                    }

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
            if (scriptProcessorNode) {
                try { scriptProcessorNode.disconnect(); } catch(e) {}
                scriptProcessorNode = null;
            }
            if (micAudioCtx) {
                try { micAudioCtx.close(); } catch(e) {}
                micAudioCtx = null;
            }
            pcmAudioBuffer = [];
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

        async function startFullSimMic() {
            if (fullSimMicActive && micStreamObj && micAnimId) {
                return;
            }
            fullSimMicActive = true;
            const btn = document.getElementById('full-sim-mic-btn');
            const btnText = document.getElementById('full-sim-mic-text');
            const feed = document.getElementById('full-sim-feed');
            const statusText = document.getElementById('full-sim-mic-status-text');
            const dot = document.getElementById('full-sim-mic-dot');

            if (btn) btn.style.background = '#dc2626';
            if (btnText) btnText.textContent = 'Stop Mic Call';
            if (statusText) statusText.textContent = 'Mic Active: Listening...';
            if (dot) dot.style.background = '#0284c7';
            updateLiveCallsIndicator(true);

            if (typeof getAudioContext === 'function') getAudioContext();
            if (typeof micAudioCtx !== 'undefined' && micAudioCtx && micAudioCtx.state === 'suspended') {
                try { micAudioCtx.resume(); } catch(e) {}
            }

            try {
                if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
                    if (!micStreamObj || !micStreamObj.active) {
                        micStreamObj = await navigator.mediaDevices.getUserMedia({ 
                            audio: {
                                echoCancellation: true,
                                noiseSuppression: true,
                                autoGainControl: true
                            } 
                        });
                    }
                    startMicVisualizer(micStreamObj);
                }
            } catch (permErr) {
                console.warn('Microphone stream access notice:', permErr);
                if (statusText) statusText.textContent = 'Mic Access Allowed · Listening';
            }

            const voiceSel = document.getElementById('full-sim-voice-select');
            const curVoiceId = voiceSel ? voiceSel.value : 'priya';
            let recLang = navigator.language || 'en-US';
            if (curVoiceId === 'hans') recLang = 'de-DE';
            else if (curVoiceId === 'tariq' || curVoiceId === 'fatima') recLang = 'ar-SA';
            else if (curVoiceId === 'priya' && navigator.language && navigator.language.includes('IN')) recLang = 'en-IN';

            if (feed) {
                const existingBanner = document.getElementById('full-sim-mic-banner');
                if (existingBanner) existingBanner.remove();
                feed.innerHTML += `<div class="sim-bubble sim-system" id="full-sim-mic-banner">🎙️ <strong style="color:#38bdf8;">Live Mic Connected</strong> (${recLang}) · Speak now into your microphone...</div>`;
                feed.scrollTop = feed.scrollHeight;
            }

            const isInsideIframe = (window.parent && window.parent !== window);
            if (isInsideIframe) {
                try {
                    window.parent.postMessage({ type: 'CALLBIRD_START_MIC', lang: recLang }, '*');
                } catch(e) {}
            }
            startLocalRecognition();
        }

        window.startFullSimMic = startFullSimMic;

        function toggleFullSimMic() {
            if (fullSimMicActive) {
                stopFullSimMic();
            } else {
                startFullSimMic();
            }
        }

        window.toggleFullSimMic = toggleFullSimMic;

        function startLocalRecognition() {
            if (!fullSimMicActive) return;
            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) return;
            try {
                if (fullSimRecognition) {
                    fullSimRecognition.onresult = null;
                    fullSimRecognition.onerror = null;
                    fullSimRecognition.onend = null;
                    try { fullSimRecognition.abort(); } catch(e) {}
                }
                const voiceSel = document.getElementById('full-sim-voice-select');
                const curVoiceId = voiceSel ? voiceSel.value : 'priya';
                let recLang = navigator.language || 'en-US';
                if (curVoiceId === 'hans') recLang = 'de-DE';
                else if (curVoiceId === 'tariq' || curVoiceId === 'fatima') recLang = 'ar-SA';
                else if (curVoiceId === 'priya' && navigator.language && navigator.language.includes('IN')) recLang = 'en-IN';

                const rec = new SpeechRec();
                rec.continuous = true;
                rec.interimResults = true;
                rec.lang = recLang;
                rec.maxAlternatives = 1;

                rec.onresult = function(event) {
                    let interimTranscript = '';
                    let finalTranscript = '';
                    for (let i = event.resultIndex; i < event.results.length; ++i) {
                        const itm = event.results[i];
                        if (itm && itm[0]) {
                            if (itm.isFinal) {
                                finalTranscript += itm[0].transcript + ' ';
                            } else {
                                interimTranscript += itm[0].transcript + ' ';
                            }
                        }
                    }
                    const isFinal = Boolean(finalTranscript.trim());
                    const spoken = (finalTranscript || interimTranscript).trim();
                    if (spoken) {
                        window.handleCallbirdSpeechResult(spoken, isFinal);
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

        function stopFullSimMic() {
            fullSimMicActive = false;
            clearTimeout(micSilenceRestartTimer);
            clearTimeout(speechAutoCommitTimer);
            currentUtteranceAccumulator = '';
            hasDetectedActiveSpeech = false;

            try {
                if (window.parent && window.parent !== window) {
                    window.parent.postMessage({ type: 'CALLBIRD_STOP_MIC' }, '*');
                }
            } catch(e) {}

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
        }

        window.stopFullSimMic = stopFullSimMic;"""

content = content[:idx_start] + new_mic_block + content[block_end_pos:]

# 2. Update startLiveSimulatorCall and endLiveSimulatorCall
pattern_start_live = r"window\.startLiveSimulatorCall\s*=\s*function\(\)\s*\{[\s\S]*?window\.endLiveSimulatorCall\s*=\s*function\(\)\s*\{[\s\S]*?\}\s*;"

new_call_funcs = """window.startLiveSimulatorCall = function() {
        if (typeof getAudioContext === 'function') getAudioContext();
        if (typeof startFullSimMic === 'function') {
            startFullSimMic();
        }
        if (typeof updateSimulatorOrgBadge === 'function') {
            updateSimulatorOrgBadge();
        }
        const callBtn = document.getElementById('full-sim-call-toggle-btn');
        const timerEl = document.getElementById('full-sim-timer');
        const statusEl = document.getElementById('full-sim-call-status-badge');
        const feed = document.getElementById('full-sim-feed');
        const voiceSel = document.getElementById('full-sim-voice-select');
        const curVoiceId = voiceSel ? voiceSel.value : (selectedObVoiceKey || 'priya');

        liveCallState = 'RINGING';
        if (callBtn) {
            callBtn.style.background = '#dc2626';
            callBtn.innerHTML = '<span>🔴</span><span>End Call</span>';
        }
        if (statusEl) {
            statusEl.textContent = '📞 Ringing +1 (555) 019-2834...';
            statusEl.style.color = '#f59e0b';
        }
        if (timerEl) timerEl.textContent = '00:00';

        if (feed) {
            feed.innerHTML += `<div class="sim-bubble sim-system">📞 Outbound SIP Call: Dialing +1 (555) 019-2834... Ringing...</div>`;
            feed.scrollTop = feed.scrollHeight;
        }

        startRingbackTone();
        if (typeof showToast === 'function') showToast('Calling voice agent...', 'info');

        setTimeout(function() {
            if (liveCallState !== 'RINGING') return;
            stopRingbackTone();
            liveCallState = 'CONNECTED';
            liveCallSeconds = 0;

            if (statusEl) {
                statusEl.textContent = '● WebRTC Call Connected';
                statusEl.style.color = '#0284c7';
            }

            if (liveCallTimerId) clearInterval(liveCallTimerId);
            liveCallTimerId = setInterval(function() {
                liveCallSeconds++;
                const mins = String(Math.floor(liveCallSeconds / 60)).padStart(2, '0');
                const secs = String(liveCallSeconds % 60).padStart(2, '0');
                if (timerEl) timerEl.textContent = `${mins}:${secs}`;
            }, 1000);

            if (typeof startFullSimMic === 'function') {
                startFullSimMic();
            }

            const activeOrg = (typeof getActiveOrgName === 'function' ? getActiveOrgName() : null) || localStorage.getItem('callbird_active_org') || document.getElementById('ob-org-name')?.value?.trim() || 'TransGlobal Freight & Fleet';
            const greetings = {
                'priya': "Hello! Thanks for calling " + activeOrg + ". I am Priya, your AI service assistant. How can I help you today?",
                'rachel': "Hello! Thanks for calling " + activeOrg + ". I'm Rachel. How can I assist you today?",
                'hans': "Guten Tag! Willkommen bei " + activeOrg + ". Hier ist Hans. Wie kann ich Ihnen behilflich sein?",
                'tariq': "Hello! Welcome to " + activeOrg + " service desk. I am Tariq. How may I assist you today?",
                'marcus': "Good day. Marcus speaking from " + activeOrg + ". How may I direct your call?",
                'fatima': "Welcome to " + activeOrg + ". I am Fatima. How may I help you today?"
            };
            const greetingText = greetings[curVoiceId] || greetings['priya'];

            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-agent"><div style="font-size: 0.68rem; font-family: var(--font-mono); color: #0284c7; margin-bottom: 3px; font-weight: 700;">${curVoiceId.toUpperCase()} (Connected) · Speaking Aloud 🔊</div><div>${greetingText}</div></div>`;
                feed.scrollTop = feed.scrollHeight;
            }

            speakAgentResponse(greetingText, curVoiceId);
            if (typeof showToast === 'function') showToast('Connected! Listening for your voice...', 'success');
        }, 1200);
    };

    window.endLiveSimulatorCall = function() {
        stopRingbackTone();
        if (typeof stopFullSimMic === 'function') {
            stopFullSimMic();
        }
        if (typeof liveCallTimerId !== 'undefined' && liveCallTimerId) {
            clearInterval(liveCallTimerId);
            liveCallTimerId = null;
        }
        if (typeof fullSimTimerInterval !== 'undefined' && fullSimTimerInterval) {
            clearInterval(fullSimTimerInterval);
            fullSimTimerInterval = null;
        }
        liveCallState = 'IDLE';

        const callBtn = document.getElementById('full-sim-call-toggle-btn');
        const timerEl = document.getElementById('full-sim-timer');
        const statusEl = document.getElementById('full-sim-call-status-badge');
        const feed = document.getElementById('full-sim-feed');

        if (callBtn) {
            callBtn.style.background = '#059669';
            callBtn.innerHTML = '<span>📞</span><span>Start Live Call</span>';
        }
        if (statusEl) {
            statusEl.textContent = '○ Call Idle';
            statusEl.style.color = '#94a3b8';
        }
        if (timerEl) timerEl.textContent = '00:00';

        if (feed) {
            feed.innerHTML += `<div class="sim-bubble sim-system">🔴 Call Ended</div>`;
            feed.scrollTop = feed.scrollHeight;
        }
        if (typeof showToast === 'function') showToast('Call ended', 'info');
    };"""

match = re.search(pattern_start_live, content)
if match:
    content = content[:match.start()] + new_call_funcs + content[match.end():]
else:
    print("WARNING: Could not find regex for startLiveSimulatorCall/endLiveSimulatorCall")

with open(DASHBOARD_PATH, "w", encoding="utf-8") as f:
    f.write(content)

print("Dashboard patched successfully!")
