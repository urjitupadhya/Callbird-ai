"""
Exact, robust ElevenLabs Makeover script for Callbird Studio.
Replaces CSS, VOICE_CATALOG, and render/select/preview functions using exact boundaries.
"""

import json
from scratch.enrich_elevenlabs_voices import enrich_voice

UI_PATH = "ui/index.html"
FRONTEND_PATH = "frontend/dashboards/index.html"
API_PATH = "api/app.py"
BACKEND_API_PATH = "backend/api/app.py"

# 1. Enrich catalog
with open(API_PATH, "r", encoding="utf-8") as f:
    api_text = f.read()

start_kw = "VOICE_CATALOG_ELEVENLABS = ["
end_kw = "\n]\n"
s_idx = api_text.find(start_kw)
e_idx = api_text.find(end_kw, s_idx)
if s_idx == -1 or e_idx == -1:
    raise ValueError("Could not find VOICE_CATALOG_ELEVENLABS in api/app.py")

raw_catalog_str = api_text[s_idx + len("VOICE_CATALOG_ELEVENLABS = "):e_idx + 2]
raw_voices = eval(raw_catalog_str)
enriched_voices = [enrich_voice(v) for v in raw_voices]
print(f"Enriched {len(enriched_voices)} voices.")

voices_json = json.dumps(enriched_voices, indent=4, ensure_ascii=False)

# Update api/app.py and backend/api/app.py
new_api_text = api_text[:s_idx] + f"VOICE_CATALOG_ELEVENLABS = {voices_json}\n" + api_text[e_idx + len(end_kw):]
with open(API_PATH, "w", encoding="utf-8") as f:
    f.write(new_api_text)
print(f"Updated {API_PATH}")

try:
    with open(BACKEND_API_PATH, "r", encoding="utf-8") as f:
        b_text = f.read()
    bs_idx = b_text.find(start_kw)
    be_idx = b_text.find(end_kw, bs_idx)
    if bs_idx != -1 and be_idx != -1:
        new_b_text = b_text[:bs_idx] + f"VOICE_CATALOG_ELEVENLABS = {voices_json}\n" + b_text[be_idx + len(end_kw):]
        with open(BACKEND_API_PATH, "w", encoding="utf-8") as f:
            f.write(new_b_text)
        print(f"Updated {BACKEND_API_PATH}")
except Exception as ex:
    print(f"Note on backend: {ex}")


