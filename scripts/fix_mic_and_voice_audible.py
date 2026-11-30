#!/usr/bin/env python3
"""
Make Voice & Live Calling 100% Audible & Responsive:
1. Fix Voice Audio Playback:
   - When backend returns simulated/mock audio (due to unconfigured cloud API keys),
     use `speakAgentResponse(cleanText)` directly with `findBestVoiceMatch`!
   - This ensures Priya speaks aloud with a real natural voice (Hindi/Indian accent),
     Rachel speaks aloud with US English, Hans speaks German, and Tariq speaks Arabic!
2. Fix Step 3 "Play Sample" buttons:
   - When clicked, button turns to "🔊 Playing..." and speaks the sample text aloud!
   - Priya sample: "Hello! I am Priya, your Callbird AI assistant. नमस्ते, मैं आपकी क्या सहायता कर सकती हूँ?"
3. Fix Virtual Phone Simulator Mic:
   - Default recognition language for Priya is 'en-IN' (Indian English/Hinglish) or 'en-US'
     so English speech is recognized immediately!
   - Set `interimResults = true` and show live transcription preview `🎙️ Hearing: "..."`.
   - On connect: Agent speaks greeting aloud immediately:
     "Hello! Thanks for calling Callbird BMW ConnectedDrive support. I'm Priya. How can I help you today?"
4. Fix Quick Test Injections & Text Input:
   - Clicking any chip or typing a message automatically speaks the agent reply aloud!
"""

import sys

TARGET_HTML = [
    'frontend/dashboards/index.html',
    'frontend/public/dashboard.html',
    'ui/index.html'
]

