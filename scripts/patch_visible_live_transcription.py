import re

DASHBOARD_PATH = "frontend/public/dashboard.html"

with open(DASHBOARD_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace cleanAcousticEcho with a version that NEVER drops user words when agent is silent
old_echo_start = "function cleanAcousticEcho(transcript, lastAgentText) {"
old_echo_end = "let lastTranscribedSpeech = '';"

idx1 = content.find(old_echo_start)
idx2 = content.find(old_echo_end, idx1)

if idx1 == -1 or idx2 == -1:
    print("ERROR: could not find cleanAcousticEcho block")
    exit(1)

new_echo_and_helpers = """function cleanAcousticEcho(transcript, lastAgentText) {
            if (!transcript) return '';
            let text = transcript.trim();
            if (!lastAgentText) return text;
            
            // If agent stopped speaking >350ms ago, speakers are SILENT. ZERO echo. Return user text 100%!
            const now = Date.now();
            if (!isAgentSpeaking && (now - lastAgentSpokenTime > 350)) {
                return text;
            }
            
            const normAgent = lastAgentText.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\\s+/g, ' ').trim();
            const normUser = text.toLowerCase().replace(/[^a-z0-9 ]/g, ' ').replace(/\\s+/g, ' ').trim();
            
            // Only drop if user text is 4+ words and exactly contained in the agent's active speech
            const userWords = normUser.split(' ');
            if (userWords.length >= 4 && normAgent.includes(normUser)) {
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

            return text;
        }

        // Live Chat Transcribing Feedback Bubble
        function updateLiveTranscribeBubble(msg) {
            const feed = document.getElementById('full-sim-feed');
            if (!feed) return;
            let bubble = document.getElementById('full-sim-live-transcribing-bubble');
            if (!bubble) {
                bubble = document.createElement('div');
                bubble.id = 'full-sim-live-transcribing-bubble';
                bubble.className = 'sim-bubble sim-system';
                bubble.style.background = 'rgba(2, 132, 199, 0.08)';
                bubble.style.border = '1px dashed #38bdf8';
                bubble.style.color = '#0284c7';
                bubble.style.fontSize = '0.76rem';
                bubble.style.fontFamily = 'var(--font-mono)';
                bubble.style.margin = '4px 0';
                feed.appendChild(bubble);
            }
            const clean = (msg || '').trim();
            bubble.innerHTML = `<span class=\"status-pulse-dot\" style=\"display:inline-block; margin-right:6px; background:#0284c7;\"></span>🎙️ <strong style=\"color:#0284c7;\">Transcribing:</strong> <span style=\"color:#0c3547; font-weight:700;\">\"${clean}\"</span>`;
            feed.scrollTop = feed.scrollHeight;
        }

        function removeLiveTranscribeBubble() {
            const bubble = document.getElementById('full-sim-live-transcribing-bubble');
            if (bubble) bubble.remove();
        }

        """

content = content[:idx1] + new_echo_and_helpers + content[idx2:]

# 2. Update commitUserUtterance to remove live transcribing bubble
content = content.replace(
    "function commitUserUtterance(text) {\n            clearTimeout(speechAutoCommitTimer);",
    "function commitUserUtterance(text) {\n            clearTimeout(speechAutoCommitTimer);\n            removeLiveTranscribeBubble();",
    1
)

# 3. Update handleCallbirdSpeechResult to update live transcribing bubble in chat
h_old = """            const banner = document.getElementById('full-sim-mic-banner');
            if (banner) {
                banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <span style="color:#0c3547; font-weight:700;">"${spoken}..."</span>`;
            }"""

h_new = """            const banner = document.getElementById('full-sim-mic-banner');
            if (banner) {
                banner.innerHTML = `🎙️ <strong style="color:#38bdf8;">Hearing:</strong> <span style="color:#0c3547; font-weight:700;">"${spoken}..."</span>`;
            }
            updateLiveTranscribeBubble(spoken);"""

content = content.replace(h_old, h_new, 1)

# 4. In updateWaveBars: when user is speaking, update live transcribe bubble
wave_is_speaking_old = """                    if (isSpeaking) {
                        hasDetectedActiveSpeech = true;
                        lastSpeechTimestamp = Date.now();
                        clearTimeout(voiceSilenceTimeout);
                    }"""

wave_is_speaking_new = """                    if (isSpeaking) {
                        hasDetectedActiveSpeech = true;
                        lastSpeechTimestamp = Date.now();
                        clearTimeout(voiceSilenceTimeout);
                        updateLiveTranscribeBubble(lastTranscribedSpeech || "Hearing speech...");
                    }"""

content = content.replace(wave_is_speaking_old, wave_is_speaking_new, 1)

# 5. In transcribeRecordedSpeech: show Whisper AI transcribing indicator in chat
tr_old = """        async function transcribeRecordedSpeech() {
            if (!pcmAudioBuffer || pcmAudioBuffer.length < 3500 || isTranscribingAudio) return null;
            isTranscribingAudio = true;"""

tr_new = """        async function transcribeRecordedSpeech() {
            if (!pcmAudioBuffer || pcmAudioBuffer.length < 3500 || isTranscribingAudio) return null;
            isTranscribingAudio = true;
            updateLiveTranscribeBubble("Transcribing audio with Whisper AI...");"""

content = content.replace(tr_old, tr_new, 1)

with open(DASHBOARD_PATH, "w", encoding="utf-8") as f:
    f.write(content)

print("Dashboard patched with visible live transcription!")