# 2. ElevenLabs CSS
ELEVENLABS_VOICE_CSS = """        /* =========================================================================
           ELEVENLABS-STYLE NEURAL VOICE LIBRARY STYLING
           ========================================================================= */
        .voice-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            position: relative;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 12px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        }

        .voice-card:hover {
            border-color: var(--card-theme-color, rgba(16, 185, 129, 0.5));
            transform: translateY(-3px);
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.12), 0 0 16px var(--card-theme-glow, rgba(16, 185, 129, 0.15));
        }

        .voice-card.selected {
            border-color: var(--card-theme-color, #10b981);
            background: linear-gradient(180deg, var(--card-theme-bg, rgba(16, 185, 129, 0.08)) 0%, var(--bg-card) 100%);
            box-shadow: 0 0 0 1px var(--card-theme-color, #10b981), 0 8px 24px var(--card-theme-glow, rgba(16, 185, 129, 0.2));
        }

        .voice-card-top {
            display: flex;
            gap: 12px;
            align-items: flex-start;
        }

        .voice-avatar {
            width: 48px;
            height: 48px;
            border-radius: 12px;
            color: #fff;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 1.15rem;
            position: relative;
            flex-shrink: 0;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18);
            transition: transform 0.2s ease;
        }

        .voice-card:hover .voice-avatar {
            transform: scale(1.05);
        }

        .voice-avatar .avatar-flag {
            position: absolute;
            bottom: -4px;
            right: -4px;
            font-size: 0.85rem;
            filter: drop-shadow(0 2px 4px rgba(0,0,0,0.4));
        }

        .voice-avatar .avatar-gender {
            position: absolute;
            top: -4px;
            left: -4px;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.2);
            font-size: 0.65rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
        }
        .voice-avatar .avatar-gender.female { color: #f472b6; }
        .voice-avatar .avatar-gender.male { color: #60a5fa; }

        .voice-meta-block {
            flex: 1;
            min-width: 0;
        }

        .voice-title-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 6px;
            flex-wrap: wrap;
        }

        .voice-title-left {
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .voice-name-text {
            font-size: 0.96rem;
            font-weight: 800;
            color: var(--text-main);
            letter-spacing: -0.01em;
        }

        .verified-tick {
            display: inline-flex;
            align-items: center;
            gap: 2px;
            font-size: 0.64rem;
            font-weight: 700;
            color: #10b981;
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.25);
            padding: 1px 5px;
            border-radius: 4px;
        }

        .voice-badge-pill {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--text-muted);
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            padding: 2px 7px;
            border-radius: 999px;
            white-space: nowrap;
        }

        .voice-category-row {
            display: flex;
            align-items: center;
            gap: 6px;
            margin-top: 3px;
        }

        .category-chip {
            font-size: 0.68rem;
            font-weight: 700;
            padding: 2px 7px;
            border-radius: 5px;
            border: 1px solid;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            white-space: nowrap;
        }

        .role-desc-text {
            font-size: 0.72rem;
            color: var(--text-muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* ElevenLabs Trait Pills */
        .voice-traits-bar {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            margin-top: 4px;
        }

        .trait-pill {
            font-size: 0.66rem;
            font-weight: 600;
            color: var(--text-muted);
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            padding: 2px 7px;
            border-radius: 6px;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }

        .trait-pill.trait-vibe {
            font-weight: 700;
            border: 1px solid;
        }

        /* Sample Dialogue Quote Bubble */
        .voice-quote-bubble {
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 0.73rem;
            color: var(--text-muted);
            font-style: italic;
            line-height: 1.45;
            position: relative;
            display: flex;
            gap: 6px;
            transition: all 0.2s ease;
        }

        .voice-card:hover .voice-quote-bubble {
            background: var(--bg-card);
            border-color: rgba(16, 185, 129, 0.25);
            color: var(--text-main);
        }

        .quote-glyph {
            font-family: Georgia, serif;
            font-size: 1.2rem;
            line-height: 0.9;
            font-weight: 900;
            opacity: 0.8;
            flex-shrink: 0;
        }

        /* Waveform Player Track */
        .voice-waveform-track {
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 8px 10px;
            display: flex;
            align-items: center;
            gap: 10px;
            transition: all 0.2s ease;
        }

        .voice-card.playing-active .voice-waveform-track {
            background: rgba(16, 185, 129, 0.08);
            border-color: rgba(16, 185, 129, 0.4);
        }

        .btn-play-circle {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            border: none;
            color: #ffffff;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.82rem;
            cursor: pointer;
            flex-shrink: 0;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.2);
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        }

        .btn-play-circle:hover {
            transform: scale(1.12);
        }

        .btn-play-circle.playing {
            background: #ef4444 !important;
            animation: playPulse 1.4s infinite;
        }

        @keyframes playPulse {
            0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.6); }
            70% { box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }
            100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
        }

        .waveform-bars {
            flex: 1;
            height: 24px;
            display: flex;
            align-items: center;
            gap: 2.5px;
            overflow: hidden;
        }

        .waveform-bars span {
            flex: 1;
            min-width: 2px;
            height: var(--h, 40%);
            background: var(--text-muted);
            border-radius: 2px;
            opacity: 0.45;
            transition: height 0.2s ease, background-color 0.2s ease, opacity 0.2s ease;
        }

        .voice-card.playing-active .waveform-bars span {
            background: var(--card-theme-color, #10b981);
            opacity: 0.85;
            animation: waveDance 0.75s ease-in-out infinite alternate;
        }

        .voice-card.playing-active .waveform-bars span:nth-child(2n) { animation-delay: 0.12s; }
        .voice-card.playing-active .waveform-bars span:nth-child(3n) { animation-delay: 0.24s; }
        .voice-card.playing-active .waveform-bars span:nth-child(4n) { animation-delay: 0.36s; }
        .voice-card.playing-active .waveform-bars span:nth-child(5n) { animation-delay: 0.48s; }

        @keyframes waveDance {
            0% { height: 18%; opacity: 0.4; }
            50% { height: 95%; opacity: 1; }
            100% { height: 35%; opacity: 0.7; }
        }

        .waveform-meta {
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            gap: 2px;
            flex-shrink: 0;
        }

        .waveform-spec {
            font-size: 0.62rem;
            font-family: var(--font-mono);
            color: var(--text-muted);
            font-weight: 600;
        }

        .waveform-status {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--text-main);
        }

        .voice-card.playing-active .waveform-status {
            color: #10b981;
        }

        /* Footer & Actions */
        .voice-card-footer {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            border-top: 1px solid var(--border);
            padding-top: 10px;
        }

        .voice-id-badge {
            font-size: 0.66rem;
            font-family: var(--font-mono);
            color: var(--text-muted);
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            padding: 3px 6px;
            border-radius: 4px;
            cursor: pointer;
            transition: all 0.15s ease;
            white-space: nowrap;
        }

        .voice-id-badge:hover {
            color: var(--text-main);
            border-color: var(--card-theme-color, #10b981);
        }

        .btn-use-voice {
            background: var(--bg-input);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 0.76rem;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.15s ease;
            display: flex;
            align-items: center;
            gap: 6px;
            white-space: nowrap;
        }

        .btn-use-voice:hover {
            border-color: var(--card-theme-color, #10b981);
            color: var(--card-theme-color, #10b981);
        }

        .voice-card.selected .btn-use-voice {
            background: var(--card-theme-color, #10b981);
            border-color: var(--card-theme-color, #10b981);
            color: #ffffff;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
        }
"""

