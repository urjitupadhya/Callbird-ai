import re

UI_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/ui/index.html"
FRONTEND_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/frontend/dashboards/index.html"

def fix_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Remove automatic interval from initDirectReviewShuffle and remove beep
    old_shuffle = """        // 04 🃏 Review Shuffle 3D Deck
        let reviewShuffleIdx = 0;
        function shuffleReviews() {
            const cards = document.querySelectorAll('.review-deck-card');
            if (!cards || cards.length === 0) return;
            reviewShuffleIdx = (reviewShuffleIdx + 1) % cards.length;
            cards.forEach((card, i) => {
                const newPos = (i - reviewShuffleIdx + cards.length) % cards.length;
                card.setAttribute('data-pos', newPos);
            });
            playToneFeedback(520, 'sine', 0.1);
        }
        function initDirectReviewShuffle() {
            setInterval(shuffleReviews, 6000);
        }"""

    new_shuffle = """        // 04 🃏 Review Shuffle 3D Deck (Manual user click only, zero auto-rotation, zero beep)
        let reviewShuffleIdx = 0;
        function shuffleReviews() {
            const cards = document.querySelectorAll('.review-deck-card');
            if (!cards || cards.length === 0) return;
            reviewShuffleIdx = (reviewShuffleIdx + 1) % cards.length;
            cards.forEach((card, i) => {
                const newPos = (i - reviewShuffleIdx + cards.length) % cards.length;
                card.setAttribute('data-pos', newPos);
            });
            // Completely silent - no beep sound
        }
        function initDirectReviewShuffle() {
            // Disabled automatic interval so cards do not move on their own
        }"""

    if old_shuffle in content:
        content = content.replace(old_shuffle, new_shuffle)
    else:
        # Fallback regex replacement
        content = re.sub(
            r'playToneFeedback\(520,\s*\'sine\',\s*0\.1\);',
            '// No beep sound',
            content
        )
        content = re.sub(
            r'function initDirectReviewShuffle\(\)\s*\{[\s\S]*?setInterval\(shuffleReviews,\s*6000\);[\s\S]*?\}',
            'function initDirectReviewShuffle() {\n            // Disabled automatic interval\n        }',
            content
        )

    # 2. Remove automatic interval & timeout from initDirectSalePings
    old_pings = """            // Initial ping then recurring
            setTimeout(dispatchPing, 3500);
            setInterval(dispatchPing, 16000);
        }"""

    new_pings = """            // Disabled automatic toast popups
        }"""

    if old_pings in content:
        content = content.replace(old_pings, new_pings)
    else:
        content = re.sub(
            r'setTimeout\(dispatchPing,\s*3500\);\s*setInterval\(dispatchPing,\s*16000\);',
            '// Disabled automatic toast popups',
            content
        )

    # 3. Remove tone feedback from switchStudioMode
    content = content.replace("playToneFeedback(580, 'sine', 0.08);", "// Silent mode switch")

    # 4. Silence playToneFeedback completely by default so NO unprompted oscillator beeps happen anywhere
    old_playTone = """        function playToneFeedback(freq = 587.33, type = 'sine', duration = 0.12) {
            try {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (!AudioCtx) return;
                const ctx = new AudioCtx();
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = type;
                osc.frequency.setValueAtTime(freq, ctx.currentTime);
                gain.gain.setValueAtTime(0.08, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start();
                osc.stop(ctx.currentTime + duration);
            } catch (e) {}
        }"""

    new_playTone = """        // Silent tone generator (Muted to prevent annoying synthetic beeping)
        function playToneFeedback(freq = 587.33, type = 'sine', duration = 0.12) {
            // Muted by design - all feedback is visual and spoken audio via TTS only
            return;
        }"""

    if old_playTone in content:
        content = content.replace(old_playTone, new_playTone)
    else:
        content = re.sub(
            r'function playToneFeedback\([^)]*\)\s*\{[\s\S]*?osc\.stop\(ctx\.currentTime \+ duration\);\s*\}\s*catch\s*\(e\)\s*\{\}\s*\}',
            'function playToneFeedback(freq = 587.33, type = "sine", duration = 0.12) {\n            // Muted by design\n            return;\n        }',
            content
        )

    # 5. Fix card titles: Remove "10 Price Roll" and "08 Process Draw"
    content = content.replace(
        '<div class="card-title" style="font-size: 0.86rem;">10 Price Roll — Cost Savings Calculator</div>',
        '<div class="card-title" style="font-size: 0.86rem;">Enterprise ROI & Cost Savings Calculator</div>'
    )
    content = content.replace(
        '<div class="card-title">08 Process Draw — Governed State Machine Flow</div>',
        '<div class="card-title">Governed LangGraph State Machine Flow</div>'
    )

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

fix_file(UI_PATH)
fix_file(FRONTEND_PATH)
print("Fix applied successfully to ui/index.html and frontend/dashboards/index.html!")
