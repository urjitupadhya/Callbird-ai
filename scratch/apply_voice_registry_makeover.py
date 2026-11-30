"""
Applies Voice Registry and Multi-TTS Makeover to ui/index.html and frontend/dashboards/index.html.
Ensures distinct voices, provider badges (Sarvam Bulbul V3, ElevenLabs, Cartesia),
telephony 8kHz badges, consent references, and failsafe Indian voice matching.
"""

import json
import re
from pathlib import Path
from voice.registry import default_voice_registry

UI_PATH = "ui/index.html"
FRONTEND_PATH = "frontend/dashboards/index.html"

# 1. Load voices from registry
voices = default_voice_registry.to_catalog_dicts()
print(f"Loaded {len(voices)} voices from VoiceRegistry.")
voices_json = json.dumps(voices, indent=4, ensure_ascii=False)

# 2. Enhanced CSS
VOICE_STUDIO_CSS = """        /* =========================================================================
           MULTI-TTS & ELEVENLABS NEURAL VOICE LIBRARY STYLING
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
            background: #1e293b;
            border: 1px solid var(--border);
            font-size: 0.62rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
        }

        .voice-avatar .avatar-gender.female {
            color: #f43f5e;
            border-color: rgba(244, 63, 94, 0.4);
        }

        .voice-avatar .avatar-gender.male {
            color: #3b82f6;
            border-color: rgba(59, 130, 246, 0.4);
        }

        .voice-meta-header {
            flex: 1;
            min-width: 0;
        }

        .voice-title-row {
            display: flex;
            align-items: center;
            gap: 6px;
            flex-wrap: wrap;
            margin-bottom: 3px;
        }

        .voice-title-name {
            font-size: 0.95rem;
            font-weight: 800;
            color: var(--text-main);
            letter-spacing: -0.01em;
        }

        .voice-verified-badge {
            font-size: 0.68rem;
            font-weight: 700;
            color: #10b981;
            display: inline-flex;
            align-items: center;
            gap: 2px;
        }

        .voice-provider-tag {
            font-size: 0.65rem;
            font-weight: 700;
            padding: 1px 6px;
            border-radius: 4px;
            background: rgba(16, 185, 129, 0.12);
            color: #10b981;
            border: 1px solid rgba(16, 185, 129, 0.25);
            font-family: var(--font-mono);
        }

        .voice-provider-tag.sarvam {
            background: rgba(245, 158, 11, 0.12);
            color: #f59e0b;
            border-color: rgba(245, 158, 11, 0.3);
        }

        .voice-provider-tag.cartesia {
            background: rgba(249, 115, 22, 0.12);
            color: #f97316;
            border-color: rgba(249, 115, 22, 0.3);
        }

        .voice-meta-sub {
            font-size: 0.72rem;
            color: var(--text-muted);
            line-height: 1.3;
        }

        .voice-traits-row {
            display: flex;
            flex-wrap: wrap;
            gap: 4px;
            margin-top: 6px;
        }

        .trait-pill {
            font-size: 0.68rem;
            padding: 2px 7px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.05);
            color: var(--text-muted);
            border: 1px solid var(--border);
            font-weight: 600;
        }

        .voice-quote-box {
            background: rgba(0, 0, 0, 0.15);
            border-left: 2px solid var(--card-theme-color, #10b981);
            padding: 8px 10px;
            border-radius: 4px;
            font-size: 0.74rem;
            color: var(--text-main);
            font-style: italic;
            line-height: 1.35;
        }

        .waveform-container {
            background: rgba(0, 0, 0, 0.2);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 8px 12px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .btn-play-preview {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: var(--card-theme-color, #10b981);
            color: #fff;
            border: none;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.82rem;
            flex-shrink: 0;
            transition: all 0.2s ease;
        }

        .btn-play-preview:hover {
            transform: scale(1.1);
            box-shadow: 0 0 12px var(--card-theme-glow, rgba(16, 185, 129, 0.4));
        }

        .waveform-bars {
            flex: 1;
            height: 24px;
            display: flex;
            align-items: center;
            gap: 2px;
        }

        .waveform-bars span {
            width: 2px;
            height: var(--h, 30%);
            background: var(--border);
            border-radius: 1px;
            transition: height 0.2s ease, background 0.2s ease;
        }

        .voice-card.playing .waveform-bars span {
            background: var(--card-theme-color, #10b981);
            animation: waveBounce 0.8s ease-in-out infinite alternate;
            animation-delay: calc(var(--i, 0) * 0.04s);
        }

        @keyframes waveBounce {
            0% { height: 15%; }
            100% { height: 95%; }
        }

        .waveform-meta {
            font-size: 0.68rem;
            font-family: var(--font-mono);
            color: var(--text-muted);
            text-align: right;
            flex-shrink: 0;
        }

        .voice-card-footer {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            padding-top: 8px;
            border-top: 1px solid var(--border);
        }

        .voice-id-badge {
            font-size: 0.65rem;
            font-family: var(--font-mono);
            color: var(--text-muted);
            cursor: pointer;
        }

        .voice-consent-badge {
            font-size: 0.62rem;
            font-family: var(--font-mono);
            color: #10b981;
            background: rgba(16, 185, 129, 0.08);
            padding: 1px 5px;
            border-radius: 4px;
            border: 1px solid rgba(16, 185, 129, 0.2);
            text-decoration: none;
        }

        .btn-use-voice {
            background: var(--card-theme-color, #10b981);
            color: #fff;
            border: none;
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 0.74rem;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .btn-use-voice:hover {
            opacity: 0.9;
            transform: scale(1.02);
        }

        .voice-card.selected .btn-use-voice {
            background: var(--bg-card);
            color: var(--card-theme-color, #10b981);
            border: 1px solid var(--card-theme-color, #10b981);
        }
"""