# 3. ElevenLabs JavaScript logic
ELEVENLABS_JS_LOGIC = """
        // =========================================================================
        // ELEVENLABS-GRADE AUDIO SYNTHESIS & VOICE LIBRARY CONTROLLER
        // =========================================================================

        let activeVoiceId = 'rachel';
        let currentLanguageFilter = 'all';
        let currentRoleFilter = 'all';
        let currentSearchQuery = '';
        let currentlyPlayingVoiceId = null;
        let audioBrandContext = null;

        function filterByLanguage(lang, btnEl) {
            currentLanguageFilter = lang;
            document.querySelectorAll('.filter-pill-btn').forEach(b => b.classList.remove('active'));
            if (btnEl) btnEl.classList.add('active');
            renderVoiceCards();
        }

        function filterByRole(role, btnEl) {
            currentRoleFilter = role;
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            if (btnEl) btnEl.classList.add('active');
            renderVoiceCards();
        }

        function onVoiceSearch(query) {
            currentSearchQuery = (query || '').trim().toLowerCase();
            renderVoiceCards();
        }

        function clearVoiceFilters() {
            currentLanguageFilter = 'all';
            currentRoleFilter = 'all';
            currentSearchQuery = '';
            const searchInput = document.getElementById('voice-search-input');
            if (searchInput) searchInput.value = '';
            document.querySelectorAll('.filter-pill-btn').forEach(b => b.classList.remove('active'));
            const firstLang = document.querySelector('.filter-pill-btn');
            if (firstLang) firstLang.classList.add('active');
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            const firstRole = document.querySelector('.filter-btn');
            if (firstRole) firstRole.classList.add('active');
            renderVoiceCards();
        }

        function showToast(message) {
            let toast = document.getElementById('studio-toast');
            if (!toast) {
                toast = document.createElement('div');
                toast.id = 'studio-toast';
                toast.style.cssText = 'position:fixed;bottom:24px;right:24px;background:linear-gradient(135deg,#10b981,#059669);color:#fff;padding:12px 20px;border-radius:8px;box-shadow:0 10px 25px rgba(16,185,129,0.35);font-size:0.85rem;font-weight:700;z-index:99999;transition:all 0.3s ease;pointer-events:none;display:flex;align-items:center;gap:8px;';
                if (document.body) document.body.appendChild(toast);
            }
            toast.innerHTML = `<span>✓</span> <span>${message}</span>`;
            toast.style.opacity = '1';
            toast.style.transform = 'translateY(0)';
            clearTimeout(toast._timer);
            toast._timer = setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transform = 'translateY(12px)';
            }, 3000);
        }

        // Subtle acoustic brand micro-chime using Web Audio API
        function playVoiceBrandChime(voice) {
            try {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (!AudioCtx) return;
                if (!audioBrandContext) audioBrandContext = new AudioCtx();
                if (audioBrandContext.state === 'suspended') audioBrandContext.resume();

                const now = audioBrandContext.currentTime;
                const osc = audioBrandContext.createOscillator();
                const gain = audioBrandContext.createGain();

                // Distinct acoustic base note based on voice pitch & gender
                let baseFreq = 440; // Default A4
                if (voice.gender === 'Male') {
                    baseFreq = (voice.pitch || 0.8) < 0.8 ? 160 : 220; // Deep baritone
                } else {
                    baseFreq = (voice.pitch || 1.1) > 1.15 ? 587 : 440; // Crisp soprano
                }

                osc.type = 'sine';
                osc.frequency.setValueAtTime(baseFreq, now);
                osc.frequency.exponentialRampToValueAtTime(baseFreq * 1.5, now + 0.12);

                gain.gain.setValueAtTime(0.04, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.14);

                osc.connect(gain);
                gain.connect(audioBrandContext.destination);

                osc.start(now);
                osc.stop(now + 0.15);
            } catch(e) {
                // AudioContext silent fallback
            }
        }

        // Intelligent System Voice Selector ensuring distinct audio personalities
        function findBestVoiceMatch(voice, availVoices) {
            if (!availVoices || availVoices.length === 0) return null;
            const langCode = (voice.lang_code || 'en-US').toLowerCase();
            const langPrefix = langCode.split('-')[0];
            const isMale = voice.gender === 'Male';
            const isFemale = voice.gender === 'Female';

            // 1. Direct name match (e.g. if system voice has same character name)
            const cleanName = voice.name.toLowerCase().split(' ')[0];
            const nameMatch = availVoices.find(v => v.name.toLowerCase().includes(cleanName));
            if (nameMatch) return nameMatch;

            // 2. All voices matching language code or prefix
            const langMatches = availVoices.filter(v => {
                const l = v.lang.toLowerCase();
                return l === langCode || l.startsWith(langPrefix);
            });

            if (langMatches.length === 0) {
                // Fallback to any voice with language prefix or English
                return availVoices.find(v => v.lang.toLowerCase().startsWith(langPrefix)) || availVoices[0];
            }

            // 3. Gender-specific preference mapping
            const maleNames = ['alex', 'daniel', 'fred', 'oliver', 'tom', 'george', 'david', 'mark', 'rishi', 'tarik', 'maged', 'jorge', 'diego', 'thomas', 'markus', 'luca', 'kenji', 'ichiro', 'kangkang', 'xander', 'cem', 'yuri', 'male'];
            const femaleNames = ['samantha', 'victoria', 'karen', 'serena', 'moira', 'tessa', 'fiona', 'zira', 'susan', 'hazel', 'lekha', 'veena', 'priya', 'fatima', 'monica', 'paulina', 'amelie', 'anna', 'petra', 'alice', 'kyoko', 'haruka', 'yuna', 'yelda', 'milena', 'female'];

            if (isMale) {
                const mv = langMatches.find(v => maleNames.some(m => v.name.toLowerCase().includes(m)));
                if (mv) return mv;
            } else if (isFemale) {
                const fv = langMatches.find(v => femaleNames.some(f => v.name.toLowerCase().includes(f)));
                if (fv) return fv;
            }

            // 4. Exact locale match
            const exactLocale = langMatches.find(v => v.lang.toLowerCase() === langCode);
            if (exactLocale) return exactLocale;

            return langMatches[0];
        }

        // Generate stylized waveform bars with realistic acoustic contour
        function generateWaveformBarsHtml(seed) {
            const pattern = [25, 45, 75, 90, 50, 80, 100, 65, 35, 85, 95, 70, 40, 60, 85, 55, 30, 90, 75, 45, 65, 35];
            return pattern.map((h, i) => {
                const adjustedH = Math.min(100, Math.max(15, h + ((seed * 7 + i * 13) % 25) - 10));
                return `<span style="--h: ${adjustedH}%;"></span>`;
            }).join('');
        }

        function renderVoiceCards() {
            const container = document.getElementById('voice-cards-container');
            if (!container) return;

            let filtered = VOICE_CATALOG;

            // 1. Language Filter
            if (currentLanguageFilter !== 'all') {
                filtered = filtered.filter(v => v.language === currentLanguageFilter);
            }

            // 2. Role Filter
            if (currentRoleFilter !== 'all') {
                filtered = filtered.filter(v => v.category === currentRoleFilter || v.category.includes(currentRoleFilter));
            }

            // 3. Search Query Filter
            if (currentSearchQuery) {
                filtered = filtered.filter(v => 
                    v.name.toLowerCase().includes(currentSearchQuery) ||
                    v.language.toLowerCase().includes(currentSearchQuery) ||
                    v.accent.toLowerCase().includes(currentSearchQuery) ||
                    v.category.toLowerCase().includes(currentSearchQuery) ||
                    (v.recommended && v.recommended.toLowerCase().includes(currentSearchQuery)) ||
                    (v.description && v.description.toLowerCase().includes(currentSearchQuery)) ||
                    (v.traits && v.traits.some(t => t.toLowerCase().includes(currentSearchQuery)))
                );
            }

            // Update Count Badge
            const badge = document.getElementById('voice-count-badge');
            if (badge) {
                badge.textContent = `Showing ${filtered.length} of ${VOICE_CATALOG.length} Neural Voices`;
            }

            if (filtered.length === 0) {
                container.innerHTML = `
                    <div style="grid-column: 1 / -1; text-align: center; padding: 48px 20px; color: var(--text-muted);">
                        <div style="font-size: 2.2rem; margin-bottom: 10px;">🔍</div>
                        <div style="font-weight: 800; font-size: 1.05rem; color: var(--text-main);">No matching neural voices found</div>
                        <div style="font-size: 0.82rem; margin-top: 6px;">Try adjusting your search query or language filter pills.</div>
                        <button onclick="clearVoiceFilters()" style="margin-top: 14px; background: var(--bg-card); border: 1px solid var(--border); padding: 7px 16px; border-radius: 8px; font-size: 0.78rem; font-weight: 700; cursor: pointer;">Reset All Filters</button>
                    </div>
                `;
                return;
            }

            container.innerHTML = filtered.map((v, idx) => {
                const isSelected = v.id === activeVoiceId;
                const isPlaying = currentlyPlayingVoiceId === v.id;
                const themeColor = v.theme_color || '#10b981';
                const themeBg = v.theme_bg || 'rgba(16, 185, 129, 0.12)';
                const themeBorder = v.theme_border || 'rgba(16, 185, 129, 0.3)';
                const avatarBg = v.avatar_bg || 'linear-gradient(135deg, #047857 0%, #10b981 100%)';
                const genderIcon = v.gender === 'Female' ? '♀' : '♂';
                const genderClass = v.gender === 'Female' ? 'female' : 'male';
                const sampleText = v.sample || v.sample_text || 'Hello! How may I assist you today?';
                const traitsList = v.traits || [v.accent, v.category, v.gender];

                return `
                <div class="voice-card ${isSelected ? 'selected' : ''} ${isPlaying ? 'playing-active' : ''}" 
                     id="vcard-${v.id}" 
                     onclick="selectVoice('${v.id}')"
                     style="--card-theme-color: ${themeColor}; --card-theme-bg: ${themeBg}; --card-theme-glow: ${themeColor}33; cursor: pointer;">
                    
                    <!-- Top Row: Avatar + Title + Badges -->
                    <div class="voice-card-top">
                        <div class="voice-avatar" style="background: ${avatarBg};">
                            <span>${v.avatar_emoji || v.initials}</span>
                            <span class="avatar-flag">${v.flag}</span>
                            <span class="avatar-gender ${genderClass}">${genderIcon}</span>
                        </div>
                        <div class="voice-meta-block">
                            <div class="voice-title-row">
                                <div class="voice-title-left">
                                    <span class="voice-name-text">${v.name}</span>
                                    <span class="verified-tick" title="ElevenLabs Verified Audio Model">✓ Verified</span>
                                </div>
                                <span class="voice-badge-pill">${v.badge || '★ 4.9'}</span>
                            </div>
                            <div class="voice-category-row">
                                <span class="category-chip" style="color: ${themeColor}; border-color: ${themeBorder}; background: ${themeBg};">
                                    ${v.category_icon || '🎙️'} ${v.category}
                                </span>
                                <span class="role-desc-text" title="${v.recommended}">${v.recommended}</span>
                            </div>
                        </div>
                    </div>

                    <!-- Traits Pill Bar -->
                    <div class="voice-traits-bar">
                        <span class="trait-pill"><span>${v.flag}</span> ${v.accent}</span>
                        <span class="trait-pill"><span style="color: ${v.gender === 'Female' ? '#f472b6' : '#60a5fa'}; font-weight: 800;">${genderIcon}</span> ${v.age || 'Young Adult'}</span>
                        <span class="trait-pill trait-vibe" style="color: ${themeColor}; border-color: ${themeBorder}; background: ${themeBg};">${traitsList[0]}</span>
                        ${traitsList[1] ? `<span class="trait-pill">${traitsList[1]}</span>` : ''}
                    </div>

                    <!-- Sample Quote Speech Bubble -->
                    <div class="voice-quote-bubble">
                        <span class="quote-glyph" style="color: ${themeColor};">“</span>
                        <span class="quote-text">${sampleText}</span>
                    </div>

                    <!-- Animated Waveform Track & Circular Play Button -->
                    <div class="voice-waveform-track">
                        <button class="btn-play-circle ${isPlaying ? 'playing' : ''}" 
                                style="background: ${themeColor};" 
                                onclick="event.stopPropagation(); previewVoice('${v.id}', this)"
                                title="${isPlaying ? 'Stop playback' : 'Play voice sample'}">
                            ${isPlaying ? '⏸' : '▶'}
                        </button>
                        <div class="waveform-bars">
                            ${generateWaveformBarsHtml(idx + 1)}
                        </div>
                        <div class="waveform-meta">
                            <span class="waveform-spec">24kHz HD</span>
                            <span class="waveform-status">${isPlaying ? 'Playing...' : '0:05'}</span>
                        </div>
                    </div>

                    <!-- Footer: ElevenLabs ID + Select Button -->
                    <div class="voice-card-footer">
                        <span class="voice-id-badge" 
                              title="Click to copy ElevenLabs ID" 
                              onclick="event.stopPropagation(); navigator.clipboard.writeText('${v.elevenlabs_id}'); showToast('Copied ID: ${v.elevenlabs_id}');">
                            ⚡ ${v.elevenlabs_id.slice(0, 9)}...
                        </span>
                        <button class="btn-use-voice" onclick="event.stopPropagation(); selectVoice('${v.id}')">
                            ${isSelected ? '✓ Active Voice' : 'Use Voice'}
                        </button>
                    </div>

                </div>
                `;
            }).join('');
        }

        function selectVoice(voiceId) {
            activeVoiceId = voiceId;
            const voice = VOICE_CATALOG.find(v => v.id === voiceId);
            if (!voice) return;

            // Update Ribbon & Header Pills
            const pill = document.getElementById('active-voice-pill');
            if (pill) pill.innerHTML = `Active: <strong>${voice.name}</strong> ${voice.flag} (${voice.language} · ${voice.category})`;
            
            // Update Active Voice Hero Card
            const heroAvatar = document.querySelector('.active-voice-meta .voice-avatar-round');
            if (heroAvatar) {
                heroAvatar.style.background = voice.avatar_bg || 'linear-gradient(135deg, #10b981, #059669)';
                heroAvatar.innerHTML = `${voice.avatar_emoji || voice.initials}<span style="position: absolute; bottom:-2px; right:-2px; font-size: 0.72rem;">${voice.flag}</span>`;
            }
            
            const heroName = document.querySelector('.active-voice-meta .voice-meta-name');
            if (heroName) heroName.innerHTML = `${voice.name} ${voice.flag} <span style="font-size: 0.72rem; color: #10b981; font-weight: 700; margin-left: 6px;">✓ Verified</span>`;

            const heroDesc = document.querySelector('.active-voice-meta .voice-meta-desc');
            if (heroDesc) heroDesc.textContent = `${voice.language} (${voice.accent}) · ${voice.age || 'Young Adult'} · ${voice.category} · ${voice.recommended} · Neural 24kHz HD`;

            // Set sliders
            const stabSlider = document.getElementById('slider-stability');
            const simSlider = document.getElementById('slider-similarity');
            if (stabSlider) {
                stabSlider.value = voice.stability;
                const sv = document.getElementById('val-stability');
                if (sv) sv.textContent = voice.stability + '%';
            }
            if (simSlider) {
                simSlider.value = voice.similarity;
                const smv = document.getElementById('val-similarity');
                if (smv) smv.textContent = voice.similarity + '%';
            }

            // Update test phrase to voice sample
            const phraseInput = document.getElementById('voice-test-phrase');
            if (phraseInput) {
                phraseInput.value = voice.sample || voice.sample_text;
            }

            // Synchronize Live Mic dropdown language
            const micLangSelect = document.getElementById('mic-lang-select');
            if (micLangSelect && voice.lang_code) {
                micLangSelect.value = voice.lang_code;
            }

            renderVoiceCards();
            showToast(`Active voice switched to ${voice.name} ${voice.flag} (${voice.language} · ${voice.category})`);
        }

        function previewVoice(voiceId, btnEl) {
            const voice = VOICE_CATALOG.find(v => v.id === voiceId);
            if (!voice) return;

            // Toggle pause if clicked while already playing
            if (currentlyPlayingVoiceId === voiceId) {
                if ('speechSynthesis' in window) {
                    window.speechSynthesis.cancel();
                }
                currentlyPlayingVoiceId = null;
                renderVoiceCards();
                return;
            }

            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                currentlyPlayingVoiceId = voiceId;
                renderVoiceCards();

                // 1. Play subtle signature acoustic micro-chime (Web Audio API)
                playVoiceBrandChime(voice);

                const sampleText = voice.sample || voice.sample_text || 'Hello! Welcome to Callbird AI.';
                const u = new SpeechSynthesisUtterance(sampleText);
                u.lang = voice.lang_code || 'en-US';
                u.pitch = voice.pitch || 1.0;
                u.rate = voice.rate || 1.0;

                // 2. Intelligent System Voice Matching
                const availVoices = window.speechSynthesis.getVoices();
                const matchedVoice = findBestVoiceMatch(voice, availVoices);
                if (matchedVoice) {
                    u.voice = matchedVoice;
                }

                u.onend = () => {
                    if (currentlyPlayingVoiceId === voiceId) {
                        currentlyPlayingVoiceId = null;
                        renderVoiceCards();
                    }
                };
                u.onerror = () => {
                    if (currentlyPlayingVoiceId === voiceId) {
                        currentlyPlayingVoiceId = null;
                        renderVoiceCards();
                    }
                };

                window.speechSynthesis.speak(u);
            } else {
                showToast(`Voice sample: "${voice.sample || voice.sample_text}"`);
            }
        }
"""

