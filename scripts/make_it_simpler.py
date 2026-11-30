#!/usr/bin/env python3
"""
Make Callbird Studio dramatically simpler and cleaner:
1. Hide redundant .studio-header when embedded in iframe (single master header only!)
2. Simplify Voice Studio cards to clean, compact, modern rows (avatar + name + dialect + play + select)
3. Streamline filter toolbar to a single clean search + language pills row
4. Clean up Phone Simulator (remove gray spectrum analyzer block, clean conversation feed)
"""

import os
import re

files = [
    os.path.abspath("ui/index.html"),
    os.path.abspath("frontend/public/dashboard.html"),
    os.path.abspath("frontend/dashboards/index.html")
]

simpler_css = """
        /* --- Stitch Ultra-Simple Clean Overrides --- */
        body.is-embedded .studio-header {
            display: none !important;
        }

        .content-container {
            padding: 20px 24px !important;
            gap: 16px !important;
        }

        /* Simplified Voice Card: Compact & Minimal */
        .voice-card {
            padding: 10px 14px !important;
            border-radius: 8px !important;
            border: 1px solid var(--border) !important;
            background: var(--bg-card) !important;
            transition: all 0.15s ease !important;
            cursor: pointer;
        }
        .voice-card:hover {
            border-color: #0284c7 !important;
            background: var(--bg-card-subtle) !important;
        }
        .voice-card.selected {
            border-color: #0284c7 !important;
            background: rgba(2, 132, 199, 0.05) !important;
            box-shadow: 0 0 0 1px #0284c7 !important;
        }

        /* Simplified 1-Column or 2-Column Grid */
        .voice-studio-grid {
            display: grid !important;
            grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)) !important;
            gap: 8px !important;
        }

        /* Simplified Simulator */
        #tour-simulator {
            border-radius: 10px !important;
            border: 1px solid var(--border) !important;
        }
        .sim-feed {
            max-height: 280px !important;
            min-height: 200px !important;
        }
"""

