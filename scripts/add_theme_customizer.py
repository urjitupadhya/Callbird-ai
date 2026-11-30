#!/usr/bin/env python3
"""
Add Theme Customizer Modal & Engine and Enhance Onboarding Flow across Callbird Studio Dashboards.
Allows users to customize themes (presets + custom color pickers) as per their will from settings.
"""

import os

files_to_update = [
    os.path.abspath("ui/index.html"),
    os.path.abspath("frontend/public/dashboard.html"),
    os.path.abspath("frontend/dashboards/index.html")
]

theme_modal_html = """
    <!-- Theme & Appearance Customizer Modal -->
    <div id="theme-customizer-modal" class="onboarding-modal-backdrop" style="display: none;" onclick="if(event.target===this) closeThemeCustomizer()">
        <div class="onboarding-card" style="max-width: 620px;">
            <div class="onboarding-header">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="font-size: 1.4rem;">🎨</span>
                    <div>
                        <h2 style="font-size: 1.15rem; font-weight: 800; color: var(--text-main); margin: 0;">Customize Theme &amp; Appearance</h2>
                        <p style="font-size: 0.76rem; color: var(--text-muted); margin: 2px 0 0 0;">Choose a designer preset or build your own custom color palette.</p>
                    </div>
                </div>
                <button onclick="closeThemeCustomizer()" style="background: transparent; border: none; font-size: 1.3rem; cursor: pointer; color: var(--text-muted);">&times;</button>
            </div>

            <div class="onboarding-body" style="padding: 20px 24px;">
                <!-- Preset Grid -->
                <h4 style="font-size: 0.82rem; font-weight: 700; color: var(--text-main); text-transform: uppercase; letter-spacing: 0.05em; margin: 0 0 12px 0;">Designer Presets</h4>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin-bottom: 20px;" id="theme-presets-grid">
                    <!-- Preset 1: Callbird Blue & White -->
                    <div class="theme-preset-card active" onclick="applyThemePreset('callbird_blue')" id="preset-callbird_blue" style="border: 2px solid var(--border-focus); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">💎 Blue &amp; White</span>
                            <span style="font-size: 0.65rem; background: #0c3547; color: #fff; padding: 2px 6px; border-radius: 4px;">Default</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 2; background: #0c3547;" title="Navy Primary"></div>
                            <div style="flex: 2; background: #0284c7;" title="Sky Blue Accent"></div>
                            <div style="flex: 3; background: #ffffff;" title="White Card"></div>
                            <div style="flex: 3; background: #f8fafc;" title="Slate Canvas"></div>
                        </div>
                    </div>

                    <!-- Preset 2: Obsidian Dark -->
                    <div class="theme-preset-card" onclick="applyThemePreset('obsidian_dark')" id="preset-obsidian_dark" style="border: 1px solid var(--border); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">🌙 Obsidian Dark</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 3; background: #060b13;" title="OLED Dark"></div>
                            <div style="flex: 3; background: #0f1c30;" title="Dark Blue Card"></div>
                            <div style="flex: 2; background: #0284c7;" title="Electric Blue"></div>
                            <div style="flex: 2; background: #38bdf8;" title="Cyan Accent"></div>
                        </div>
                    </div>

                    <!-- Preset 3: Emerald Forest -->
                    <div class="theme-preset-card" onclick="applyThemePreset('emerald_forest')" id="preset-emerald_forest" style="border: 1px solid var(--border); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">🌲 Emerald Forest</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 2; background: #257c52;" title="Forest Green"></div>
                            <div style="flex: 2; background: #10b981;" title="Emerald Green"></div>
                            <div style="flex: 3; background: #ffffff;" title="White Card"></div>
                            <div style="flex: 3; background: #f7f9f5;" title="Pale Mint Canvas"></div>
                        </div>
                    </div>

                    <!-- Preset 4: Royal Indigo -->
                    <div class="theme-preset-card" onclick="applyThemePreset('royal_indigo')" id="preset-royal_indigo" style="border: 1px solid var(--border); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">🔮 Royal Indigo</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 2; background: #1e1b4b;" title="Deep Indigo"></div>
                            <div style="flex: 2; background: #6366f1;" title="Indigo Accent"></div>
                            <div style="flex: 3; background: #ffffff;" title="White Card"></div>
                            <div style="flex: 3; background: #f5f3ff;" title="Lavender Canvas"></div>
                        </div>
                    </div>

                    <!-- Preset 5: Amber Executive -->
                    <div class="theme-preset-card" onclick="applyThemePreset('amber_executive')" id="preset-amber_executive" style="border: 1px solid var(--border); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">⚡ Amber Warmth</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 2; background: #451a03;" title="Dark Bronze"></div>
                            <div style="flex: 2; background: #d97706;" title="Warm Amber"></div>
                            <div style="flex: 3; background: #ffffff;" title="White Card"></div>
                            <div style="flex: 3; background: #fffbeb;" title="Warm Amber Canvas"></div>
                        </div>
                    </div>

                    <!-- Preset 6: Rose Minimal -->
                    <div class="theme-preset-card" onclick="applyThemePreset('rose_minimal')" id="preset-rose_minimal" style="border: 1px solid var(--border); border-radius: 10px; padding: 12px; cursor: pointer; background: var(--bg-card); transition: all 0.2s ease;">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                            <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-main);">🌸 Rose Minimal</span>
                        </div>
                        <div style="display: flex; gap: 5px; height: 18px; border-radius: 4px; overflow: hidden; border: 1px solid rgba(0,0,0,0.1);">
                            <div style="flex: 2; background: #4c0519;" title="Deep Rose"></div>
                            <div style="flex: 2; background: #e11d48;" title="Rose Accent"></div>
                            <div style="flex: 3; background: #ffffff;" title="White Card"></div>
                            <div style="flex: 3; background: #fff1f2;" title="Rose Petal Canvas"></div>
                        </div>
                    </div>
                </div>

                <!-- Custom Color Picker -->
                <h4 style="font-size: 0.82rem; font-weight: 700; color: var(--text-main); text-transform: uppercase; letter-spacing: 0.05em; margin: 0 0 12px 0;">Custom Color Controls</h4>
                <div style="background: var(--bg-card-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 12px;">
                    <div style="display: flex; items-center; justify-content: space-between;">
                        <div>
                            <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-main);">Primary Accent Color</div>
                            <div style="font-size: 0.72rem; color: var(--text-muted);">Used for buttons, active tabs, pulse indicators &amp; highlights.</div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px;">
                            <input type="color" id="custom-accent-picker" value="#0284c7" onchange="applyCustomAccentColor(this.value)" style="width: 38px; height: 38px; border-radius: 8px; border: 1px solid var(--border); cursor: pointer; background: transparent;" />
                            <span id="custom-accent-hex" style="font-family: var(--font-mono); font-size: 0.75rem; font-weight: 600; color: var(--text-main);">#0284c7</span>
                        </div>
                    </div>

                    <div style="display: flex; items-center; justify-content: space-between; padding-top: 8px; border-top: 1px solid var(--border-subtle);">
                        <div>
                            <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-main);">Background Mode</div>
                            <div style="font-size: 0.72rem; color: var(--text-muted);">Switch overall canvas between light and dark palette.</div>
                        </div>
                        <div style="display: flex; gap: 6px;">
                            <button type="button" onclick="setCanvasMode('light')" class="mode-tab-btn active" id="btn-mode-light" style="padding: 6px 14px; font-size: 0.75rem;">☀️ Light</button>
                            <button type="button" onclick="setCanvasMode('dark')" class="mode-tab-btn" id="btn-mode-dark" style="padding: 6px 14px; font-size: 0.75rem;">🌙 Dark</button>
                        </div>
                    </div>
                </div>
            </div>

            <div class="onboarding-footer">
                <button type="button" onclick="resetThemeDefaults()" style="background: transparent; border: 1px solid var(--border); padding: 8px 16px; border-radius: 8px; font-size: 0.8rem; font-weight: 600; color: var(--text-muted); cursor: pointer;">
                    ↺ Reset to Default
                </button>
                <button type="button" onclick="closeThemeCustomizer()" style="background: var(--accent-primary); color: #fff; border: none; padding: 8px 22px; border-radius: 8px; font-size: 0.8rem; font-weight: 700; cursor: pointer;">
                    Save &amp; Apply
                </button>
            </div>
        </div>
    </div>
"""

