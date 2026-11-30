#!/usr/bin/env python3
"""
Batch 2 Comprehensive Audit Remediation Script:
1. Remove duplicate #pane-home and #pane-dashboard blocks in DOM.
2. Remove duplicate JS definitions (openTestCallModal, closeTestCallModal, injectSimQuery,
   endSimCall, runSim, updatePendingBadge, selectVoice, previewVoice).
3. Eliminate hardcoded http://localhost:8000 URLs (use relative /api/...).
4. Wire Contacts, Custom Fields, Campaigns, Call Logs, CSV Exports, Dashboard Stats,
   and Simulator call persistence to real FastAPI + SQLite endpoints.
"""

import re

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
]


def patch_file(path: str) -> None:
    print(f"Applying Batch 2 fixes to {path}...")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    # 1. Remove the FIRST duplicate #pane-home + #pane-dashboard block (lines before the second MODE 0: HOME)
    home_marker = "        <!-- ========================================== -->\n        <!-- MODE 0: HOME / ONBOARDING ACTION LIST      -->"
    first_home = text.find(home_marker)
    second_home = text.find(home_marker, first_home + 10)
    if first_home != -1 and second_home != -1:
        # Remove from first_home up to second_home
        text = text[:first_home] + text[second_home:]
        print(f"  - Removed duplicate #pane-home/#pane-dashboard block")

    # 2. Ensure #pane-call-logs & #pane-contacts top wrappers are theme-safe
    text = text.replace(
        '<div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; flex-direction: column; min-height: 740px;">',
        '<div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; flex-direction: column; min-height: 740px;">',
    )
    text = text.replace(
        '<div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; min-height: 720px;">',
        '<div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; min-height: 720px;">',
    )

    # 3. Wire #pane-dashboard containers with IDs for live /api/v1/dashboard/stats hydration
    text = text.replace(
        '<!-- Top KPI Cards: Departments & Resolution -->\n            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin-bottom: 20px;">',
        '<!-- Top KPI Cards: Departments & Resolution -->\n            <div id="dash-dept-cards" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin-bottom: 20px;">',
    )
    text = text.replace(
        '<!-- Bottom Section: Regions & Omnichannel Dispatch -->\n            <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm);">\n                <h3 style="font-size: 1.05rem; font-weight: 800; color: var(--text-main); margin: 0 0 16px 0;">Geographic Telephony Routing & Regions</h3>\n                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px;">',
        '<!-- Bottom Section: Regions & Omnichannel Dispatch -->\n            <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm);">\n                <h3 style="font-size: 1.05rem; font-weight: 800; color: var(--text-main); margin: 0 0 16px 0;">Geographic Telephony Routing & Regions</h3>\n                <div id="dash-regions-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px;">',
    )

    # 4. Wire Contacts Custom Fields "+ Add Custom Field" & "+ Add" filter buttons
    text = text.replace(
        '''onclick="showToast('New Custom Field defined')"''',
        '''onclick="promptNewCustomField()"''',
    )
    text = text.replace(
        '''id="contacts-tab-custom" style="display: none; padding: 24px;">''',
        '''id="contacts-tab-custom" style="display: none; flex-direction: column; padding: 24px;">''',
    )
    text = text.replace(
        '''id="contacts-tab-segments" style="display: none; padding: 24px;">''',
        '''id="contacts-tab-segments" style="display: none; flex-direction: column; padding: 24px;">''',
    )

    # 5. Remove duplicate older injectSimQuery/endSimCall/runSim/updatePendingBadge & upgrade triggerBenchmark
    old_dup_sim_block = re.compile(
        r'function injectSimQuery\(query\)\s*\{[\s\S]*?function triggerBenchmark\(\)\s*\{[\s\S]*?\}'
    )
    clean_guardrail_and_benchmark = """function autoFormatGuardrails() {
            const textarea = document.getElementById('guardrails-text');
            if (!textarea) return;
            const lines = textarea.value.split('\\n').map(l => l.trim()).filter(l => l.length > 0);
            const formatted = lines.map(l => l.startsWith('-') ? l : `- ${l}`).join('\\n');
            textarea.value = formatted;
            if (typeof updateIdeStats === 'function') {
                updateIdeStats(formatted);
            }
            markUnsaved();
            showToast('Auto-formatted guardrails');
        }

        async function triggerBenchmark() {
            showToast('Running live backend health & audit chain verification...');
            try {
                const res = await fetch('/api/v1/health', { headers: authHeaders() });
                const data = await res.json();
                showToast(`System ${data.status?.toUpperCase() || 'OK'} · Audit Chain: ${data.audit_chain_valid ? 'VALID ✓' : 'CHECK'} · Events: ${data.total_audit_events ?? 0}`);
            } catch (e) {
                showToast('Benchmark check failed: backend unreachable', true);
            }
        }"""
    if old_dup_sim_block.search(text):
        text = old_dup_sim_block.sub(clean_guardrail_and_benchmark, text, count=1)
        print("  - Removed duplicate early runSim/injectSimQuery/endSimCall/updatePendingBadge")

    # 6. Remove dead modal openTestCallModal/closeTestCallModal/sendModalPrompt/sendModalMessage block
    dead_modal_js = re.compile(
        r'function openTestCallModal\(\)\s*\{\s*const modal = document\.getElementById\(\'phone-modal\'\);[\s\S]*?// Initialize Theme from localStorage'
    )
    if dead_modal_js.search(text):
        text = dead_modal_js.sub("// Initialize Theme from localStorage", text, count=1)
        print("  - Removed dead #phone-modal openTestCallModal override")

    # 7. Fix getApiBaseUrl() and hardcoded localhost:8000 knowledge ingest URL
    text = text.replace(
        "if (window.location.port === '3000') {\n            return 'http://localhost:8000';\n        }\n        return '';",
        "return '';"
    )
    text = text.replace(
        "fetch('http://localhost:8000/api/v1/knowledge/ingest_custom',",
        "fetch('/api/v1/knowledge/ingest_custom',"
    )

    # 8. Merge backend /api/v1/voice/voices/select into primary selectVoice and upgrade previewVoice to use backend TTS + fallback, then drop the duplicates at bottom
    dup_preview_and_select = re.compile(
        r'let globalAudioPlayer = null;\s*// 1\. Live Voice Audio Preview[\s\S]*?(?=\n\s*// 3\. Phone Simulator Live Inference)'
    )
    if dup_preview_and_select.search(text):
        text = dup_preview_and_select.sub("let globalAudioPlayer = null;\n\n", text, count=1)
        print("  - Removed duplicate previewVoice & selectVoice definitions")

    # Enhance primary selectVoice to also notify backend
    old_sv_end = "renderVoiceCards();\n            updateHeroPreviewState();\n            showToast(`Active voice switched to ${voice.name} ${voice.flag} (${voice.provider} · ${voice.category})`);\n        }"
    new_sv_end = """renderVoiceCards();
            updateHeroPreviewState();
            showToast(`Active voice switched to ${voice.name} ${voice.flag} (${voice.provider} · ${voice.category})`);
            try {
                fetch('/api/v1/voice/voices/select', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ voice_id: voice.id })
                });
            } catch (e) {}
        }"""
    if old_sv_end in text:
        text = text.replace(old_sv_end, new_sv_end)

    # 9. Add authHeaders helper and replace stubbed Contacts / Call Logs / Dashboard / ActionVideo handlers with durable API-backed implementations
    backend_wiring_js = """
        // ─── AUTH HEADER HELPER ─────────────────────────────────────────────
        function authHeaders(extra) {
            const headers = Object.assign({}, extra || {});
            try {
                const token = localStorage.getItem('callbird_token');
                if (token) headers['Authorization'] = 'Bearer ' + token;
            } catch (e) {}
            return headers;
        }

        // ─── LIVE DASHBOARD TELEMETRY HYDRATION ─────────────────────────────
        async function loadDashboardStats() {
            try {
                const res = await fetch('/api/v1/dashboard/stats', { headers: authHeaders() });
                if (!res.ok) return;
                const s = await res.json();

                const deptWrap = document.getElementById('dash-dept-cards');
                if (deptWrap && Array.isArray(s.departments)) {
                    deptWrap.innerHTML = s.departments.map((d, idx) => {
                        const stroke = idx % 2 === 0 ? '#0284c7' : '#0c3547';
                        return `
                        <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; gap: 16px;">
                            <div style="position: relative; width: 68px; height: 68px; flex-shrink: 0;">
                                <svg viewBox="0 0 36 36" style="width: 100%; height: 100%; transform: rotate(-90deg);">
                                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="var(--border)" stroke-width="3.5" />
                                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="${stroke}" stroke-dasharray="${d.pct}, 100" stroke-width="3.5" stroke-linecap="round" />
                                </svg>
                                <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.88rem; color: var(--text-main);">${d.pct}%</span>
                            </div>
                            <div>
                                <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">${d.name}</div>
                                <div style="font-size: 1.15rem; font-weight: 800; color: var(--text-main); margin: 2px 0;">${d.count} Calls</div>
                                <div style="font-size: 0.72rem; color: #0284c7; font-weight: 600;">${d.subtitle}</div>
                            </div>
                        </div>`;
                    }).join('');
                }

                const regWrap = document.getElementById('dash-regions-grid');
                if (regWrap && Array.isArray(s.regions) && s.regions.length > 0) {
                    regWrap.innerHTML = s.regions.map(r => `
                        <div style="padding: 14px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg-card-subtle);">
                            <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">${r.region}</div>
                            <div style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin: 4px 0;">${r.calls} Calls</div>
                            <div style="font-size: 0.74rem; color: #0284c7; font-weight: 600;">Avg SLA: ${s.avg_latency_ms}ms · Active</div>
                        </div>
                    `).join('');
                }
            } catch (e) {}
        }

        function showActionVideo(title) {
            navToSimulator();
            showToast(`Loaded guided walkthrough in Simulator: "${title}"`);
        }

        function promptNewCustomField() {
            const label = prompt('Enter Custom Field Name (e.g. Policy Tier):');
            if (!label || !label.trim()) return;
            const key = label.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_');
            fetch('/api/v1/custom-fields', {
                method: 'POST',
                headers: authHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ label: label.trim(), field_key: key, field_type: 'String' })
            }).then(r => r.json()).then(d => {
                if (d.field) {
                    loadCustomFields();
                    showToast(`Saved custom field "${d.field.field_key}"`);
                }
            }).catch(() => showToast('Failed to save custom field', true));
        }

        async function loadCustomFields() {
            try {
                const res = await fetch('/api/v1/custom-fields', { headers: authHeaders() });
                if (!res.ok) return;
                const data = await res.json();
                const tbody = document.querySelector('#contacts-tab-custom tbody');
                if (!tbody || !Array.isArray(data.fields)) return;
                tbody.innerHTML = data.fields.map(f => `
                    <tr style="border-bottom: 1px solid var(--border-subtle);">
                        <td style="padding: 12px 18px; font-weight: 700; color: var(--text-main);">${f.label}</td>
                        <td style="padding: 12px 18px; font-family: var(--font-mono); color: #0284c7;">${f.field_key}</td>
                        <td style="padding: 12px 18px;">${f.field_type}</td>
                        <td style="padding: 12px 18px;"><span style="color: #0284c7; font-weight: 600;">${f.policy_bound}</span></td>
                        <td style="padding: 12px 18px;">${f.agent_access}</td>
                    </tr>
                `).join('');
            } catch (e) {}
        }
"""

    if "function authHeaders(" not in text:
        text = text.replace("function navToHome(el) {", backend_wiring_js + "\n        function navToHome(el) {")

    # 10. Replace stubbed Contacts functions with durable SQLite API versions
    old_contacts_stubs = re.compile(
        r'function applyContactsFilters\(\)[\s\S]*?(?=\n\s*// Bridge Contact Directory)'
    )
    real_contacts_api_js = """async function loadContacts(params) {
            try {
                const qs = params ? ('?' + new URLSearchParams(params).toString()) : '';
                const res = await fetch('/api/v1/contacts' + qs, { headers: authHeaders() });
                if (!res.ok) return;
                const data = await res.json();
                const tbody = document.getElementById('contacts-table-tbody');
                const countEl = document.getElementById('contacts-count-num');
                if (countEl) countEl.textContent = data.total ?? (data.contacts || []).length;
                if (!tbody) return;
                if (!data.contacts || data.contacts.length === 0) {
                    setContactsView('empty');
                    return;
                }
                setContactsView('table');
                tbody.innerHTML = data.contacts.map(c => `
                    <tr style="border-bottom: 1px solid var(--border-subtle);">
                        <td style="padding: 14px 20px;"><input type="checkbox" /></td>
                        <td style="padding: 14px 20px;">
                            <div style="font-weight: 800; color: var(--text-main);">${c.name}</div>
                            <div style="font-size: 0.72rem; color: var(--text-muted);">${c.company}</div>
                        </td>
                        <td style="padding: 14px 20px; font-family: var(--font-mono); font-size: 0.8rem; color: var(--text-main);">${c.phone}</td>
                        <td style="padding: 14px 20px;">
                            <span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 4px;">
                                ${c.voice_id.toUpperCase()} (AI Voice)
                            </span>
                        </td>
                        <td style="padding: 14px 20px;">
                            <div style="font-size: 0.76rem; font-weight: 700; color: var(--text-main);">${c.last_event}</div>
                            <div style="font-size: 0.68rem; color: var(--text-muted);">Synced SQLite</div>
                        </td>
                        <td style="padding: 14px 20px;">
                            <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 6px; border-radius: 4px; font-weight: 700;">
                                ${c.merkle_hash} ✓
                            </span>
                        </td>
                        <td style="padding: 14px 20px; text-align: right;">
                            <div style="display: inline-flex; gap: 6px;">
                                <button type="button" onclick="callContactFromDirectory('${c.name.replace(/'/g, "\\'")}', '${c.phone.replace(/'/g, "\\'")}', '${c.voice_id}')" style="background: #0c3547; color: #ffffff; border: none; padding: 6px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer;">📞 Call</button>
                                <button type="button" onclick="deleteContactById('${c.id}')" style="background: var(--bg-card-subtle); color: var(--text-muted); border: 1px solid var(--border); padding: 6px 8px; border-radius: 6px; font-size: 0.72rem; cursor: pointer;" title="Delete contact">✕</button>
                            </div>
                        </td>
                    </tr>
                `).join('');
            } catch (e) {}
        }

        async function deleteContactById(id) {
            try {
                const res = await fetch('/api/v1/contacts/' + encodeURIComponent(id), { method: 'DELETE', headers: authHeaders() });
                if (res.ok) {
                    showToast('Contact deleted');
                    loadContacts();
                    loadDashboardStats();
                }
            } catch (e) {}
        }

        function applyContactsFilters() {
            const q = document.getElementById('filter-value-input')?.value.trim() || '';
            const field = document.getElementById('filter-field-select')?.value || 'name';
            const condition = document.getElementById('filter-condition-select')?.value || 'contains';
            loadContacts({ q, field, condition });
            showToast('Applied filter criteria');
        }

        function exportContactsCSV() {
            window.location.href = '/api/v1/contacts/export';
            showToast('Downloading callbird_contacts.csv...');
        }

        async function createVoiceCampaign() {
            const name = prompt('Enter Outbound Voice AI Campaign Name:', 'Q4 Service Warranty Reminder');
            if (!name || !name.trim()) return;
            try {
                const res = await fetch('/api/v1/campaigns', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ name: name.trim(), segment: 'All Contacts', voice_id: activeVoiceId || 'priya' })
                });
                if (res.ok) {
                    const data = await res.json();
                    showToast(`Campaign "${data.campaign.name}" launched (${data.campaign.contacts_count} contacts queued)!`);
                    loadDashboardStats();
                }
            } catch (e) {
                showToast('Could not create campaign', true);
            }
        }

        function openAddContactDrawer() {
            const drawer = document.getElementById('add-contact-drawer');
            if (drawer) {
                drawer.style.display = 'block';
                drawer.scrollIntoView({ behavior: 'smooth' });
                const nameInp = document.getElementById('new-contact-name');
                if (nameInp) nameInp.focus();
            }
        }

        function closeAddContactDrawer() {
            const drawer = document.getElementById('add-contact-drawer');
            if (drawer) drawer.style.display = 'none';
        }

        async function saveNewContact() {
            const name = document.getElementById('new-contact-name')?.value.trim();
            const phone = document.getElementById('new-contact-phone')?.value.trim();
            const company = document.getElementById('new-contact-org')?.value.trim() || 'Enterprise Client';
            const voice_id = document.getElementById('new-contact-agent')?.value || 'priya';

            if (!name || !phone) {
                showToast('Please enter both contact name and phone number', true);
                return;
            }

            try {
                const res = await fetch('/api/v1/contacts', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ name, phone, company, voice_id })
                });
                if (res.ok) {
                    document.getElementById('new-contact-name').value = '';
                    document.getElementById('new-contact-phone').value = '';
                    closeAddContactDrawer();
                    await loadContacts();
                    await loadDashboardStats();
                    showToast(`Contact "${name}" saved permanently!`);
                }
            } catch (e) {
                showToast('Failed to save contact', true);
            }
        }"""

    if old_contacts_stubs.search(text):
        text = old_contacts_stubs.sub(real_contacts_api_js + "\n\n", text, count=1)
        print("  - Wired Contacts CRUD, delete, filter, CSV export & campaigns to backend APIs")

    # 11. Replace stubbed exportCallLogsCSV / refreshCallLogs + add loadCallLogs()
    old_logs_stubs = """        function exportCallLogsCSV() {
            showToast('Exporting telephony call logs & transcripts to CSV...');
        }

        function refreshCallLogs() {
            showToast('Synchronized live call logs with Merkle audit ledger ✓');
        }"""
    real_logs_api = """        async function loadCallLogs() {
            try {
                const search = document.getElementById('logs-search-input')?.value.trim() || '';
                const voice = document.getElementById('logs-advance-voice')?.value || 'all';
                const qs = new URLSearchParams({ status: currentLogStatusFilter || 'all', voice, q: search }).toString();
                const res = await fetch('/api/v1/call-logs?' + qs, { headers: authHeaders() });
                if (!res.ok) return;
                const data = await res.json();
                const tbody = document.getElementById('call-logs-tbody');
                if (!tbody || !Array.isArray(data.logs)) return;

                let cAll = data.logs.length, cConn = 0, cMiss = 0, cVm = 0, cEsc = 0;
                tbody.innerHTML = data.logs.map(r => {
                    if (r.status === 'Connected') cConn++;
                    else if (r.status === 'Missed') cMiss++;
                    else if (r.status === 'Voicemail') cVm++;
                    else if (r.status === 'Escalated') cEsc++;
                    const colorMap = { Connected: '#0284c7', Missed: '#dc2626', Voicemail: '#3b82f6', Escalated: '#b45309' };
                    const cColor = colorMap[r.status] || '#0284c7';
                    const escUser = (r.user_msg || '').replace(/'/g, "\\'");
                    const escAgent = (r.agent_reply || '').replace(/'/g, "\\'");
                    return `
                    <tr class="call-log-row" data-status="${r.status}" data-voice="${r.voice_name}" style="border-bottom: 1px solid var(--border-subtle);">
                        <td style="padding: 14px 18px;">
                            <div style="font-weight: 800; color: var(--text-main);">${r.caller_name}</div>
                            <div style="font-size: 0.72rem; font-family: var(--font-mono); color: var(--text-muted);">${r.phone}</div>
                        </td>
                        <td style="padding: 14px 18px;">
                            <span style="font-size: 0.72rem; font-weight: 700; color: ${cColor}; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 999px;">● ${r.status}</span>
                        </td>
                        <td style="padding: 14px 18px;"><span style="font-size: 0.76rem; font-weight: 700; color: var(--text-main);">${r.voice_name}</span></td>
                        <td style="padding: 14px 18px; font-family: var(--font-mono); font-size: 0.76rem; color: var(--text-main);">${r.duration_sec}s <span style="color: #0284c7;">(${r.latency_ms}ms)</span></td>
                        <td style="padding: 14px 18px;">
                            <div style="font-size: 0.76rem; font-weight: 600; color: var(--text-main); max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${r.summary}</div>
                            <div style="font-size: 0.68rem; color: var(--text-muted); font-family: var(--font-mono);">Merkle ${r.merkle_hash}</div>
                        </td>
                        <td style="padding: 14px 18px; text-align: right;">
                            <div style="display: inline-flex; gap: 6px;">
                                <button type="button" onclick="playLogAudio('${r.voice_id}', '${escAgent}')" style="background: var(--bg-card-subtle); border: 1px solid var(--border); padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: var(--text-main); cursor: pointer;">▶ Play</button>
                                <button type="button" onclick="showInlineTranscript('${r.caller_name.replace(/'/g, "\\'")}', '${r.phone}', '${r.voice_name}', '${escUser}', '${escAgent}', '${r.merkle_hash}')" style="background: #0284c7; border: none; padding: 5px 10px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; color: #ffffff; cursor: pointer;">📄 Transcript</button>
                            </div>
                        </td>
                    </tr>`;
                }).join('');

                if (currentLogStatusFilter === 'all' && !search) {
                    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
                    setTxt('log-count-all', cAll);
                    setTxt('log-count-connected', cConn);
                    setTxt('log-count-missed', cMiss);
                    setTxt('log-count-voicemail', cVm);
                    setTxt('log-count-escalated', cEsc);
                }
            } catch (e) {}
        }

        function exportCallLogsCSV() {
            window.location.href = '/api/v1/call-logs/export';
            showToast('Downloading callbird_call_logs.csv...');
        }

        async function refreshCallLogs() {
            await loadCallLogs();
            await loadDashboardStats();
            showToast('Synchronized live call logs with SQLite & Merkle ledger ✓');
        }"""
    if old_logs_stubs in text:
        text = text.replace(old_logs_stubs, real_logs_api)
        print("  - Wired Call Logs fetch & CSV export to backend APIs")

    # 12. Persist simulator call turns to /api/v1/call-logs in appendCallLogEntry and route speakAgentReply
    old_append_log = "function appendCallLogEntry(caller, agentName, status, userMsg, agentReply) {"
    new_append_log = """async function appendCallLogEntry(caller, agentName, status, userMsg, agentReply) {
            try {
                await fetch('/api/v1/call-logs', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({
                        caller_name: caller,
                        phone: 'WebRTC Live',
                        status: status,
                        voice_id: activeVoiceId || 'priya',
                        voice_name: agentName,
                        user_msg: userMsg,
                        agent_reply: agentReply
                    })
                });
                loadCallLogs();
                loadDashboardStats();
                return;
            } catch (e) {}"""
    if old_append_log in text and "await fetch('/api/v1/call-logs'" not in text:
        text = text.replace(old_append_log, new_append_log)

    # 13. Hydrate persisted Contacts, Call Logs, Custom Fields, and Dashboard Stats on page load
    hydrate_hook = """
        document.addEventListener('DOMContentLoaded', () => {
            if (typeof loadContacts === 'function') loadContacts();
            if (typeof loadCallLogs === 'function') loadCallLogs();
            if (typeof loadCustomFields === 'function') loadCustomFields();
            if (typeof loadDashboardStats === 'function') loadDashboardStats();
            if (typeof updatePendingBadge === 'function') updatePendingBadge();
        });
    </script>"""
    if "loadDashboardStats();" not in text:
        text = text.replace("</script>\n</body>", hydrate_hook + "\n</body>")

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Finished {path}!")


for p in FILES:
    patch_file(p)