for path in files:
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Inject simpler CSS
    if "/* --- Stitch Ultra-Simple Clean Overrides --- */" not in content:
        content = content.replace("</style>", simpler_css + "\n    </style>")

    # 2. Simplify renderVoiceCards() function
    old_card_template_regex = r'container\.innerHTML = filtered\.map\(\(v, idx\) => \{.*?return `\s*<div class="voice-card.*?</div\s*>\s*`;\s*\}\)\.join\(\'\'\);'
    
    new_card_template = """container.innerHTML = filtered.map((v, idx) => {
                const isSelected = v.id === activeVoiceId;
                const isPlaying = currentlyPlayingVoiceId === v.id;
                const flag = v.flag || '🎙️';
                
                return `
                <div class="voice-card ${isSelected ? 'selected' : ''}" 
                     id="vcard-${v.id}"
                     onclick="selectVoice('${v.id}')">
                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px;">
                        <!-- Left: Avatar + Name + Language -->
                        <div style="display: flex; align-items: center; gap: 10px; min-width: 0;">
                            <div style="width: 36px; height: 36px; border-radius: 8px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1.1rem; flex-shrink: 0;">
                                ${flag}
                            </div>
                            <div style="min-width: 0;">
                                <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); display: flex; align-items: center; gap: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                                    <span>${v.name}</span>
                                    <span style="font-size: 0.65rem; font-weight: 600; background: var(--bg-card-subtle); color: var(--text-muted); padding: 1px 6px; border-radius: 4px; border: 1px solid var(--border);">${v.category || 'Support'}</span>
                                </div>
                                <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                                    ${v.language} · ${v.accent || 'Standard'}
                                </div>
                            </div>
                        </div>

                        <!-- Right: Play + Select Actions -->
                        <div style="display: flex; align-items: center; gap: 6px; flex-shrink: 0;" onclick="event.stopPropagation();">
                            <button class="btn-play-preview" 
                                    onclick="previewVoice('${v.id}', this)" 
                                    title="${isPlaying ? 'Pause' : 'Play audio sample'}"
                                    style="width: 30px; height: 30px; border-radius: 6px; background: var(--bg-card-subtle); border: 1px solid var(--border); display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 0.75rem; color: var(--text-main);">
                                ${isPlaying ? '⏸' : '▶'}
                            </button>
                            <button class="btn-use-voice" 
                                    onclick="selectVoice('${v.id}')"
                                    style="padding: 5px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; cursor: pointer; border: none; ${isSelected ? 'background: #0284c7; color: #fff;' : 'background: #0c3547; color: #fff;'}">
                                ${isSelected ? '✓ Active' : 'Select'}
                            </button>
                        </div>
                    </div>
                </div>
                `;
            }).join('');"""

    if re.search(old_card_template_regex, content, flags=re.DOTALL):
        content = re.sub(old_card_template_regex, new_card_template, content, count=1, flags=re.DOTALL)
        print(f"Simplified voice card template in {path}")

    # 3. Simplify Filter Toolbar: single row with search + compact language pills
    old_toolbar_regex = r'<div class="voice-studio-controls-bar".*?<!-- Voice Cards Grid -->'
    new_toolbar = """<div class="voice-studio-controls-bar" style="display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; flex-wrap: wrap;">
                                <div style="flex: 1; min-width: 200px; max-width: 320px;">
                                    <input type="text" id="voice-search-input" class="text-input" aria-label="Search voices" placeholder="🔍 Search voices..." oninput="onVoiceSearch(this.value)" style="padding: 6px 12px; width: 100%; border-radius: 6px; font-size: 0.8rem; border: 1px solid var(--border);" />
                                </div>
                                <div style="display: flex; gap: 4px; overflow-x: auto; align-items: center;">
                                    <button type="button" class="filter-pill-btn active" onclick="filterByLanguage('all', this)" style="padding: 4px 10px; font-size: 0.74rem;">All (14)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('English', this)" style="padding: 4px 10px; font-size: 0.74rem;">🇺🇸 English</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Indian', this)" style="padding: 4px 10px; font-size: 0.74rem;">🇮🇳 Hindi</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Arabic', this)" style="padding: 4px 10px; font-size: 0.74rem;">🇸🇦 Arabic</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('German', this)" style="padding: 4px 10px; font-size: 0.74rem;">🇩🇪 German</button>
                                </div>
                            </div>
                            <!-- Voice Cards Grid -->"""
    
    if re.search(old_toolbar_regex, content, flags=re.DOTALL):
        content = re.sub(old_toolbar_regex, new_toolbar, content, count=1, flags=re.DOTALL)
        print(f"Simplified filter toolbar in {path}")

    # 4. Remove empty voice spectrum equalizer box from Phone Simulator
    old_spectrum_box = r'<!-- Live Audio Waveform Equalizer -->\s*<div style="background: var\(--bg-card\); border: 1px solid var\(--border\); border-radius: 8px; padding: 10px; text-align: center; margin-bottom: 12px;">.*?</div>\s*</div>'
    if re.search(old_spectrum_box, content, flags=re.DOTALL):
        content = re.sub(old_spectrum_box, '<!-- Audio stream visualizer handled dynamically -->', content, count=1, flags=re.DOTALL)
        print(f"Removed redundant spectrum box from {path}")

    # 5. Simplify Card Header for Voice Studio
    old_vstudio_header = """<div class="card-title" style="display: flex; align-items: center; gap: 8px;">
                                        Voice Synthesis & Acoustic Parameters
                                        <span class="nav-badge-new">14 Neural Voices · 6 Languages</span>
                                    </div>
                                    <div class="card-desc">High-fidelity neural voices with sub-180ms latency. TTS Engine: Edge-TTS / ElevenLabs Turbo v2.5</div>"""
    new_vstudio_header = """<div class="card-title" style="display: flex; align-items: center; gap: 8px;">
                                        Select Voice Model
                                    </div>
                                    <div class="card-desc">Choose an acoustic persona for telephone and WebRTC calls.</div>"""
    if old_vstudio_header in content:
        content = content.replace(old_vstudio_header, new_vstudio_header)
        print(f"Simplified voice studio title in {path}")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {path}")