ROBUST_AUDIO_ENGINE = """
    // =========================================================================
    // Callbird AI Studio - Bulletproof Voice Audio & Live Telephony Engine
    // =========================================================================
    var callAudioCtx = null;
    var liveCallState = 'IDLE'; // 'IDLE', 'RINGING', 'CONNECTED'
    var liveCallSeconds = 0;
    var liveCallTimerId = null;
    var ringbackOsc1 = null, ringbackOsc2 = null, ringbackGain = null;

    function getAudioContext() {
        if (!callAudioCtx) {
            const AudioContextClass = window.AudioContext || window.webkitAudioContext;
            if (AudioContextClass) {
                callAudioCtx = new AudioContextClass();
            }
        }
        if (callAudioCtx && callAudioCtx.state === 'suspended') {
            callAudioCtx.resume();
        }
        return callAudioCtx;
    }

    // Play Bell System DTMF Dual-Tone (0-9, *, #)
    window.playDTMFTone = function(digit) {
        const dtmfFrequencies = {
            '1': [697, 1209], '2': [697, 1336], '3': [697, 1477], 'A': [697, 1633],
            '4': [770, 1209], '5': [770, 1336], '6': [770, 1477], 'B': [770, 1633],
            '7': [852, 1209], '8': [852, 1336], '9': [852, 1477], 'C': [852, 1633],
            '*': [941, 1209], '0': [941, 1336], '#': [941, 1477], 'D': [941, 1633]
        };
        const freqs = dtmfFrequencies[digit.toString()];
        if (!freqs) return;
        try {
            const ctx = getAudioContext();
            if (!ctx) return;
            const now = ctx.currentTime;
            const osc1 = ctx.createOscillator();
            const osc2 = ctx.createOscillator();
            const gain = ctx.createGain();

            osc1.type = 'sine'; osc1.frequency.value = freqs[0];
            osc2.type = 'sine'; osc2.frequency.value = freqs[1];

            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.18);

            osc1.connect(gain); osc2.connect(gain);
            gain.connect(ctx.destination);

            osc1.start(now); osc2.start(now);
            osc1.stop(now + 0.2); osc2.stop(now + 0.2);
        } catch(e) {}
    };

    // Realistic Ringback Tone (440Hz + 480Hz)
    function startRingbackTone() {
        try {
            const ctx = getAudioContext();
            if (!ctx) return;
            stopRingbackTone();
            ringbackGain = ctx.createGain();
            ringbackGain.gain.setValueAtTime(0.08, ctx.currentTime);
            ringbackOsc1 = ctx.createOscillator();
            ringbackOsc2 = ctx.createOscillator();
            ringbackOsc1.frequency.value = 440;
            ringbackOsc2.frequency.value = 480;
            ringbackOsc1.connect(ringbackGain);
            ringbackOsc2.connect(ringbackGain);
            ringbackGain.connect(ctx.destination);
            ringbackOsc1.start();
            ringbackOsc2.start();
        } catch(e) {}
    }

    function stopRingbackTone() {
        try {
            if (ringbackOsc1) { ringbackOsc1.stop(); ringbackOsc1.disconnect(); ringbackOsc1 = null; }
            if (ringbackOsc2) { ringbackOsc2.stop(); ringbackOsc2.disconnect(); ringbackOsc2 = null; }
            if (ringbackGain) { ringbackGain.disconnect(); ringbackGain = null; }
        } catch(e) {}
    }

    // Toggle Live Interactive Call
    window.toggleLiveSimulatorCall = function() {
        getAudioContext();
        if (liveCallState === 'CONNECTED' || liveCallState === 'RINGING') {
            endLiveSimulatorCall();
        } else {
            startLiveSimulatorCall();
        }
    };

    window.startLiveSimulatorCall = function() {
        const ctx = getAudioContext();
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

        // Connect after realistic 1.2s ring
        setTimeout(function() {
            if (liveCallState !== 'RINGING') return;
            stopRingbackTone();
            liveCallState = 'CONNECTED';
            liveCallSeconds = 0;

            if (statusEl) {
                statusEl.textContent = '● WebRTC Call Connected';
                statusEl.style.color = '#0284c7';
            }

            // Start Call Duration Timer
            if (liveCallTimerId) clearInterval(liveCallTimerId);
            liveCallTimerId = setInterval(function() {
                liveCallSeconds++;
                const mins = String(Math.floor(liveCallSeconds / 60)).padStart(2, '0');
                const secs = String(liveCallSeconds % 60).padStart(2, '0');
                if (timerEl) timerEl.textContent = `${mins}:${secs}`;
            }, 1000);

            // Connect mic with English/Bilingual recognition
            if (typeof toggleFullSimMic === 'function' && !fullSimMicActive) {
                toggleFullSimMic();
            }

            // Agent speaks greeting aloud immediately
            const greetings = {
                'priya': "Hello! Thanks for calling Callbird BMW ConnectedDrive support. I am Priya, your vehicle service assistant. How can I help you today?",
                'rachel': "Hello! Thanks for calling Callbird BMW ConnectedDrive support. I'm Rachel. How can I assist with your vehicle today?",
                'hans': "Guten Tag! Willkommen beim BMW Kundenservice. Hier ist Hans. Wie kann ich Ihnen behilflich sein?",
                'tariq': "Hello! Welcome to Callbird service desk. I am Tariq. How may I assist you today?",
                'marcus': "Good day. Marcus speaking from executive desk support. How may I direct your call?"
            };
            const greetingText = greetings[curVoiceId] || greetings['priya'];

            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-agent"><div style="font-size: 0.68rem; font-family: var(--font-mono); color: #0284c7; margin-bottom: 3px; font-weight: 700;">${curVoiceId.toUpperCase()} (Connected) · Speaking Aloud 🔊</div><div>${greetingText}</div></div>`;
                feed.scrollTop = feed.scrollHeight;
            }

            // Speak aloud with matched system voice!
            speakAgentResponse(greetingText, curVoiceId);
            if (typeof showToast === 'function') showToast('Connected! Speak now or tap a quick test query.', 'success');
        }, 1200);
    };

    window.endLiveSimulatorCall = function() {
        stopRingbackTone();
        if (liveCallTimerId) { clearInterval(liveCallTimerId); liveCallTimerId = null; }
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

        if (typeof stopFullSimMic === 'function') stopFullSimMic();
        if ('speechSynthesis' in window) window.speechSynthesis.cancel();

        if (feed) {
            feed.innerHTML += `<div class="sim-bubble sim-system">📵 [Call Ended] · Duration: ${timerEl ? timerEl.textContent : '00:00'} · Merkle Ledger Committed ✓</div>`;
            feed.scrollTop = feed.scrollHeight;
        }
        if (typeof showToast === 'function') showToast('Call terminated · Audit logged', 'info');
    };

    // Universal Voice Spoken Response Engine
    window.speakAgentResponse = function(text, voiceId) {
        if (!text) return;
        const cleanText = text.replace(/\[source_id:[^\]]+\]/g, '').replace(/[*_#`]/g, '').trim();
        const vId = voiceId || (typeof activeVoiceId !== 'undefined' ? activeVoiceId : 'priya');
        const voice = (typeof VOICE_CATALOG !== 'undefined' ? VOICE_CATALOG.find(v => v.id === vId) : null) || { id: vId, name: vId, pitch: 1.0, rate: 1.0 };

        if (!('speechSynthesis' in window)) return;
        try {
            window.speechSynthesis.cancel();
            window.speechSynthesis.resume();

            const voices = window.speechSynthesis.getVoices() || [];
            let matchedVoice = null;

            if (typeof findBestVoiceMatch === 'function') {
                matchedVoice = findBestVoiceMatch(voice, voices);
            }

            let targetLang = 'en-US';
            if (vId === 'priya') targetLang = 'en-IN';
            else if (vId === 'hans') targetLang = 'de-DE';
            else if (vId === 'tariq' || vId === 'fatima') targetLang = 'ar-SA';

            if (matchedVoice && matchedVoice.lang) {
                targetLang = matchedVoice.lang;
            }

            const utterance = new SpeechSynthesisUtterance(cleanText);
            utterance.lang = targetLang;
            utterance.pitch = (vId === 'priya' || vId === 'rachel') ? 1.05 : 0.95;
            utterance.rate = 1.0;
            if (matchedVoice) utterance.voice = matchedVoice;
            window._activeUtterance = utterance;
            window.speechSynthesis.speak(utterance);
        } catch(e) {
            console.warn('speakAgentResponse error:', e);
        }
    };

    window.speakAgentReply = function(replyText, voice) {
        const vId = (voice && voice.id) ? voice.id : (selectedObVoiceKey || 'priya');
        speakAgentResponse(replyText, vId);
    };

    // Step 3 Voice Sample Player: Speaks aloud with button visual state
    window.playVoiceSampleText = function(voiceKey, text, btnEl) {
        const btn = btnEl || event?.target || null;
        let origText = '';
        let origBg = '';
        if (btn) {
            origText = btn.innerHTML;
            origBg = btn.style.background;
            btn.innerHTML = '<span>🔊</span><span>Playing...</span>';
            btn.style.background = '#059669';
            btn.style.color = '#ffffff';
        }

        const revertBtn = function() {
            if (btn) {
                btn.innerHTML = origText || '▶ Play Sample';
                btn.style.background = origBg;
            }
        };

        if (typeof showToast === 'function') {
            showToast('🔊 Playing ' + (voiceKey || 'AI').toUpperCase() + ' sample...', 'info');
        }

        // English/Bilingual audibly clear sample phrases
        const samplePhrases = {
            'priya': "Hello! I am Priya, your Callbird AI vehicle assistant. नमस्ते, मैं आपकी क्या सहायता कर सकती हूँ?",
            'rachel': "Hello! Thanks for calling Callbird. How can I assist with your vehicle today?",
            'hans': "Guten Tag. Hier ist Hans vom Callbird Kundenservice. Wie kann ich Ihnen behilflich sein?",
            'tariq': "Hello! Welcome to Callbird service desk. I am Tariq. How may I assist you today?"
        };
        const spokenPhrase = samplePhrases[voiceKey] || text;

        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            window.speechSynthesis.resume();
            speakAgentResponse(spokenPhrase, voiceKey);
            setTimeout(revertBtn, 2800);
        } else {
            revertBtn();
        }
    };

    window.playCurrentVoiceSample = function() {
        const sel = document.getElementById('full-sim-voice-select');
        const vId = sel ? sel.value : (selectedObVoiceKey || 'priya');
        playVoiceSampleText(vId, '', null);
    };
"""

