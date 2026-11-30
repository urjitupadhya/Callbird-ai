import os
import re

DASHBOARD_PATH = "frontend/public/dashboard.html"

with open(DASHBOARD_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Add cleanAcousticEcho and state variables
var_target = """        let isAgentSpeaking = false;

        let lastTranscribedSpeech = '';"""

var_replacement = """        let isAgentSpeaking = false;
        let lastAgentSpokenText = '';
        let lastAgentSpokenTime = 0;

        function cleanAcousticEcho(transcript, lastAgentText) {
            if (!transcript) return '';
            let text = transcript.trim();
            if (!lastAgentText) return text;
            
            const normAgent = lastAgentText.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\\s+/g, ' ').trim();
            const normUser = text.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\\s+/g, ' ').trim();
            
            // If user's speech is basically identical to or a fragment of the agent's recent speech, drop it
            if (normAgent && (normAgent.includes(normUser) || normUser === normAgent)) {
                return '';
            }
            
            const commonEchoPrefixes = [
                "of course rajesh i would be glad to help you what can i do for you today",
                "of course rajesh i would be glad to help you what time i do for you today",
                "of course rajesh i would be glad to help you war time i do for you today",
                "of course rajesh i would be glad to help you",
                "what can i do for you today",
                "what time i do for you today",
                "war time i do for you today",
                "hello thanks for calling transglobal freight fleet",
                "hello thanks for calling acme corporation",
                "i am priya your ai service assistant",
                "how can i help you today"
            ];

            for (let i = 0; i < commonEchoPrefixes.length; i++) {
                const prefix = commonEchoPrefixes[i];
                if (normUser.startsWith(prefix)) {
                    const remainingNorm = normUser.slice(prefix.length).trim();
                    if (!remainingNorm) return '';
                    const prefixWordCount = prefix.split(' ').length;
                    const origWords = text.split(/\\s+/);
                    if (origWords.length > prefixWordCount) {
                        return origWords.slice(prefixWordCount).join(' ').trim();
                    }
                    return remainingNorm;
                }
            }
            
            // Word-by-word prefix overlap
            const aWords = normAgent.split(' ');
            const uWords = normUser.split(' ');
            let matchCount = 0;
            while (matchCount < aWords.length && matchCount < uWords.length && aWords[matchCount] === uWords[matchCount]) {
                matchCount++;
            }
            if (matchCount >= 3) {
                const origWords = text.split(/\\s+/);
                if (origWords.length > matchCount) {
                    return origWords.slice(matchCount).join(' ').trim();
                }
                return '';
            }

            return text;
        }

        let lastTranscribedSpeech = '';"""

if var_target in content:
    content = content.replace(var_target, var_replacement, 1)
    print("Added cleanAcousticEcho!")
else:
    print("WARNING: var_target not found")

# 2. Update handleCallbirdSpeechResult
h_target = """        window.handleCallbirdSpeechResult = function(transcript, isFinal) {
            if (!fullSimMicActive || isFullSimMuted) return;
            const spoken = (transcript || '').trim();
            if (!spoken) return;
            lastTranscribedSpeech = spoken;"""

h_repl = """        window.handleCallbirdSpeechResult = function(transcript, isFinal) {
            if (!fullSimMicActive || isFullSimMuted) return;
            let spoken = (transcript || '').trim();
            if (!spoken) return;

            // Acoustic echo suppression
            const cleaned = cleanAcousticEcho(spoken, lastAgentSpokenText);
            if (!cleaned) {
                console.log('Suppressed acoustic echo of agent voice:', spoken);
                return;
            }
            spoken = cleaned;
            lastTranscribedSpeech = spoken;"""

if h_target in content:
    content = content.replace(h_target, h_repl, 1)
    print("Updated handleCallbirdSpeechResult!")
else:
    print("WARNING: h_target not found")

# 3. Update Priority 1 in updateWaveBars and transcribeRecordedSpeech
p1_target = """                        // Priority 1: Use actual words transcribed by native browser speech recognition
                        if (lastTranscribedSpeech && lastTranscribedSpeech.trim()) {
                            const spokenWord = lastTranscribedSpeech.trim();
                            lastTranscribedSpeech = '';
                            pcmAudioBuffer = [];
                            commitUserUtterance(spokenWord);
                            return;
                        }"""

p1_repl = """                        // Priority 1: Use actual words transcribed by native browser speech recognition
                        if (lastTranscribedSpeech && lastTranscribedSpeech.trim()) {
                            const rawSpoken = lastTranscribedSpeech.trim();
                            lastTranscribedSpeech = '';
                            pcmAudioBuffer = [];
                            const spokenWord = cleanAcousticEcho(rawSpoken, lastAgentSpokenText);
                            if (spokenWord) {
                                commitUserUtterance(spokenWord);
                                return;
                            }
                        }"""

if p1_target in content:
    content = content.replace(p1_target, p1_repl, 1)
    print("Updated Priority 1 in updateWaveBars!")
else:
    print("WARNING: p1_target not found")

# 4. Update transcribeRecordedSpeech
tr_target = """                if (res.ok) {
                    const data = await res.json();
                    if (data && data.text && data.text.trim()) {
                        return data.text.trim();
                    }
                }"""

tr_repl = """                if (res.ok) {
                    const data = await res.json();
                    if (data && data.text && data.text.trim()) {
                        const cleanT = cleanAcousticEcho(data.text.trim(), lastAgentSpokenText);
                        if (cleanT) return cleanT;
                    }
                }"""

if tr_target in content:
    content = content.replace(tr_target, tr_repl, 1)
    print("Updated transcribeRecordedSpeech!")
else:
    print("WARNING: tr_target not found")

# 5. Update speakAgentResponse onstart and onend
spk_target = """                    utterance.onstart = function() {
                        isAgentSpeaking = true;
                    };
                    utterance.onend = function() {
                        isAgentSpeaking = false;
                        const banner = document.getElementById('full-sim-mic-banner');
                        if (banner && fullSimMicActive) {
                            banner.innerHTML = `🎙️ <strong style="color:#059669;">Listening...</strong> Speak now into your microphone`;
                        }
                    };"""

spk_repl = """                    utterance.onstart = function() {
                        isAgentSpeaking = true;
                        lastAgentSpokenTime = Date.now();
                        lastAgentSpokenText = clean;
                        pcmAudioBuffer = [];
                    };
                    utterance.onend = function() {
                        lastAgentSpokenTime = Date.now();
                        setTimeout(function() {
                            isAgentSpeaking = false;
                            pcmAudioBuffer = [];
                            const banner = document.getElementById('full-sim-mic-banner');
                            if (banner && fullSimMicActive) {
                                banner.innerHTML = `🎙️ <strong style="color:#059669;">Listening...</strong> Speak now into your microphone`;
                            }
                            const statusText = document.getElementById('full-sim-mic-status-text');
                            if (statusText && fullSimMicActive) {
                                statusText.textContent = 'Mic Active: Listening...';
                            }
                        }, 600);
                    };"""

if spk_target in content:
    content = content.replace(spk_target, spk_repl, 1)
    print("Updated speakAgentResponse onstart and onend!")
else:
    print("WARNING: spk_target not found")

with open(DASHBOARD_PATH, "w", encoding="utf-8") as f:
    f.write(content)

print("Finished patching dashboard.html!")