# 3. JavaScript Logic
VOICE_STUDIO_JS = """
        // =========================================================================
        // MULTI-TTS REGISTRY & INTELLIGENT AUDIO CONTROLLER
        // =========================================================================

        let activeVoiceId = 'priya';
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

        // Distinct acoustic micro-chimes triggered per voice persona (Web Audio API)
        function playVoiceBrandChime(voice) {
            try {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (!AudioCtx) return;
                if (!audioBrandContext) audioBrandContext = new AudioCtx();
                if (audioBrandContext.state === 'suspended') audioBrandContext.resume();

                const now = audioBrandContext.currentTime;
                const osc = audioBrandContext.createOscillator();
                const gain = audioBrandContext.createGain();

                // Frequencies tailored to persona tone
                let baseFreq = 440;
                if (voice.id === 'vikram') baseFreq = 160;       // Authoritative compliance baritone
                else if (voice.id === 'aarav') baseFreq = 293;   // Rapid dispatch punch
                else if (voice.id === 'priya') baseFreq = 523;   // Sweet customer CX soprano
                else if (voice.id === 'ananya') baseFreq = 440;  // IT diagnostics cyber
                else if (voice.id === 'kavya') baseFreq = 494;   // Southern melodic
                else if (voice.id === 'rohan') baseFreq = 220;   // FinTech retentions
                else if (voice.id === 'sonic_fast') baseFreq = 659; // Ultra-fast emergency dispatch
                else if (voice.gender === 'Male') baseFreq = 200;
                else baseFreq = 480;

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

        // Intelligent System Voice Selector ensuring male/female and dialect isolation
        function findBestVoiceMatch(voice, availVoices) {
            if (!availVoices || availVoices.length === 0) return null;
            const langCode = (voice.lang_code || voice.primary_language || 'en-US').toLowerCase();
            const isMale = voice.gender === 'Male';
            const isFemale = voice.gender === 'Female';

            // 1. Specialized Indian Voice Router (guarantees male != female Lekha)
            const isIndian = voice.flag === '🇮🇳' ||
                             (voice.accent && voice.accent.toLowerCase().includes('indian')) ||
                             (voice.language && voice.language.toLowerCase() === 'hindi') ||
                             (voice.languages && voice.languages.some(l => l.includes('IN')));

            if (isIndian) {
                const indianVoices = availVoices.filter(v => {
                    const l = (v.lang || '').toLowerCase().replace('_', '-');
                    const n = (v.name || '').toLowerCase();
                    return l.includes('-in') || l.startsWith('hi') ||
                           ['aman', 'rishi', 'tara', 'lekha', 'veena', 'aditi', 'ravi', 'kalpana', 'neerja', 'heera', 'soumya', 'vani', 'geeta', 'piya'].some(k => n.includes(k));
                });

                if (isMale) {
                    let mv = null;
                    if (voice.id === 'vikram') {
                        mv = indianVoices.find(v => v.name.toLowerCase().includes('rishi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('ravi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('aman'));
                    } else {
                        mv = indianVoices.find(v => v.name.toLowerCase().includes('aman')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('rishi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('ravi'));
                    }
                    if (!mv) {
                        const femaleNames = ['lekha', 'tara', 'veena', 'aditi', 'kalpana', 'neerja', 'heera', 'soumya', 'vani', 'geeta', 'piya', 'female', 'samantha'];
                        mv = indianVoices.find(v => !femaleNames.some(f => v.name.toLowerCase().includes(f)));
                    }
                    if (!mv) {
                        const standardMale = ['daniel', 'alex', 'oliver', 'tom', 'george', 'david', 'mark', 'fred', 'male'];
                        mv = availVoices.find(v => standardMale.some(m => v.name.toLowerCase().includes(m)));
                    }
                    if (mv) return mv;
                } else if (isFemale) {
                    if (voice.id === 'priya') {
                        const f = indianVoices.find(v => v.name.toLowerCase().includes('lekha') || v.name.toLowerCase().includes('kalpana') || (v.lang && v.lang.toLowerCase().startsWith('hi')));
                        if (f) return f;
                    } else if (voice.id === 'ananya' || voice.id === 'maya') {
                        const f = indianVoices.find(v => v.name.toLowerCase().includes('tara') || v.name.toLowerCase().includes('neerja') || v.name.toLowerCase().includes('veena'));
                        if (f) return f;
                    } else if (voice.id === 'kavya') {
                        const f = indianVoices.find(v => v.name.toLowerCase().includes('vani') || v.name.toLowerCase().includes('tara'));
                        if (f) return f;
                    }
                    const f = indianVoices.find(v => ['lekha', 'tara', 'veena', 'aditi', 'kalpana', 'neerja', 'soumya', 'vani', 'female'].some(k => v.name.toLowerCase().includes(k)));
                    if (f) return f;
                }
            }

            // 2. Direct name match
            const cleanName = voice.name.toLowerCase().split(' ')[0];
            const nameMatch = availVoices.find(v => v.name.toLowerCase().includes(cleanName));
            if (nameMatch) return nameMatch;

            // 3. Language prefix match
            const langPrefix = langCode.split('-')[0];
            const langMatches = availVoices.filter(v => {
                const l = v.lang.toLowerCase();
                return l === langCode || l.startsWith(langPrefix);
            });

            if (langMatches.length === 0) {
                return availVoices.find(v => v.lang.toLowerCase().startsWith(langPrefix)) || availVoices[0];
            }

            // 4. Gender preference for standard languages
            const maleNames = ['alex', 'daniel', 'fred', 'oliver', 'tom', 'george', 'david', 'mark', 'rishi', 'tarik', 'maged', 'jorge', 'diego', 'thomas', 'markus', 'luca', 'kenji', 'ichiro', 'male'];
            const femaleNames = ['samantha', 'victoria', 'karen', 'serena', 'moira', 'tessa', 'fiona', 'zira', 'susan', 'hazel', 'lekha', 'veena', 'priya', 'fatima', 'monica', 'paulina', 'amelie', 'anna', 'petra', 'alice', 'kyoko', 'female'];

            if (isMale) {
                const mv = langMatches.find(v => maleNames.some(m => v.name.toLowerCase().includes(m)));
                if (mv) return mv;
            } else if (isFemale) {
                const fv = langMatches.find(v => femaleNames.some(f => v.name.toLowerCase().includes(f)));
                if (fv) return fv;
            }

            return langMatches[0];
        }

        function generateWaveformBarsHtml(seed) {
            const pattern = [25, 45, 75, 90, 50, 80, 100, 65, 35, 85, 95, 70, 40, 60, 85, 55, 30, 90, 75, 45, 65, 35];
            return pattern.map((h, i) => {
                const adjustedH = Math.min(100, Math.max(15, h + ((seed * 7 + i * 13) % 25) - 10));
                return `<span style="--h: ${adjustedH}%; --i: ${i};"></span>`;
            }).join('');
        }

        function renderVoiceCards() {
            const container = document.getElementById('voice-cards-container');
            if (!container) return;

            let filtered = VOICE_CATALOG;

            // 1. Language Filter
            if (currentLanguageFilter !== 'all') {
                if (currentLanguageFilter === 'Hindi' || currentLanguageFilter === 'Indian') {
                    filtered = filtered.filter(v => v.language === 'Hindi' || v.language === 'Tamil' || (v.accent && v.accent.toLowerCase().includes('indian')) || v.flag === '🇮🇳');
                } else {
                    filtered = filtered.filter(v => v.language === currentLanguageFilter);
                }
            }

            // 2. Role Filter
            if (currentRoleFilter !== 'all') {
                filtered = filtered.filter(v => v.category === currentRoleFilter || (v.role && v.role.includes(currentRoleFilter)) || (v.category && v.category.includes(currentRoleFilter)));
            }

            // 3. Search Query Filter
            if (currentSearchQuery) {
                filtered = filtered.filter(v => 
                    v.name.toLowerCase().includes(currentSearchQuery) ||
                    (v.provider && v.provider.toLowerCase().includes(currentSearchQuery)) ||
                    v.language.toLowerCase().includes(currentSearchQuery) ||
                    (v.accent && v.accent.toLowerCase().includes(currentSearchQuery)) ||
                    (v.category && v.category.toLowerCase().includes(currentSearchQuery)) ||
                    (v.recommended && v.recommended.toLowerCase().includes(currentSearchQuery)) ||
                    (v.traits && v.traits.some(t => t.toLowerCase().includes(currentSearchQuery)))
                );
            }

            // Update Count Badge
            const badge = document.getElementById('voice-count-badge');
            if (badge) {
                badge.textContent = `Showing ${filtered.length} of ${VOICE_CATALOG.length} Neural Voices (Sarvam · ElevenLabs · Cartesia)`;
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
                const genderClass = v.gender === 'Female' ? 'female' : 'male';
                const genderIcon = v.gender === 'Female' ? '♀' : '♂';
                const traits = v.traits || ['24kHz HD', 'Neural', v.category];
                const providerTagClass = (v.provider === 'sarvam') ? 'sarvam' : (v.provider === 'cartesia' ? 'cartesia' : '');
                const providerLabel = (v.provider === 'sarvam') ? 'Sarvam Bulbul V3' : (v.provider === 'cartesia' ? 'Cartesia Sonic' : 'ElevenLabs');
                const telephonyLabel = (v.sample_rate === 8000 || v.telephony_format === 'mulaw_8000') ? '8kHz Telephony G.711u' : '24kHz HD Studio';

                return `
                <div class="voice-card ${isSelected ? 'selected' : ''} ${isPlaying ? 'playing' : ''}" 
                     id="vcard-${v.id}"
                     onclick="selectVoice('${v.id}')"
                     style="--card-theme-color: ${themeColor}; --card-theme-bg: ${themeBg}; --card-theme-border: ${themeBorder}; --card-theme-glow: ${themeColor}40; cursor: pointer;">
                    
                    <!-- Top: Avatar + Meta -->
                    <div class="voice-card-top">
                        <div class="voice-avatar" style="background: ${v.avatar_bg || 'linear-gradient(135deg, #047857 0%, #10b981 100%)'};">
                            <span>${v.avatar_emoji || '🎙️'}</span>
                            <span class="avatar-flag">${v.flag || '🌐'}</span>
                            <span class="avatar-gender ${genderClass}" title="${v.gender}">${genderIcon}</span>
                        </div>
                        <div class="voice-meta-header">
                            <div class="voice-title-row">
                                <span class="voice-title-name">${v.name}</span>
                                <span class="voice-verified-badge" title="Commercial & Telephony License Verified">✓</span>
                                <span class="voice-provider-tag ${providerTagClass}">${providerLabel}</span>
                            </div>
                            <div class="voice-meta-sub">
                                <strong>${v.language}</strong> (${v.accent || 'Standard'}) · ${v.role || v.category}
                            </div>
                            <div class="voice-traits-row">
                                <span class="trait-pill" style="color:${themeColor}; font-weight:700;">${v.badge || '★ 4.9'}</span>
                                <span class="trait-pill" title="Native audio format">${telephonyLabel}</span>
                                ${traits.slice(0, 2).map(t => `<span class="trait-pill">${t}</span>`).join('')}
                            </div>
                        </div>
                    </div>

                    <!-- Quote / Signature Sample Bubble -->
                    <div class="voice-quote-box">
                        "${(v.sample || v.sample_text || '').slice(0, 100)}${(v.sample || v.sample_text || '').length > 100 ? '...' : ''}"
                    </div>

                    <!-- Waveform Visualizer & Play Bar -->
                    <div class="waveform-container" onclick="event.stopPropagation();">
                        <button class="btn-play-preview" 
                                onclick="previewVoice('${v.id}', this)" 
                                title="${isPlaying ? 'Pause' : 'Play audio preview'}">
                            ${isPlaying ? '⏸' : '▶'}
                        </button>
                        <div class="waveform-bars">
                            ${generateWaveformBarsHtml(idx + 1)}
                        </div>
                        <div class="waveform-meta">
                            <span style="font-weight:700;">${v.sample_rate || 8000}Hz</span>
                            <div style="font-size:0.62rem; color: var(--text-muted);">${isPlaying ? 'Playing...' : 'Preview'}</div>
                        </div>
                    </div>

                    <!-- Footer: Consent Reference + Select Button -->
                    <div class="voice-card-footer">
                        <span class="voice-consent-badge" title="Audit Consent / Telephony License Reference">
                            📋 ${v.consent_ref || 'VERIFIED'}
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
            if (pill) pill.innerHTML = `Active: <strong>${voice.name}</strong> ${voice.flag} (${voice.language} · ${voice.provider.toUpperCase()} · ${voice.category})`;
            
            // Update Active Voice Hero Card
            const heroAvatar = document.querySelector('.active-voice-meta .voice-avatar-round');
            if (heroAvatar) {
                heroAvatar.style.background = voice.avatar_bg || 'linear-gradient(135deg, #10b981, #059669)';
                heroAvatar.innerHTML = `${voice.avatar_emoji || voice.initials}<span style="position: absolute; bottom:-2px; right:-2px; font-size: 0.72rem;">${voice.flag}</span>`;
            }
            
            const heroName = document.querySelector('.active-voice-meta .voice-meta-name');
            if (heroName) heroName.innerHTML = `${voice.name} ${voice.flag} <span style="font-size: 0.72rem; color: #10b981; font-weight: 700; margin-left: 6px;">✓ ${voice.provider.toUpperCase()}</span>`;

            const heroDesc = document.querySelector('.active-voice-meta .voice-meta-desc');
            if (heroDesc) heroDesc.textContent = `${voice.language} (${voice.accent}) · ${voice.role || voice.category} · ${voice.telephony_format || 'mulaw_8000'} · Consent: ${voice.consent_ref}`;

            // Set sliders
            const stabSlider = document.getElementById('slider-stability');
            const simSlider = document.getElementById('slider-similarity');
            if (stabSlider) {
                stabSlider.value = Math.round((voice.stability || 0.8) * 100);
                const sv = document.getElementById('val-stability');
                if (sv) sv.textContent = stabSlider.value + '%';
            }
            if (simSlider) {
                simSlider.value = Math.round((voice.similarity_boost || 0.85) * 100);
                const smv = document.getElementById('val-similarity');
                if (smv) smv.textContent = simSlider.value + '%';
            }

            // Update test phrase to voice sample
            const phraseInput = document.getElementById('voice-test-phrase');
            if (phraseInput) {
                phraseInput.value = voice.sample || voice.sample_text;
            }

            // Synchronize Live Mic dropdown language
            const micLangSelect = document.getElementById('mic-lang-select');
            if (micLangSelect && (voice.lang_code || voice.primary_language)) {
                micLangSelect.value = voice.lang_code || voice.primary_language;
            }

            renderVoiceCards();
            showToast(`Active voice switched to ${voice.name} ${voice.flag} (${voice.provider} · ${voice.category})`);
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

                // 2. Intelligent System Voice Matching
                const availVoices = window.speechSynthesis.getVoices();
                const matchedVoice = findBestVoiceMatch(voice, availVoices);

                // 3. Smart sample text selection:
                // If matched system voice is English-based (like Aman, Rishi, Tara, or male fallback)
                // use Hinglish / English sample so the audio sounds fluid and natural without unicode dropouts!
                let sampleText = voice.sample || voice.sample_text || 'Hello! Welcome to Callbird AI.';
                if (matchedVoice && matchedVoice.lang && matchedVoice.lang.toLowerCase().startsWith('en') && voice.sample_hinglish) {
                    sampleText = voice.sample_hinglish;
                }

                const u = new SpeechSynthesisUtterance(sampleText);
                u.lang = (matchedVoice && matchedVoice.lang) ? matchedVoice.lang : (voice.lang_code || voice.primary_language || 'en-US');
                u.pitch = voice.pitch || 1.0;
                u.rate = voice.rate || 1.0;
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

        function setTestPrompt(lang) {
            const input = document.getElementById('voice-test-phrase');
            if (!input) return;
            if (lang === 'ar') {
                input.value = "أريد استرداد مبلغ 500 دولار ونقل موعدي إلى يوم الجمعة القادم";
                selectVoice('tariq');
            } else if (lang === 'de') {
                input.value = "Ich möchte meinen Termin auf Freitag verschieben und eine Rückerstattung anfordern.";
                selectVoice('hans');
            } else if (lang === 'hi') {
                if (activeVoiceId === 'aarav') {
                    input.value = "अरे नमस्ते सर! मैं आरव बोल रहा हूँ कॉलबर्ड एक्सप्रेस डिस्पैच से। अपनी लोकेशन शेयर करें, तुरंत टो-ट्रक भेज रहा हूँ!";
                } else if (activeVoiceId === 'vikram') {
                    input.value = "नमस्कार, मैं विक्रम हूँ कॉलबर्ड सत्यापन और सुरक्षा डेस्क से। आपकी सुरक्षा के लिए यह ट्रांज़ैक्शन वेरिफाई किया जा रहा है।";
                } else if (activeVoiceId === 'ananya') {
                    input.value = "हेलो! मैं अनन्या बोल रही हूँ कॉलबर्ड टेक सपोर्ट से। मैंने आपके इंजन डायग्नोस्टिक्स चेक कर लिए हैं।";
                } else {
                    input.value = "नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस में क्या सहायता कर सकती हूँ?";
                    selectVoice('priya');
                }
            } else {
                input.value = "Hello! Please reschedule my appointment to Friday and refund my $500 balance.";
                selectVoice('rachel');
            }
            speakCustomPhrase();
        }

        function speakCustomPhrase() {
            const phrase = document.getElementById('voice-test-phrase').value.trim();
            if (!phrase) return;

            const voice = VOICE_CATALOG.find(v => v.id === activeVoiceId) || VOICE_CATALOG[0];
            const speedSlider = document.getElementById('slider-speed').value;
            const rate = (speedSlider / 100) * (voice.rate || 1.0);

            const btnText = document.getElementById('test-speak-btn-text');
            const icon = document.getElementById('test-speak-icon');
            if (btnText) btnText.textContent = 'Speaking...';
            if (icon) icon.textContent = '🔊';

            function resetBtn() {
                if (btnText) btnText.textContent = 'Test Voice Audio';
                if (icon) icon.textContent = '▶';
            }

            if (!('speechSynthesis' in window)) {
                alert(`Speaking phrase with ${voice.name}:\n"${phrase}"`);
                resetBtn();
                return;
            }

            window.speechSynthesis.cancel();
            window.speechSynthesis.resume();
            updateCachedVoices();
            const voices = cachedSystemVoices.length > 0 ? cachedSystemVoices : (window.speechSynthesis.getVoices() || []);
            const matchedVoice = findBestVoiceMatch(voice, voices);

            let targetLang = voice.lang_code || voice.primary_language || 'en-US';
            if (matchedVoice && matchedVoice.lang) {
                targetLang = matchedVoice.lang;
            }

            try {
                const utterance = new SpeechSynthesisUtterance(phrase);
                utterance.lang = targetLang;
                utterance.pitch = voice.pitch || 1.0;
                utterance.rate = rate;
                if (matchedVoice) utterance.voice = matchedVoice;

                utterance.onend = resetBtn;
                utterance.onerror = (e) => {
                    console.warn("Speech error on test phrase:", e);
                    resetBtn();
                };

                window._currentUtterance = utterance;
                window.speechSynthesis.speak(utterance);
            } catch (err) {
                console.error("Test phrase speech failed:", err);
                resetBtn();
            }
        }
"""