# Apply to ui/index.html and frontend/dashboards/index.html
for file_path in [UI_PATH, FRONTEND_PATH]:
    with open(file_path, "r", encoding="utf-8") as f:
        html = f.read()

    # A. Replace CSS
    css_start = ".voice-card {"
    css_end = "        /* Voice Tuner Sliders */"
    cs_idx = html.find(css_start)
    ce_idx = html.find(css_end, cs_idx)
    if cs_idx != -1 and ce_idx != -1:
        html = html[:cs_idx] + ELEVENLABS_VOICE_CSS + "\n" + html[ce_idx:]
        print(f"[{file_path}] Replaced voice CSS cleanly.")
    else:
        print(f"[{file_path}] WARNING: CSS markers not found.")

    # B. Replace VOICE_CATALOG
    vc_start = "const VOICE_CATALOG = ["
    vc_end = "        function renderVoiceCards"
    vcs_idx = html.find(vc_start)
    vce_idx = html.find(vc_end, vcs_idx)
    if vcs_idx != -1 and vce_idx != -1:
        # find the closing ]; before renderVoiceCards
        semi_idx = html.rfind("];", vcs_idx, vce_idx)
        if semi_idx != -1:
            html = html[:vcs_idx] + f"const VOICE_CATALOG = {voices_json};\n\n" + html[vce_idx:]
            print(f"[{file_path}] Replaced VOICE_CATALOG array cleanly.")
        else:
            print(f"[{file_path}] WARNING: semi_idx not found.")
    else:
        print(f"[{file_path}] WARNING: VOICE_CATALOG markers not found.")

    # C. Replace renderVoiceCards, selectVoice, previewVoice
    rv_start = "function renderVoiceCards("
    rv_end = "function setTestPrompt(lang) {"
    rvs_idx = html.find(rv_start)
    rve_idx = html.find(rv_end, rvs_idx)
    if rvs_idx != -1 and rve_idx != -1:
        html = html[:rvs_idx] + ELEVENLABS_JS_LOGIC + "\n\n        " + html[rve_idx:]
        print(f"[{file_path}] Replaced JS controller functions cleanly.")
    else:
        print(f"[{file_path}] WARNING: JS controller markers not found.")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"SUCCESS: Completed exact makeover on {file_path}")

print("All exact makeover updates applied!")
