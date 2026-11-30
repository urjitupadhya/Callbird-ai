#!/usr/bin/env python3
"""
Fix "Play Sample" voice buttons in Step 3 of the Onboarding Wizard:
1. Replace the old stub `playVoiceSampleText` with the full neural synthesis engine:
   - Visual button feedback ("🔊 Playing...").
   - Resumes AudioContext on user click.
   - Calls `/api/v1/voice/synthesize` to get the real 16-bit PCM WAV.
   - Decodes and plays via Web Audio API `playBase64WavBuffer` (bypassing browser autoplay blocks).
   - Multi-lingual fallback with language tags and Romanized Hindi.
2. Pass `this` to `playVoiceSampleText(voiceKey, text, this)` on all 4 buttons:
   - Priya (Sarvam Bulbul v3)
   - Rachel (Cartesia Sonic)
   - Hans (ElevenLabs Flash)
   - Tariq (ElevenLabs Multi)
3. Apply to:
   - frontend/dashboards/index.html
   - frontend/public/dashboard.html
   - ui/index.html
"""

import sys

TARGET_HTML = [
    'frontend/dashboards/index.html',
    'frontend/public/dashboard.html',
    'ui/index.html'
]

UPGRADED_VOICE_SAMPLE_FN = """
    window.playVoiceSampleText = async function(voiceKey, text, btnEl) {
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
            showToast('🔊 Synthesizing ' + (voiceKey || 'AI').toUpperCase() + ' sample...', 'info');
        }

        // 1. Unlock AudioContext on user click gesture
        if (typeof getAudioContext === 'function') {
            getAudioContext();
        }

        // 2. Call backend neural TTS engine
        try {
            const res = await fetch((typeof getApiBaseUrl === 'function' ? getApiBaseUrl() : '') + '/api/v1/voice/synthesize', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    voice_id: voiceKey,
                    text: text,
                    telephony_native: false
                })
            });

            if (res.ok) {
                const data = await res.json();
                const b64 = data.wav_base64 || data.audio_base64;
                if (b64) {
                    // Try Web Audio API Decoded buffer first
                    if (typeof playBase64WavBuffer === 'function') {
                        const played = playBase64WavBuffer(b64, revertBtn);
                        if (played) return;
                    }

                    // Fallback to HTML5 Audio element
                    if (globalAudioPlayer) {
                        try { globalAudioPlayer.pause(); } catch(e) {}
                    }
                    globalAudioPlayer = new Audio('data:audio/wav;base64,' + b64);
                    globalAudioPlayer.onended = revertBtn;
                    globalAudioPlayer.onerror = function() {
                        revertBtn();
                        fallbackTTS();
                    };
                    await globalAudioPlayer.play();
                    return;
                }
            }
        } catch(e) {
            console.warn('Backend synthesis error, falling back:', e);
        }

        // 3. Robust SpeechSynthesis Fallback
        function fallbackTTS() {
            if (!('speechSynthesis' in window)) {
                revertBtn();
                return;
            }
            try {
                window.speechSynthesis.cancel();
                let spokenText = text;
                let lang = 'en-US';
                if (voiceKey === 'priya') {
                    lang = 'hi-IN';
                    spokenText = "Namaste! Main Priya hoon, aapki Callbird AI sahayak.";
                } else if (voiceKey === 'hans') {
                    lang = 'de-DE';
                } else if (voiceKey === 'tariq') {
                    lang = 'ar-SA';
                }

                const u = new SpeechSynthesisUtterance(spokenText);
                u.lang = lang;
                u.pitch = (voiceKey === 'priya' || voiceKey === 'rachel') ? 1.05 : 0.95;
                u.rate = 1.0;
                u.onend = revertBtn;
                u.onerror = revertBtn;
                window.speechSynthesis.speak(u);
            } catch(e) {
                revertBtn();
            }
        }
        fallbackTTS();
    };
    function playVoiceSampleText(voiceKey, text, btnEl) { return window.playVoiceSampleText(voiceKey, text, btnEl); }
"""

def update_file(filepath):
    print(f"Upgrading voice sample in {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update HTML buttons to pass `this`
    content = content.replace(
        "onclick=\"event.stopPropagation(); playVoiceSampleText('priya', 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक।')\"",
        "onclick=\"event.stopPropagation(); playVoiceSampleText('priya', 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक।', this)\""
    )
    content = content.replace(
        "onclick=\"event.stopPropagation(); playVoiceSampleText('rachel', 'Hello! Thanks for calling Callbird. How can I assist with your vehicle today?')\"",
        "onclick=\"event.stopPropagation(); playVoiceSampleText('rachel', 'Hello! Thanks for calling Callbird. How can I assist with your vehicle today?', this)\""
    )
    content = content.replace(
        "onclick=\"event.stopPropagation(); playVoiceSampleText('hans', 'Guten Tag. Hier ist Hans vom Kundenservice.')\"",
        "onclick=\"event.stopPropagation(); playVoiceSampleText('hans', 'Guten Tag. Hier ist Hans vom Kundenservice.', this)\""
    )
    content = content.replace(
        "onclick=\"event.stopPropagation(); playVoiceSampleText('tariq', 'مرحباً بك، كيف يمكنني مساعدتك في خدمتك اليوم؟')\"",
        "onclick=\"event.stopPropagation(); playVoiceSampleText('tariq', 'مرحباً بك، كيف يمكنني مساعدتك في خدمتك اليوم؟', this)\""
    )

    # 2. Replace old playVoiceSampleText implementation
    old_fn_start = content.find("function playVoiceSampleText(voiceKey, text) {")
    if old_fn_start != -1:
        # find matching closing brace
        old_fn_end = content.find("}", old_fn_start)
        # find second closing brace (since there is an inner if)
        old_fn_end = content.find("}", old_fn_end + 1)
        if old_fn_end != -1:
            content = content[:old_fn_start] + UPGRADED_VOICE_SAMPLE_FN.strip() + "\n" + content[old_fn_end+1:]
            print("  ✓ Replaced old playVoiceSampleText with neural synthesis engine")
    else:
        # Check if already upgraded
        if "window.playVoiceSampleText = async function" in content:
            print("  Note: Already has window.playVoiceSampleText")
        else:
            # Insert before </script>
            last_script = content.rfind('</script>')
            content = content[:last_script] + UPGRADED_VOICE_SAMPLE_FN + "\n</script>" + content[last_script+9:]
            print("  ✓ Injected UPGRADED_VOICE_SAMPLE_FN before </script>")

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

def main():
    for f in TARGET_HTML:
        update_file(f)
    print("Done upgrading voice sample engine.")

if __name__ == '__main__':
    main()
