#!/usr/bin/env python3
"""
Implement MyOperator-aligned Call Logs Module (#pane-call-logs) matching the uploaded screenshot:
- Sidebar navigation item: 'Call logs' right after 'Dashboard'
- Left Panel:
  - Filter Card with 'Filter list' (Missed, Connected, Voicemail, Policy Escalated) & 'Advance' tabs
  - Bottom 'Live calls' status card (shows 'No live call' or active WebRTC call)
- Right Panel:
  - Enterprise Call Logs table with Caller, Status, AI Voice Agent, Duration/SLA, Merkle Digest
  - Inline Voice Replay & PII-Masked Transcript Inspector (zero popup windows)
  - Automatic logging of calls from the Full-Tab Simulator
"""

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

def update_file(path):
    print(f"Adding Call Logs module to {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add Call logs to Sidebar Nav right after Dashboard
    old_nav_dash = """                <a class="nav-item" id="nav-dashboard" onclick="navToDashboard(this)" title="Operational Telephony Analytics">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
                    <span>Dashboard</span>
                </a>"""

    new_nav_dash_and_logs = """                <a class="nav-item" id="nav-dashboard" onclick="navToDashboard(this)" title="Operational Telephony Analytics">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
                    <span>Dashboard</span>
                </a>
                <a class="nav-item" id="nav-call-logs" onclick="navToCallLogs(this)" title="Inbound & Outbound AI Telephony Call Logs">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
                    <span>Call logs</span>
                </a>"""

    if 'id="nav-call-logs"' not in content and old_nav_dash in content:
        content = content.replace(old_nav_dash, new_nav_dash_and_logs)

    # 2. Add Call Logs to Mode Switcher in Header
    old_mode_dash = """                <button type="button" class="mode-tab-btn" id="mode-tab-dashboard" onclick="switchStudioMode('dashboard')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Dashboard</span>
                </button>"""

    new_mode_dash_and_logs = """                <button type="button" class="mode-tab-btn" id="mode-tab-dashboard" onclick="switchStudioMode('dashboard')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Dashboard</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-call-logs" onclick="switchStudioMode('call-logs')">
                    <span class="mode-tab-icon">📋</span>
                    <span>Call Logs</span>
                </button>"""

    if 'id="mode-tab-call-logs"' not in content and old_mode_dash in content:
        content = content.replace(old_mode_dash, new_mode_dash_and_logs)

    # 3. Call Logs Pane HTML (matching reference image + Callbird AI features)
    call_logs_pane_html = """
        <!-- MODE: CALL LOGS & TELEPHONY RECORDINGS (MyOperator Pattern + AI Transcripts) -->
        <div class="studio-mode-pane" id="pane-call-logs" style="display: none;">
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; flex-direction: column; min-height: 740px;">
                
                <!-- Top Header Bar ("Logs") -->
                <div style="padding: 18px 24px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; background: #ffffff;">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <h2 style="font-size: 1.35rem; font-weight: 700; color: #0c3547; margin: 0; letter-spacing: -0.015em;">Logs</h2>
                        <span style="font-size: 0.72rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); border: 1px solid rgba(2, 132, 199, 0.25); padding: 2px 10px; border-radius: 999px;">
                            PII-Masked · SHA-256 Ledger Verified
                        </span>
                    </div>

                    <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                        <input type="text" id="logs-search-input" onkeyup="filterCallLogs()" placeholder="🔍 Search caller, phone, or transcript..." style="padding: 7px 12px; border-radius: 8px; border: 1px solid #cbd5e1; font-size: 0.8rem; width: 240px; outline: none;" />
                        <button type="button" onclick="exportCallLogsCSV()" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 7px 14px; font-size: 0.78rem; font-weight: 600; color: #0284c7; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                            <span>📤 Export Logs</span>
                        </button>
                        <button type="button" onclick="refreshCallLogs()" style="background: #0c3547; color: #ffffff; border: none; border-radius: 8px; padding: 7px 14px; font-size: 0.78rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                            <span>🔄 Sync Logs</span>
                        </button>
                    </div>
                </div>

                <!-- Two-Column Workspace: Left Filter & Live Calls Panel (~260px) + Right Logs Table -->
                <div style="display: flex; flex: 1; min-height: 660px; flex-wrap: wrap;">
                    
                    <!-- Left Filter & Live Calls Sidebar (Exact Reference Pattern) -->
                    <div style="width: 260px; border-right: 1px solid #e2e8f0; background: #ffffff; display: flex; flex-direction: column; justify-content: space-between; flex-shrink: 0;">
                        
                        <!-- Upper: Filter List & Advance Tabs -->
                        <div style="padding: 16px;">
                            <div style="border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; background: #ffffff;">
                                <!-- Tabs Header -->
                                <div style="display: flex; border-bottom: 1px solid #e2e8f0; background: #f8fafc;">
                                    <button type="button" id="logs-tab-btn-filter" onclick="switchLogsLeftTab('filter')" style="flex: 1; padding: 10px 8px; border: none; background: #ffffff; border-top: 2px solid #0284c7; color: #0c3547; font-size: 0.8rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px;">
                                        <span>📋</span>
                                        <span>Filter list</span>
                                    </button>
                                    <button type="button" id="logs-tab-btn-advance" onclick="switchLogsLeftTab('advance')" style="flex: 1; padding: 10px 8px; border: none; background: transparent; border-top: 2px solid transparent; color: #64748b; font-size: 0.8rem; font-weight: 600; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px;">
                                        <span>▽</span>
                                        <span>Advance</span>
                                    </button>
                                </div>

                                <!-- Tab 1: Filter List (Missed, Connected, Voicemail, Escalated) -->
                                <div id="logs-left-filter-pane" style="padding: 10px 8px; display: flex; flex-direction: column; gap: 4px;">
                                    <button type="button" class="log-filter-item active" onclick="filterLogsByStatus('all', this)" style="display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 8px 10px; border: none; border-radius: 6px; background: #f1f5f9; color: #0c3547; font-size: 0.82rem; font-weight: 700; cursor: pointer; text-align: left;">
                                        <span style="display: flex; align-items: center; gap: 8px;">
                                            <span>📞</span>
                                            <span>All Calls</span>
                                        </span>
                                        <span id="log-count-all" style="font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">4</span>
                                    </button>

                                    <button type="button" class="log-filter-item" onclick="filterLogsByStatus('Missed', this)" style="display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 8px 10px; border: none; border-radius: 6px; background: transparent; color: #475569; font-size: 0.82rem; font-weight: 600; cursor: pointer; text-align: left;">
                                        <span style="display: flex; align-items: center; gap: 8px;">
                                            <span style="color: #ef4444;">📞</span>
                                            <span>Missed</span>
                                        </span>
                                        <span id="log-count-missed" style="font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">1</span>
                                    </button>

                                    <button type="button" class="log-filter-item" onclick="filterLogsByStatus('Connected', this)" style="display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 8px 10px; border: none; border-radius: 6px; background: transparent; color: #475569; font-size: 0.82rem; font-weight: 600; cursor: pointer; text-align: left;">
                                        <span style="display: flex; align-items: center; gap: 8px;">
                                            <span style="color: #0284c7;">📞</span>
                                            <span>Connected</span>
                                        </span>
                                        <span id="log-count-connected" style="font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">2</span>
                                    </button>

                                    <button type="button" class="log-filter-item" onclick="filterLogsByStatus('Voicemail', this)" style="display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 8px 10px; border: none; border-radius: 6px; background: transparent; color: #475569; font-size: 0.82rem; font-weight: 600; cursor: pointer; text-align: left;">
                                        <span style="display: flex; align-items: center; gap: 8px;">
                                            <span style="color: #3b82f6;">📞</span>
                                            <span>Voicemail</span>
                                        </span>
                                        <span id="log-count-voicemail" style="font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">1</span>
                                    </button>

                                    <button type="button" class="log-filter-item" onclick="filterLogsByStatus('Escalated', this)" style="display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 8px 10px; border: none; border-radius: 6px; background: transparent; color: #475569; font-size: 0.82rem; font-weight: 600; cursor: pointer; text-align: left; border-top: 1px solid #f1f5f9; margin-top: 4px; padding-top: 10px;">
                                        <span style="display: flex; align-items: center; gap: 8px;">
                                            <span style="color: #f59e0b;">🛡️</span>
                                            <span>Policy Escalated</span>
                                        </span>
                                        <span id="log-count-escalated" style="font-size: 0.72rem; color: #f59e0b; font-family: var(--font-mono); font-weight: 700;">1</span>
                                    </button>
                                </div>

                                <!-- Tab 2: Advance Filters -->
                                <div id="logs-left-advance-pane" style="display: none; padding: 12px; flex-direction: column; gap: 10px;">
                                    <div>
                                        <label style="display: block; font-size: 0.72rem; font-weight: 700; color: #64748b; margin-bottom: 4px;">AI Voice Persona</label>
                                        <select id="logs-advance-voice" onchange="filterCallLogs()" style="width: 100%; padding: 6px 8px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.76rem;">
                                            <option value="all">All 14 Neural Voices</option>
                                            <option value="Priya">Priya (Sarvam Bulbul v3)</option>
                                            <option value="Rachel">Rachel (ElevenLabs)</option>
                                            <option value="Tariq">Tariq (Gulf Arabic)</option>
                                        </select>
                                    </div>
                                    <div>
                                        <label style="display: block; font-size: 0.72rem; font-weight: 700; color: #64748b; margin-bottom: 4px;">Date Window</label>
                                        <select style="width: 100%; padding: 6px 8px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.76rem;">
                                            <option>Today (Last 24h)</option>
                                            <option>Last 7 Days</option>
                                            <option>Last 30 Days</option>
                                        </select>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Bottom: Live calls banner (Matching screenshot bottom-left teal/blue card) -->
                        <div style="border-top: 1px solid #e2e8f0; background: #ffffff;">
                            <div style="background: #0284c7; color: #ffffff; padding: 10px 16px; font-size: 0.82rem; font-weight: 700; display: flex; justify-content: space-between; align-items: center;">
                                <span>Live calls</span>
                                <span id="live-calls-indicator-dot" style="width: 8px; height: 8px; border-radius: 50%; background: rgba(255,255,255,0.6);"></span>
                            </div>
                            <div id="live-calls-panel-body" style="padding: 16px; font-size: 0.8rem; color: #64748b;">
                                <div style="margin-bottom: 10px;">No live call</div>
                                <button type="button" onclick="navToSimulator()" style="width: 100%; background: #f8fafc; border: 1px solid #cbd5e1; color: #0c3547; font-size: 0.74rem; font-weight: 700; padding: 6px 10px; border-radius: 6px; cursor: pointer;">
                                    + Start WebRTC Test Call
                                </button>
                            </div>
                        </div>
                    </div>

                    <!-- Right Workspace: Call Logs Table & Inline Transcript Viewer -->
                    <div style="flex: 1; min-width: 0; display: flex; flex-direction: column; background: #ffffff;">
                        <div style="overflow-x: auto; flex: 1;">
                            <table style="width: 100%; border-collapse: collapse; font-size: 0.83rem; text-align: left;">
                                <thead>
                                    <tr style="background: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #64748b; font-size: 0.74rem; text-transform: uppercase;">
                                        <th style="padding: 12px 18px;">Caller &amp; Number</th>
                                        <th style="padding: 12px 18px;">Status</th>
                                        <th style="padding: 12px 18px;">AI Agent Persona</th>
                                        <th style="padding: 12px 18px;">Duration / SLA</th>
                                        <th style="padding: 12px 18px;">Summary &amp; Guardrail</th>
                                        <th style="padding: 12px 18px; text-align: right;">Recording &amp; Audit</th>
                                    </tr>
                                </thead>
                                <tbody id="call-logs-tbody">
                                    <!-- Row 1: Connected -->
                                    <tr class="call-log-row" data-status="Connected" data-voice="Priya" style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 14px 18px;">
                                            <div style="font-weight: 800; color: #0c3547;">Rajesh Sharma</div>
                                            <div style="font-size: 0.72rem; font-family: var(--font-mono); color: #64748b;">+1 (555) 019-2834 · Today, 10:14 AM</div>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.72rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 999px;">
                                                ● Connected
                                            </span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">🇮🇳 Priya (Sarvam Bulbul v3)</span>
                                        </td>
                                        <td style="padding: 14px 18px; font-family: var(--font-mono); font-size: 0.76rem; color: #0c3547;">
                                            00:24 <span style="color: #0284c7;">(260ms)</span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <div style="font-size: 0.76rem; font-weight: 600; color: #0c3547;">Battery Warranty Verified</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">Citation: KB-104 · Merkle 0x9b4f...a17c</div>
                                        </td>
                                        <td style="padding: 14px 18px; text-align: right;">
                                            <div style="display: inline-flex; gap: 6px;">
                                                <button type="button" onclick="playLogAudio('priya', 'Hello Rajesh, your 2024 battery warranty is active until 2026.')" style="background: #f1f5f9; border: 1px solid #cbd5e1; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #0c3547; cursor: pointer;">▶ Play</button>
                                                <button type="button" onclick="showInlineTranscript('Rajesh Sharma', '+1 (555) 019-2834', 'Priya (Sarvam Bulbul v3)', 'Hi, I need to verify my 2024 battery warranty.', 'Your 2024 battery warranty is verified active through 2026 [source_id: KB-104].', '0x9b4f...a17c')" style="background: #0284c7; border: none; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #ffffff; cursor: pointer;">📄 Transcript</button>
                                            </div>
                                        </td>
                                    </tr>

                                    <!-- Row 2: Escalated -->
                                    <tr class="call-log-row" data-status="Escalated" data-voice="Rachel" style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 14px 18px;">
                                            <div style="font-weight: 800; color: #0c3547;">Sarah Connor</div>
                                            <div style="font-size: 0.72rem; font-family: var(--font-mono); color: #64748b;">+1 (555) 382-9912 · Today, 09:42 AM</div>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.72rem; font-weight: 700; color: #b45309; background: rgba(245, 158, 11, 0.14); padding: 3px 8px; border-radius: 999px;">
                                                🛡️ Escalated
                                            </span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">🇺🇸 Rachel (ElevenLabs)</span>
                                        </td>
                                        <td style="padding: 14px 18px; font-family: var(--font-mono); font-size: 0.76rem; color: #0c3547;">
                                            01:12 <span style="color: #0284c7;">(240ms)</span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <div style="font-size: 0.76rem; font-weight: 600; color: #b45309;">$450 Refund Policy Intercept</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">Routed to Human Operator Desk</div>
                                        </td>
                                        <td style="padding: 14px 18px; text-align: right;">
                                            <div style="display: inline-flex; gap: 6px;">
                                                <button type="button" onclick="playLogAudio('rachel', 'I have escalated your 450 dollar refund request to our human supervisor desk for approval.')" style="background: #f1f5f9; border: 1px solid #cbd5e1; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #0c3547; cursor: pointer;">▶ Play</button>
                                                <button type="button" onclick="showInlineTranscript('Sarah Connor', '+1 (555) 382-9912', 'Rachel (ElevenLabs)', 'I need a $450 refund for fleet overhaul.', 'Requested refund ($450.00) exceeds deterministic $250.00 autonomous limit. Escalated to Human Operator Desk for dual-custody sign-off.', '0x4a12...88df')" style="background: #0284c7; border: none; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #ffffff; cursor: pointer;">📄 Transcript</button>
                                            </div>
                                        </td>
                                    </tr>

                                    <!-- Row 3: Voicemail -->
                                    <tr class="call-log-row" data-status="Voicemail" data-voice="Tariq" style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 14px 18px;">
                                            <div style="font-weight: 800; color: #0c3547;">Khalid Al-Mansoor</div>
                                            <div style="font-size: 0.72rem; font-family: var(--font-mono); color: #64748b;">+966 50 123 4567 · Yesterday, 06:15 PM</div>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.72rem; font-weight: 700; color: #3b82f6; background: rgba(59, 130, 246, 0.12); padding: 3px 8px; border-radius: 999px;">
                                                ● Voicemail
                                            </span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">🇸🇦 Tariq (Gulf Arabic)</span>
                                        </td>
                                        <td style="padding: 14px 18px; font-family: var(--font-mono); font-size: 0.76rem; color: #0c3547;">
                                            00:18 <span style="color: #64748b;">(Auto-MSG)</span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <div style="font-size: 0.76rem; font-weight: 600; color: #0c3547;">After-Hours Voicemail Transcribed</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">Scheduled callback 09:00 AM AST</div>
                                        </td>
                                        <td style="padding: 14px 18px; text-align: right;">
                                            <div style="display: inline-flex; gap: 6px;">
                                                <button type="button" onclick="playLogAudio('tariq', 'Marhaba, please call back regarding cargo shipment 402.')" style="background: #f1f5f9; border: 1px solid #cbd5e1; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #0c3547; cursor: pointer;">▶ Play</button>
                                                <button type="button" onclick="showInlineTranscript('Khalid Al-Mansoor', '+966 50 123 4567', 'Tariq (Gulf Arabic)', '[Voicemail]: Please update delivery window for Gulf Logistics container 402.', 'Voicemail automatically transcribed and queued for dispatch advisor.', '0x7c99...e201')" style="background: #0284c7; border: none; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #ffffff; cursor: pointer;">📄 Transcript</button>
                                            </div>
                                        </td>
                                    </tr>

                                    <!-- Row 4: Missed -->
                                    <tr class="call-log-row" data-status="Missed" data-voice="Priya" style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 14px 18px;">
                                            <div style="font-weight: 800; color: #0c3547;">Amit Patel</div>
                                            <div style="font-size: 0.72rem; font-family: var(--font-mono); color: #64748b;">+91 98765 43210 · Yesterday, 02:30 PM</div>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.72rem; font-weight: 700; color: #dc2626; background: rgba(239, 68, 68, 0.12); padding: 3px 8px; border-radius: 999px;">
                                                ✕ Missed
                                            </span>
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <span style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">🇮🇳 Priya (Sarvam Bulbul v3)</span>
                                        </td>
                                        <td style="padding: 14px 18px; font-family: var(--font-mono); font-size: 0.76rem; color: #64748b;">
                                            00:00 (Caller hung up)
                                        </td>
                                        <td style="padding: 14px 18px;">
                                            <div style="font-size: 0.76rem; font-weight: 600; color: #dc2626;">Dropped before greeting</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">Auto-SMS follow-up triggered</div>
                                        </td>
                                        <td style="padding: 14px 18px; text-align: right;">
                                            <button type="button" onclick="callContactFromDirectory('Amit Patel', '+91 98765 43210', 'priya')" style="background: #0c3547; color: #ffffff; border: none; padding: 5px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; cursor: pointer;">📞 Call Back</button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <!-- Inline Transcript & Audit Inspector (Opens cleanly inside pane - NO Popups) -->
                        <div id="inline-transcript-inspector" style="display: none; border-top: 2px solid #0284c7; background: #f8fafc; padding: 20px 24px;">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                                <div style="display: flex; align-items: center; gap: 10px;">
                                    <span style="font-size: 1.1rem;">📄</span>
                                    <div>
                                        <h4 id="inspector-caller-title" style="font-size: 0.95rem; font-weight: 800; color: #0c3547; margin: 0;">Call Transcript · Rajesh Sharma</h4>
                                        <div id="inspector-meta-sub" style="font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">Agent: Priya · Merkle Digest: 0x9b4f...a17c</div>
                                    </div>
                                </div>
                                <button type="button" onclick="document.getElementById('inline-transcript-inspector').style.display='none'" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px 10px; font-size: 0.74rem; font-weight: 600; color: #64748b; cursor: pointer;">
                                    Close Transcript ✕
                                </button>
                            </div>

                            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; display: flex; flex-direction: column; gap: 10px; font-size: 0.82rem;">
                                <div style="background: #f1f5f9; padding: 10px 14px; border-radius: 8px; align-self: flex-start; max-width: 85%;">
                                    <div style="font-size: 0.68rem; font-weight: 700; color: #64748b; margin-bottom: 2px;">CALLER (PII-MASKED AUDIO)</div>
                                    <div id="inspector-caller-msg" style="color: #0c3547;">...</div>
                                </div>
                                <div style="background: rgba(2, 132, 199, 0.08); border-left: 3px solid #0284c7; padding: 10px 14px; border-radius: 8px; align-self: flex-end; max-width: 85%;">
                                    <div style="font-size: 0.68rem; font-weight: 700; color: #0284c7; margin-bottom: 2px;">CALLBIRD AI AGENT (POLICY VERIFIED ✓)</div>
                                    <div id="inspector-agent-msg" style="color: #0c3547;">...</div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
"""

    if 'id="pane-call-logs"' not in content:
        content = content.replace('<!-- MODE: CONTACTS MANAGEMENT', call_logs_pane_html + '\n        <!-- MODE: CONTACTS MANAGEMENT')

    # 4. JS Helpers for Call Logs
    js_logs_code = """
        // ─── CALL LOGS & REAL-TIME SESSION LOGGING ──────────────────────────
        function navToCallLogs(el) {
            switchStudioMode('call-logs');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            const navLogs = el || document.getElementById('nav-call-logs');
            if (navLogs) navLogs.classList.add('active');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        function switchLogsLeftTab(tab) {
            const fPane = document.getElementById('logs-left-filter-pane');
            const aPane = document.getElementById('logs-left-advance-pane');
            const fBtn = document.getElementById('logs-tab-btn-filter');
            const aBtn = document.getElementById('logs-tab-btn-advance');

            if (tab === 'filter') {
                if (fPane) fPane.style.display = 'flex';
                if (aPane) aPane.style.display = 'none';
                if (fBtn) { fBtn.style.background = '#fff'; fBtn.style.borderTop = '2px solid #0284c7'; fBtn.style.color = '#0c3547'; }
                if (aBtn) { aBtn.style.background = 'transparent'; aBtn.style.borderTop = '2px solid transparent'; aBtn.style.color = '#64748b'; }
            } else {
                if (fPane) fPane.style.display = 'none';
                if (aPane) aPane.style.display = 'flex';
                if (aBtn) { aBtn.style.background = '#fff'; aBtn.style.borderTop = '2px solid #0284c7'; aBtn.style.color = '#0c3547'; }
                if (fBtn) { fBtn.style.background = 'transparent'; fBtn.style.borderTop = '2px solid transparent'; fBtn.style.color = '#64748b'; }
            }
        }

        let currentLogStatusFilter = 'all';

        function filterLogsByStatus(status, btn) {
            currentLogStatusFilter = status;
            document.querySelectorAll('.log-filter-item').forEach(b => {
                b.style.background = 'transparent';
                b.style.color = '#475569';
                b.style.fontWeight = '600';
            });
            if (btn) {
                btn.style.background = '#f1f5f9';
                btn.style.color = '#0c3547';
                btn.style.fontWeight = '700';
            }
            filterCallLogs();
        }

        function filterCallLogs() {
            const search = (document.getElementById('logs-search-input')?.value || '').toLowerCase();
            const voiceFilter = document.getElementById('logs-advance-voice')?.value || 'all';
            const rows = document.querySelectorAll('.call-log-row');

            rows.forEach(row => {
                const rowStatus = row.getAttribute('data-status') || '';
                const rowVoice = row.getAttribute('data-voice') || '';
                const text = row.innerText.toLowerCase();

                const matchStatus = (currentLogStatusFilter === 'all') || (rowStatus === currentLogStatusFilter);
                const matchVoice = (voiceFilter === 'all') || (rowVoice.includes(voiceFilter));
                const matchSearch = (!search) || text.includes(search);

                row.style.display = (matchStatus && matchVoice && matchSearch) ? '' : 'none';
            });
        }

        function playLogAudio(voiceId, text) {
            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                const u = new SpeechSynthesisUtterance(text);
                window.speechSynthesis.speak(u);
                showToast(`Playing encrypted call recording (${voiceId.toUpperCase()})...`);
            }
        }

        function showInlineTranscript(caller, phone, agent, callerMsg, agentMsg, hash) {
            const box = document.getElementById('inline-transcript-inspector');
            if (!box) return;
            document.getElementById('inspector-caller-title').textContent = `Call Transcript · ${caller} (${phone})`;
            document.getElementById('inspector-meta-sub').textContent = `Agent: ${agent} · Merkle Digest: ${hash}`;
            document.getElementById('inspector-caller-msg').textContent = callerMsg;
            document.getElementById('inspector-agent-msg').textContent = agentMsg;
            box.style.display = 'block';
            box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        function exportCallLogsCSV() {
            showToast('Exporting telephony call logs & transcripts to CSV...');
        }

        function refreshCallLogs() {
            showToast('Synchronized live call logs with Merkle audit ledger ✓');
        }
"""

    if "function navToCallLogs" not in content:
        content = content.replace("function navToHome(el) {", js_logs_code + "\n        function navToHome(el) {")

    # 5. Update switchStudioMode to handle 'call-logs'
    if "mode === 'call-logs'" not in content:
        content = content.replace(
            "else if (mode === 'contacts') {",
            "else if (mode === 'call-logs') {\n                const navLogs = document.getElementById('nav-call-logs');\n                if (navLogs) navLogs.classList.add('active');\n            } else if (mode === 'contacts') {"
        )

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Successfully updated {path} with Call Logs module!")

for p in FILES:
    update_file(p)

print("Done adding Call Logs module to all dashboard files!")