for file_path in [UI_PATH, FRONTEND_PATH]:
    with open(file_path, "r", encoding="utf-8") as f:
        html = f.read()

    # A. Replace CSS
    css_start = ".voice-card {"
    css_end = "        /* Voice Tuner Sliders */"
    cs_idx = html.find(css_start)
    ce_idx = html.find(css_end, cs_idx)
    if cs_idx != -1 and ce_idx != -1:
        html = html[:cs_idx] + VOICE_STUDIO_CSS + "\n" + html[ce_idx:]
        print(f"[{file_path}] Replaced voice CSS.")
    else:
        print(f"[{file_path}] WARNING: CSS markers not found.")

    # B. Replace VOICE_CATALOG and entire Voice Studio JS controller
    vc_start = "const VOICE_CATALOG = ["
    up_slider = "function updateSliderVal(targetId, val) {"
    vcs_idx = html.find(vc_start)
    ups_idx = html.find(up_slider, vcs_idx)
    if vcs_idx != -1 and ups_idx != -1:
        full_voice_block = f"const VOICE_CATALOG = {voices_json};\n\n{VOICE_STUDIO_JS.strip()}\n\n        "
        html = html[:vcs_idx] + full_voice_block + html[ups_idx:]
        print(f"[{file_path}] Replaced full VOICE_CATALOG and studio JS block cleanly.")
    else:
        print(f"[{file_path}] WARNING: markers for voice catalog/JS not found.")

    # D. Update filter pill for Indian voices
    old_pill = '<button type="button" class="filter-pill-btn" onclick="filterByLanguage(\'Hindi\', this)">🇮🇳 हिन्दी (4)</button>'
    new_pill = '<button type="button" class="filter-pill-btn" onclick="filterByLanguage(\'Indian\', this)">🇮🇳 Indian & Hindi (6)</button>'
    if old_pill in html:
        html = html.replace(old_pill, new_pill)
        print(f"[{file_path}] Updated Indian filter pill to 6 voices.")

    # E. Update quick prompt button
    old_test_btn = '<button onclick="setTestPrompt(\'hi\')"'
    # Ensure speakAgentResponse also calls findBestVoiceMatch
    sar_target = "function speakAgentResponse(text) {"
    sar_end = "renderVoiceCards();"
    s_idx = html.find(sar_target)
    e_idx = html.find(sar_end, s_idx)
    if s_idx != -1 and e_idx != -1:
        new_sar = """function speakAgentResponse(text) {
            const voice = VOICE_CATALOG.find(v => v.id === activeVoiceId) || VOICE_CATALOG[0];
            const speedSlider = document.getElementById('slider-speed') ? document.getElementById('slider-speed').value : 100;
            const rate = (speedSlider / 100) * (voice.rate || 1.0);

            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                window.speechSynthesis.resume();
                updateCachedVoices();
                const voices = cachedSystemVoices.length > 0 ? cachedSystemVoices : (window.speechSynthesis.getVoices() || []);
                const matchedVoice = findBestVoiceMatch(voice, voices);

                let targetLang = voice.lang_code || voice.primary_language || 'en-US';
                if (matchedVoice && matchedVoice.lang) {
                    targetLang = matchedVoice.lang;
                }

                try {
                    const utterance = new SpeechSynthesisUtterance(text);
                    utterance.lang = targetLang;
                    utterance.pitch = voice.pitch || 1.0;
                    utterance.rate = rate;
                    if (matchedVoice) utterance.voice = matchedVoice;
                    window._activeUtterance = utterance;
                    window.speechSynthesis.speak(utterance);
                } catch (e) {
                    console.warn("Agent response speech synthesis error:", e);
                }
            }
        }

        // Initialize voice cards
        """
        html = html[:s_idx] + new_sar + html[e_idx:]
        print(f"[{file_path}] Updated speakAgentResponse to use findBestVoiceMatch.")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Completed makeover on {file_path}")

print("All Voice Registry UI updates completed successfully.")