theme_js = """
    // --- Complete Theme Customizer Engine ---
    const THEME_PRESETS = {
        callbird_blue: {
            theme: 'light',
            canvas: '#f8fafc',
            sidebar: '#ffffff',
            card: '#ffffff',
            cardSubtle: '#f1f5f9',
            border: '#e2e8f0',
            borderSubtle: '#f1f5f9',
            borderFocus: '#0284c7',
            textMain: '#0c3547',
            textMuted: '#475569',
            accentPrimary: '#0c3547',
            accentSecondary: '#0284c7',
            brandBadge: 'linear-gradient(135deg, #0c3547 0%, #0284c7 100%)'
        },
        obsidian_dark: {
            theme: 'dark',
            canvas: '#060b13',
            sidebar: '#0a1220',
            card: '#0f1c30',
            cardSubtle: '#091322',
            border: '#162742',
            borderSubtle: '#121e33',
            borderFocus: '#0284c7',
            textMain: '#f0f9ff',
            textMuted: '#829cb8',
            accentPrimary: '#0284c7',
            accentSecondary: '#38bdf8',
            brandBadge: 'linear-gradient(135deg, #0f1c30 0%, #0284c7 100%)'
        },
        emerald_forest: {
            theme: 'light',
            canvas: '#f7f9f5',
            sidebar: '#ffffff',
            card: '#ffffff',
            cardSubtle: '#f2f6f0',
            border: '#e2ece0',
            borderSubtle: '#edf3ec',
            borderFocus: '#10b981',
            textMain: '#14281e',
            textMuted: '#4b6656',
            accentPrimary: '#257c52',
            accentSecondary: '#10b981',
            brandBadge: 'linear-gradient(135deg, #257c52 0%, #10b981 100%)'
        },
        royal_indigo: {
            theme: 'light',
            canvas: '#f5f3ff',
            sidebar: '#ffffff',
            card: '#ffffff',
            cardSubtle: '#ede9fe',
            border: '#ddd6fe',
            borderSubtle: '#ede9fe',
            borderFocus: '#6366f1',
            textMain: '#1e1b4b',
            textMuted: '#6b7280',
            accentPrimary: '#4338ca',
            accentSecondary: '#6366f1',
            brandBadge: 'linear-gradient(135deg, #4338ca 0%, #6366f1 100%)'
        },
        amber_executive: {
            theme: 'light',
            canvas: '#fffbeb',
            sidebar: '#ffffff',
            card: '#ffffff',
            cardSubtle: '#fef3c7',
            border: '#fde68a',
            borderSubtle: '#fef3c7',
            borderFocus: '#d97706',
            textMain: '#451a03',
            textMuted: '#78350f',
            accentPrimary: '#b45309',
            accentSecondary: '#f59e0b',
            brandBadge: 'linear-gradient(135deg, #b45309 0%, #f59e0b 100%)'
        },
        rose_minimal: {
            theme: 'light',
            canvas: '#fff1f2',
            sidebar: '#ffffff',
            card: '#ffffff',
            cardSubtle: '#ffe4e6',
            border: '#fecdd3',
            borderSubtle: '#ffe4e6',
            borderFocus: '#e11d48',
            textMain: '#4c0519',
            textMuted: '#881337',
            accentPrimary: '#be123c',
            accentSecondary: '#f43f5e',
            brandBadge: 'linear-gradient(135deg, #be123c 0%, #f43f5e 100%)'
        }
    };

    function openThemeCustomizer() {
        const modal = document.getElementById('theme-customizer-modal');
        if (modal) modal.style.display = 'flex';
    }

    function closeThemeCustomizer() {
        const modal = document.getElementById('theme-customizer-modal');
        if (modal) modal.style.display = 'none';
    }

    function applyThemePreset(key) {
        const p = THEME_PRESETS[key];
        if (!p) return;
        document.documentElement.setAttribute('data-theme', p.theme);
        const r = document.documentElement;
        r.style.setProperty('--bg-canvas', p.canvas);
        r.style.setProperty('--bg-sidebar', p.sidebar);
        r.style.setProperty('--bg-card', p.card);
        r.style.setProperty('--bg-card-subtle', p.cardSubtle);
        r.style.setProperty('--border', p.border);
        r.style.setProperty('--border-subtle', p.borderSubtle);
        r.style.setProperty('--border-focus', p.borderFocus);
        r.style.setProperty('--text-main', p.textMain);
        r.style.setProperty('--text-muted', p.textMuted);
        r.style.setProperty('--accent-primary', p.accentPrimary);
        r.style.setProperty('--accent-secondary', p.accentSecondary);
        r.style.setProperty('--accent-blue', p.accentSecondary);

        // Update active card styling
        document.querySelectorAll('.theme-preset-card').forEach(c => {
            c.style.border = '1px solid var(--border)';
        });
        const activeCard = document.getElementById('preset-' + key);
        if (activeCard) activeCard.style.border = '2px solid var(--border-focus)';

        const picker = document.getElementById('custom-accent-picker');
        const hex = document.getElementById('custom-accent-hex');
        if (picker) picker.value = p.accentSecondary;
        if (hex) hex.textContent = p.accentSecondary;

        try {
            localStorage.setItem('callbird_active_theme', JSON.stringify({ preset: key }));
        } catch(e) {}
    }

    function applyCustomAccentColor(colorHex) {
        const r = document.documentElement;
        r.style.setProperty('--accent-primary', colorHex);
        r.style.setProperty('--accent-secondary', colorHex);
        r.style.setProperty('--accent-blue', colorHex);
        r.style.setProperty('--border-focus', colorHex);

        const hex = document.getElementById('custom-accent-hex');
        if (hex) hex.textContent = colorHex;

        document.querySelectorAll('.theme-preset-card').forEach(c => {
            c.style.border = '1px solid var(--border)';
        });

        try {
            localStorage.setItem('callbird_active_theme', JSON.stringify({ customColor: colorHex }));
        } catch(e) {}
    }

    function setCanvasMode(mode) {
        document.documentElement.setAttribute('data-theme', mode);
        const btnL = document.getElementById('btn-mode-light');
        const btnD = document.getElementById('btn-mode-dark');
        if (btnL) btnL.classList.toggle('active', mode === 'light');
        if (btnD) btnD.classList.toggle('active', mode === 'dark');
        try {
            localStorage.setItem('callbird_theme', mode);
        } catch(e) {}
    }

    function resetThemeDefaults() {
        applyThemePreset('callbird_blue');
    }

    // Auto-load saved theme on boot
    (function initSavedTheme() {
        try {
            const raw = localStorage.getItem('callbird_active_theme');
            if (raw) {
                const data = JSON.parse(raw);
                if (data.preset && THEME_PRESETS[data.preset]) {
                    applyThemePreset(data.preset);
                } else if (data.customColor) {
                    applyCustomAccentColor(data.customColor);
                }
            }
        } catch(e) {}
    })();

    // Listen to parent frame commands (from Next.js console header)
    window.addEventListener('message', function(event) {
        if (!event.data) return;
        if (event.data.type === 'OPEN_THEME_CUSTOMIZER') {
            openThemeCustomizer();
        } else if (event.data.type === 'OPEN_ONBOARDING') {
            if (typeof openOnboardingWizard === 'function') {
                openOnboardingWizard();
            }
        }
    });
"""

