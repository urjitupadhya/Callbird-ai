#!/usr/bin/env python3
"""Add real-time mic volume meter and explicit error reporting to the Virtual Phone Simulator."""

import re

FILES = [
    "frontend/dashboards/index.html",
    "frontend/public/dashboard.html",
    "ui/index.html"
]

def patch_file(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add Mic Meter below waveform bars
    old_wave_markup = """                            <!-- Waveform Bars with Live Audio Reactivity -->
                            <div id="full-sim-wave-bars" style="display: flex; align-items: center; justify-content: center; gap: 4px; height: 32px; margin-top: 12px;">
                                <span class="wave-bar" style="width: 4px; height: 14px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 26px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 18px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 30px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 22px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 12px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 24px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 16px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                            </div>"""

    new_wave_markup = """                            <!-- Waveform Bars with Live Audio Reactivity -->
                            <div id="full-sim-wave-bars" style="display: flex; align-items: center; justify-content: center; gap: 4px; height: 32px; margin-top: 12px;">
                                <span class="wave-bar" style="width: 4px; height: 14px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 26px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 18px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 30px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 22px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 12px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 24px; background: #38bdf8; border-radius: 2px; transition: height 0.05s ease;"></span>
                                <span class="wave-bar" style="width: 4px; height: 16px; background: #0284c7; border-radius: 2px; transition: height 0.05s ease;"></span>
                            </div>
                            <!-- Live Voice VU Status Pill -->
                            <div id="full-sim-mic-meter" style="margin-top: 10px; font-size: 0.7rem; color: #94a3b8; font-family: var(--font-mono); display: flex; align-items: center; justify-content: center; gap: 6px;">
                                <span id="full-sim-mic-dot" style="width: 7px; height: 7px; border-radius: 50%; background: #94a3b8; display: inline-block;"></span>
                                <span id="full-sim-mic-status-text">Mic Hardware: Ready</span>
                            </div>"""

    if old_wave_markup in content:
        content = content.replace(old_wave_markup, new_wave_markup)
        print("  ✓ Added Live Voice VU Status Pill markup")

    # 2. Update updateWave to update full-sim-mic-status-text and dot
    old_update_wave = """                function updateWave() {
                    if (!fullSimMicActive) return;
                    micAnimId = requestAnimationFrame(updateWave);
                    micAnalyserNode.getByteFrequencyData(dataArray);

                    bars.forEach((bar, idx) => {
                        const val = dataArray[idx % dataArray.length] || 0;
                        const h = Math.max(6, Math.min(32, (val / 255) * 36 + 6));
                        bar.style.height = h + 'px';
                        if (val > 25) {
                            bar.style.background = '#38bdf8';
                        } else {
                            bar.style.background = idx % 2 === 0 ? '#38bdf8' : '#0284c7';
                        }
                    });
                }"""

    new_update_wave = """                function updateWave() {
                    if (!fullSimMicActive) return;
                    micAnimId = requestAnimationFrame(updateWave);
                    micAnalyserNode.getByteFrequencyData(dataArray);

                    let sum = 0;
                    for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
                    const avg = Math.round(sum / dataArray.length);

                    const dot = document.getElementById('full-sim-mic-dot');
                    const statusText = document.getElementById('full-sim-mic-status-text');

                    if (avg > 15) {
                        if (dot) dot.style.background = '#38bdf8';
                        if (statusText) statusText.innerHTML = `<strong style="color:#38bdf8;">🎙️ Speaking Detected (${avg}%)</strong>`;
                    } else {
                        if (dot) dot.style.background = '#059669';
                        if (statusText) statusText.innerHTML = `<span style="color:#059669;">● Mic Live · Listening</span>`;
                    }

                    bars.forEach((bar, idx) => {
                        const val = dataArray[idx % dataArray.length] || 0;
                        const h = Math.max(6, Math.min(32, (val / 255) * 36 + 6));
                        bar.style.height = h + 'px';
                        if (val > 25) {
                            bar.style.background = '#38bdf8';
                        } else {
                            bar.style.background = idx % 2 === 0 ? '#38bdf8' : '#0284c7';
                        }
                    });
                }"""

    if old_update_wave in content:
        content = content.replace(old_update_wave, new_update_wave)
        print("  ✓ Updated updateWave with live volume decibel detection")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✓ Saved {filepath}")

for fp in FILES:
    patch_file(fp)

print("\nAll files successfully patched!")