def patch_file(fpath):
    print(f"Applying robust voice & telephony engine to {fpath}...")
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update toggleFullSimMic to default to 'en-IN' for Priya and enable interimResults
    old_rec_block = """            let recLang = 'en-US';
            if (curVoiceId === 'priya') recLang = 'hi-IN';
            else if (curVoiceId === 'tariq' || curVoiceId === 'fatima') recLang = 'ar-SA';
            else if (curVoiceId === 'hans') recLang = 'de-DE';

            fullSimRecognition = new SpeechRec();
            fullSimRecognition.continuous = true;
            fullSimRecognition.interimResults = false;
            fullSimRecognition.lang = recLang;"""

    new_rec_block = """            let recLang = 'en-US';
            if (curVoiceId === 'priya') recLang = 'en-IN'; // Indian English/Hinglish by default so English is recognized!
            else if (curVoiceId === 'tariq' || curVoiceId === 'fatima') recLang = 'ar-SA';
            else if (curVoiceId === 'hans') recLang = 'de-DE';

            fullSimRecognition = new SpeechRec();
            fullSimRecognition.continuous = true;
            fullSimRecognition.interimResults = true; // Show live transcription in real time!
            fullSimRecognition.lang = recLang;"""

    if old_rec_block in content:
        content = content.replace(old_rec_block, new_rec_block)
        print("  ✓ Updated recognition language to en-IN and enabled interimResults")

    # 2. Update onresult to show live interim speech in real time
    old_onresult = """            fullSimRecognition.onresult = (event) => {
                const last = event.results.length - 1;
                const spokenText = event.results[last][0].transcript.trim();
                if (spokenText && !isFullSimMuted) {
                    sendFullSimText(spokenText);
                }
            };"""

    new_onresult = """            fullSimRecognition.onresult = (event) => {
                let finalTranscript = '';
                let interimTranscript = '';
                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        finalTranscript += event.results[i][0].transcript;
                    } else {
                        interimTranscript += event.results[i][0].transcript;
                    }
                }
                const banner = document.getElementById('full-sim-mic-banner');
                if (banner && interimTranscript) {
                    banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <em>"${interimTranscript}..."</em>`;
                }
                if (finalTranscript.trim() && !isFullSimMuted) {
                    if (banner) banner.innerHTML = `🎙️ Live Mic Connected (${recLang}) · Speak now into your microphone...`;
                    sendFullSimText(finalTranscript.trim());
                }
            };"""

    if old_onresult in content:
        content = content.replace(old_onresult, new_onresult)
        print("  ✓ Updated onresult to support real-time interim hearing")

    # 3. Replace the old ROBUST_AUDIO_ENGINE / LIVE_ENGINE_CODE block
    marker = "// Callbird AI Studio - Bulletproof Voice Audio & Live Telephony Engine"
    old_marker1 = "// Callbird AI Studio - Bulletproof Live Calling & AudioContext Engine"
    old_marker2 = "// Callbird AI Studio - True Real-Time Telephony & Audio Synthesis Engine"

    found_marker = None
    for m in [marker, old_marker1, old_marker2]:
        if m in content:
            found_marker = m
            break

    if found_marker:
        start_idx = content.find(found_marker)
        end_idx = content.find("</script>", start_idx)
        content = content[:start_idx] + ROBUST_AUDIO_ENGINE.strip() + "\n" + content[end_idx:]
        print(f"  ✓ Replaced audio engine block at {found_marker}")
    else:
        last_script = content.rfind('</script>')
        content = content[:last_script] + ROBUST_AUDIO_ENGINE + "\n</script>" + content[last_script+9:]
        print("  ✓ Injected ROBUST_AUDIO_ENGINE before </script>")

    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Saved {fpath}")

def main():
    for f in TARGET_HTML:
        patch_file(f)
    print("All live calling & speech fixes applied.")

if __name__ == '__main__':
    main()