for path in files_to_update:
    if not os.path.exists(path):
        continue
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    # 1. Add Theme Customizer button in Header right actions if not present
    if "openThemeCustomizer()" not in c:
        btn_snippet = """<button class="btn-tour-pill" onclick="openThemeCustomizer()" title="Customize Studio Theme &amp; Colors" style="background: var(--bg-card); color: var(--text-main); border: 1px solid var(--border);">
                    <span>🎨</span>
                    <span>Theme</span>
                </button>"""
        if '<div class="header-right-actions">' in c:
            c = c.replace('<div class="header-right-actions">', '<div class="header-right-actions">\n                ' + btn_snippet)

    # 2. Add Theme Customizer button in Sidebar footer
    sidebar_old = '<span id="studio-theme-text">Switch to dark</span>\n            </button>'
    sidebar_new = """<span id="studio-theme-text">Switch to dark</span>
            </button>
            <button class="theme-pill-btn" onclick="openThemeCustomizer()" aria-label="Customize theme colors" style="margin-top: 6px;">
                <span>🎨</span>
                <span>Customize theme</span>
            </button>"""
    if "openThemeCustomizer()" not in c and sidebar_old in c:
        c = c.replace(sidebar_old, sidebar_new)

    # 3. Add Modal HTML before </body>
    if "theme-customizer-modal" not in c:
        c = c.replace("</body>", theme_modal_html + "\n</body>")

    # 4. Add JS before </script>
    if "function openThemeCustomizer()" not in c:
        c = c.replace("</script>", theme_js + "\n    </script>")

    with open(path, "w", encoding="utf-8") as f:
        f.write(c)
    print(f"Updated {path} with Theme Customizer.")

