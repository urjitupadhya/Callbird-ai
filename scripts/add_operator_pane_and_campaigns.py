#!/usr/bin/env python3
"""
1. Add Full-Tab Human Operator & Merkle Audit Desk (#pane-operator) inside the Studio console.
   - Global Kill Switch control (POST /api/v1/kill-switch)
   - Pending Human-in-the-Loop Approvals Queue (GET /api/v1/approvals -> Accept / Reject via POST /api/v1/approvals/{id}/decide)
   - SHA-256 Merkle Audit Ledger Table (GET /api/v1/audit/events)
2. Update #nav-pinned-operator and Simulator's Operator button to open #pane-operator via navToOperator().
3. Hydrate Dashboard's Active Agents list (#dash-agents-list) and Traffic total badge from /api/v1/dashboard/stats.
4. Hydrate Contacts -> Segments & Active Voice Campaigns table from /api/v1/campaigns.
"""

import os
import re
import subprocess
import tempfile

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
]

OPERATOR_PANE_HTML = """
        <!-- MODE: FULL-TAB HUMAN OPERATOR & AUDIT DESK -->
        <div class="studio-mode-pane" id="pane-operator" style="display: none;">
            <!-- Top Emergency Kill Switch & Status Strip -->
            <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 18px 24px; margin-bottom: 20px; box-shadow: var(--card-shadow); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px;">
                <div style="display: flex; align-items: center; gap: 12px;">
                    <div style="width: 44px; height: 44px; border-radius: 10px; background: rgba(2, 132, 199, 0.12); display: flex; align-items: center; justify-content: center; font-size: 1.35rem;">🛡️</div>
                    <div>
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <h2 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin: 0;">Human Operator &amp; Governance Desk</h2>
                            <span id="op-killswitch-pill" style="font-size: 0.7rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); border: 1px solid rgba(2, 132, 199, 0.25); padding: 2px 10px; border-radius: 999px;">
                                ● Automated Policy Guardrails Active
                            </span>
                        </div>
                        <p style="font-size: 0.78rem; color: var(--text-muted); margin: 2px 0 0 0;">
                            Dual-Custody Sign-Off for &gt;$250 Claims, Schedule Mutations &amp; SHA-256 Merkle Chain Verification
                        </p>
                    </div>
                </div>

                <div style="display: flex; align-items: center; gap: 10px;">
                    <button type="button" onclick="loadOperatorDesk()" style="background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); padding: 8px 14px; border-radius: 8px; font-weight: 700; font-size: 0.78rem; cursor: pointer;">
                        🔄 Refresh Queue
                    </button>
                    <button type="button" id="op-killswitch-btn" onclick="toggleOperatorKillSwitch()" style="background: #dc2626; color: #ffffff; border: none; padding: 8px 16px; border-radius: 8px; font-weight: 800; font-size: 0.78rem; cursor: pointer;">
                        ⛔ Engage Kill Switch
                    </button>
                </div>
            </div>

            <!-- Two-Column Operator Cockpit -->
            <div style="display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px;">
                <!-- Left: Pending Human Approvals -->
                <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--card-shadow); display: flex; flex-direction: column;">
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-subtle); padding-bottom: 12px; margin-bottom: 14px;">
                        <div>
                            <h3 style="font-size: 1rem; font-weight: 800; color: var(--text-main); margin: 0;">Pending Operator Approvals</h3>
                            <div style="font-size: 0.74rem; color: var(--text-muted);">Paused LangGraph checkpoints awaiting supervisor review</div>
                        </div>
                        <span id="op-pending-count" style="font-size: 0.74rem; font-family: var(--font-mono); font-weight: 800; color: #b45309; background: rgba(245, 158, 11, 0.14); padding: 3px 10px; border-radius: 999px;">0 Pending</span>
                    </div>

                    <div id="op-approvals-list" style="display: flex; flex-direction: column; gap: 12px; min-height: 280px;">
                        <div style="text-align: center; padding: 40px 16px; color: var(--text-muted); font-size: 0.84rem;">
                            Loading pending approvals...
                        </div>
                    </div>
                </div>

                <!-- Right: Immutable SHA-256 Merkle Audit Ledger -->
                <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--card-shadow); display: flex; flex-direction: column;">
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-subtle); padding-bottom: 12px; margin-bottom: 14px;">
                        <div>
                            <h3 style="font-size: 1rem; font-weight: 800; color: var(--text-main); margin: 0;">SHA-256 Merkle Audit Ledger</h3>
                            <div style="font-size: 0.74rem; color: var(--text-muted);">Tamper-evident cryptographic commit chain</div>
                        </div>
                        <span id="op-chain-status" style="font-size: 0.72rem; font-family: var(--font-mono); font-weight: 800; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 10px; border-radius: 999px;">CHAIN VALID ✓</span>
                    </div>

                    <div id="op-audit-events-list" style="display: flex; flex-direction: column; gap: 10px; max-height: 460px; overflow-y: auto;">
                        <div style="text-align: center; padding: 40px 16px; color: var(--text-muted); font-size: 0.84rem;">
                            Loading audit events...
                        </div>
                    </div>
                </div>
            </div>
        </div>
"""

OPERATOR_JS = """
        // ─── HUMAN OPERATOR & MERKLE AUDIT DESK ─────────────────────────────
        let operatorKillSwitchActive = false;

        function navToOperator(el) {
            switchStudioMode('operator');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            const navOp = el || document.getElementById('nav-pinned-operator');
            if (navOp) navOp.classList.add('active');
            loadOperatorDesk();
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        async function loadOperatorDesk() {
            // 1. Health & Kill Switch State
            try {
                const hRes = await fetch('/api/v1/health', { headers: authHeaders() });
                if (hRes.ok) {
                    const h = await hRes.json();
                    operatorKillSwitchActive = !!h.kill_switch_active;
                    const pill = document.getElementById('op-killswitch-pill');
                    const btn = document.getElementById('op-killswitch-btn');
                    if (operatorKillSwitchActive) {
                        if (pill) { pill.textContent = '⛔ GLOBAL KILL SWITCH ENGAGED'; pill.style.color = '#dc2626'; pill.style.background = 'rgba(239,68,68,0.12)'; }
                        if (btn) { btn.textContent = '▶ Resume Automated Execution'; btn.style.background = '#0284c7'; }
                    } else {
                        if (pill) { pill.textContent = '● Automated Policy Guardrails Active'; pill.style.color = '#0284c7'; pill.style.background = 'rgba(2,132,199,0.1)'; }
                        if (btn) { btn.textContent = '⛔ Engage Kill Switch'; btn.style.background = '#dc2626'; }
                    }
                }
            } catch (e) {}

            // 2. Pending Approvals Queue
            try {
                const aRes = await fetch('/api/v1/approvals', { headers: authHeaders() });
                if (aRes.ok) {
                    const approvals = await aRes.json();
                    const list = document.getElementById('op-approvals-list');
                    const badge = document.getElementById('op-pending-count');
                    if (badge) badge.textContent = `${approvals.length} Pending`;
                    if (typeof updatePendingBadge === 'function') updatePendingBadge();
                    if (list) {
                        if (!approvals.length) {
                            list.innerHTML = `<div style="padding: 32px 16px; text-align: center; background: var(--bg-card-subtle); border: 1px dashed var(--border); border-radius: 10px; color: var(--text-muted); font-size: 0.82rem;">✓ No pending approvals. Submit a refund &gt;$250 or schedule change in the Simulator to test dual-custody sign-off.</div>`;
                        } else {
                            list.innerHTML = approvals.map(card => {
                                const prop = card.proposed_action || {};
                                const pol = card.policy_evaluation || {};
                                return `
                                <div style="border: 1px solid var(--border); border-left: 4px solid #f59e0b; background: var(--bg-card-subtle); border-radius: 10px; padding: 14px;">
                                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                                        <span style="font-family: var(--font-mono); font-size: 0.74rem; font-weight: 800; color: #b45309;">${card.approval_id} · ${card.ticket_id}</span>
                                        <span style="font-family: var(--font-mono); font-size: 0.7rem; color: var(--text-muted);">${prop.action_type || 'action'}</span>
                                    </div>
                                    <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-main); margin-bottom: 4px;">"${card.input_text || ''}"</div>
                                    <div style="font-size: 0.74rem; color: var(--text-muted); margin-bottom: 10px;">
                                        Policy: ${pol.reason || 'Supervisor authorization required'} · Amount: $${prop.estimated_amount_usd ?? 0}
                                    </div>
                                    <div style="display: flex; gap: 8px;">
                                        <button type="button" onclick="decideOperatorApproval('${card.approval_id}', 'accept')" style="flex: 1; background: #0c3547; color: #fff; border: none; padding: 7px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer;">✓ Approve &amp; Resume LangGraph</button>
                                        <button type="button" onclick="decideOperatorApproval('${card.approval_id}', 'reject')" style="background: var(--bg-card); color: #dc2626; border: 1px solid var(--border); padding: 7px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer;">✕ Reject</button>
                                    </div>
                                </div>`;
                            }).join('');
                        }
                    }
                }
            } catch (e) {}

            // 3. Audit Events
            try {
                const eRes = await fetch('/api/v1/audit/events', { headers: authHeaders() });
                if (eRes.ok) {
                    const d = await eRes.json();
                    const statusEl = document.getElementById('op-chain-status');
                    if (statusEl) statusEl.textContent = d.chain_valid ? 'CHAIN VALID ✓' : 'INTEGRITY ALERT';
                    const wrap = document.getElementById('op-audit-events-list');
                    if (wrap) {
                        const events = (d.events || []).slice().reverse();
                        if (!events.length) {
                            wrap.innerHTML = `<div style="padding: 32px 16px; text-align: center; background: var(--bg-card-subtle); border: 1px dashed var(--border); border-radius: 10px; color: var(--text-muted); font-size: 0.82rem;">No committed write mutations in ledger yet.</div>`;
                        } else {
                            wrap.innerHTML = events.map(ev => `
                                <div style="border: 1px solid var(--border); background: var(--bg-card-subtle); border-radius: 8px; padding: 10px 12px; font-size: 0.76rem;">
                                    <div style="display: flex; justify-content: space-between; font-family: var(--font-mono); margin-bottom: 3px;">
                                        <strong style="color: #0284c7;">${ev.action}</strong>
                                        <span style="color: var(--text-muted);">${ev.result}</span>
                                    </div>
                                    <div style="color: var(--text-main);">Actor: ${ev.actor} · Resource: ${ev.resource_id} ${ev.approver_id ? '· Approved by: ' + ev.approver_id : ''}</div>
                                    <div style="font-family: var(--font-mono); font-size: 0.68rem; color: var(--text-muted); margin-top: 3px; word-break: break-all;">SHA-256: ${ev.event_hash}</div>
                                </div>
                            `).join('');
                        }
                    }
                }
            } catch (e) {}
        }

        async function decideOperatorApproval(approvalId, decision) {
            try {
                const res = await fetch('/api/v1/approvals/' + encodeURIComponent(approvalId) + '/decide', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ decision, operator_id: 'studio-operator-desk' })
                });
                const data = await res.json();
                if (res.ok) {
                    showToast(`Approval ${decision.toUpperCase()} committed · LangGraph resumed ✓`);
                    await loadOperatorDesk();
                    if (typeof loadDashboardStats === 'function') loadDashboardStats();
                } else {
                    showToast(data.detail || 'Could not process decision', true);
                }
            } catch (e) {
                showToast('Error contacting operator approval API', true);
            }
        }

        async function toggleOperatorKillSwitch() {
            const nextState = !operatorKillSwitchActive;
            try {
                const res = await fetch('/api/v1/kill-switch', {
                    method: 'POST',
                    headers: authHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({ active: nextState, reason: 'Operator Desk Toggle', operator_id: 'studio-operator-desk' })
                });
                if (res.ok) {
                    showToast(nextState ? '⛔ Global Kill Switch Engaged' : '✓ Automated Execution Resumed');
                    await loadOperatorDesk();
                }
            } catch (e) {
                showToast('Failed to toggle kill switch', true);
            }
        }

        async function loadCampaigns() {
            try {
                const res = await fetch('/api/v1/campaigns', { headers: authHeaders() });
                if (!res.ok) return;
                const data = await res.json();
                const tbody = document.getElementById('campaigns-table-tbody');
                if (!tbody) return;
                if (!data.campaigns || !data.campaigns.length) {
                    tbody.innerHTML = `<tr><td colspan="5" style="padding: 16px; text-align: center; color: var(--text-muted); font-size: 0.8rem;">No outbound campaigns launched yet. Click "Create Campaign" above to start one.</td></tr>`;
                    return;
                }
                tbody.innerHTML = data.campaigns.map(c => `
                    <tr style="border-bottom: 1px solid var(--border-subtle);">
                        <td style="padding: 12px 16px; font-weight: 700; color: var(--text-main);">${c.name}</td>
                        <td style="padding: 12px 16px; color: var(--text-muted);">${c.segment}</td>
                        <td style="padding: 12px 16px; font-family: var(--font-mono); color: #0284c7;">${c.voice_id.toUpperCase()}</td>
                        <td style="padding: 12px 16px;">${c.contacts_count} Contacts</td>
                        <td style="padding: 12px 16px;"><span style="font-size: 0.72rem; font-weight: 700; color: #0284c7; background: rgba(2,132,199,0.1); padding: 2px 8px; border-radius: 999px;">${c.status}</span></td>
                    </tr>
                `).join('');
            } catch (e) {}
        }
"""

for path in FILES:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    # 1. Wire #nav-pinned-operator and Simulator's Operator button to navToOperator()
    text = text.replace(
        '<a class="nav-item" id="nav-pinned-operator" href="/operator" title="Supervised Human-in-the-Loop Desk">',
        '<a class="nav-item" id="nav-pinned-operator" onclick="navToOperator(this)" title="Supervised Human-in-the-Loop Desk">'
    )
    text = text.replace(
        'onclick="window.location.href=\'/operator\'"',
        'onclick="navToOperator()"'
    )

    # 2. Insert #pane-operator right before #pane-governance if not already present
    if 'id="pane-operator"' not in text:
        gov_marker = '<div class="studio-mode-pane" id="pane-governance"'
        assert gov_marker in text, f"Missing #pane-governance in {path}"
        text = text.replace(gov_marker, OPERATOR_PANE_HTML + "\n        " + gov_marker)

    # 3. Give Dashboard's Active Users/Agents list & Traffic total badge live IDs
    text = text.replace(
        '<span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 8px; border-radius: 4px;">4 Active</span>',
        '<span id="dash-agents-count" style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 8px; border-radius: 4px;">4 Active</span>'
    )
    text = text.replace(
        '<div style="display: flex; flex-direction: column; gap: 12px; flex: 1;">',
        '<div id="dash-agents-list" style="display: flex; flex-direction: column; gap: 12px; flex: 1;">'
    )
    text = text.replace(
        '<span style="font-size: 0.76rem; font-weight: 700; color: var(--text-main);">Total Calls</span>',
        '<span id="dash-total-calls-pill" style="font-size: 0.76rem; font-weight: 700; color: var(--text-main);">Total Calls</span>'
    )

    # 4. Add Active Campaigns table inside #contacts-tab-segments
    seg_end_marker = '<!-- Inline Add Contact Drawer'
    if 'id="campaigns-table-tbody"' not in text and seg_end_marker in text:
        campaigns_block = """                    <div style="margin-top: 24px; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; background: var(--bg-card);">
                        <div style="padding: 12px 16px; background: var(--bg-card-subtle); border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-size: 0.84rem; font-weight: 800; color: var(--text-main);">📢 Active Voice AI Campaigns</span>
                            <button type="button" onclick="createVoiceCampaign()" style="background: #0c3547; color: #fff; border: none; border-radius: 6px; padding: 5px 12px; font-size: 0.74rem; font-weight: 700; cursor: pointer;">+ Launch Campaign</button>
                        </div>
                        <table style="width: 100%; border-collapse: collapse; font-size: 0.8rem; text-align: left;">
                            <thead>
                                <tr style="border-bottom: 1px solid var(--border); color: var(--text-muted); font-size: 0.72rem; text-transform: uppercase;">
                                    <th style="padding: 10px 16px;">Campaign</th>
                                    <th style="padding: 10px 16px;">Segment</th>
                                    <th style="padding: 10px 16px;">Voice Agent</th>
                                    <th style="padding: 10px 16px;">Reach</th>
                                    <th style="padding: 10px 16px;">Status</th>
                                </tr>
                            </thead>
                            <tbody id="campaigns-table-tbody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            """
        # Replace the closing </div></div> right before Inline Add Contact Drawer inside pane-contacts
        idx = text.index(seg_end_marker)
        seg_sub = text[idx - 120:idx]
        if '</div>\n                </div>\n            </div>' in seg_sub:
            text = text[:idx - 120] + seg_sub.replace('                </div>\n            </div>', campaigns_block, 1) + text[idx:]

    # 5. Add OPERATOR_JS and live dashboard agents/calls hydration + campaign reload
    if "function navToOperator" not in text:
        text = text.replace("function navToHome(el) {", OPERATOR_JS + "\n        function navToHome(el) {")

    # Hydrate dash-agents-list and dash-total-calls-pill inside loadDashboardStats
    old_reg_end = """                const regWrap = document.getElementById('dash-regions-grid');"""
    agents_hydration = """                const totalPill = document.getElementById('dash-total-calls-pill');
                if (totalPill && typeof s.total_calls === 'number') {
                    totalPill.textContent = `Total Calls: ${s.total_calls} (${s.connected_calls} Connected)`;
                }

                const agentsWrap = document.getElementById('dash-agents-list');
                const agentsBadge = document.getElementById('dash-agents-count');
                if (agentsWrap && Array.isArray(s.active_agents) && s.active_agents.length > 0) {
                    if (agentsBadge) agentsBadge.textContent = `${s.active_agents.length} Active`;
                    agentsWrap.innerHTML = s.active_agents.map(a => `
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg-card-subtle);">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 32px; height: 32px; border-radius: 6px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 0.9rem;">🎙️</div>
                                <div>
                                    <div style="font-weight: 700; font-size: 0.84rem; color: var(--text-main);">${a.name}</div>
                                    <div style="font-size: 0.72rem; color: var(--text-muted);">${a.calls} Governed Call(s)</div>
                                </div>
                            </div>
                            <span style="font-size: 0.68rem; font-weight: 800; color: #0284c7; background: rgba(2,132,199,0.12); padding: 2px 6px; border-radius: 4px;">ONLINE</span>
                        </div>
                    `).join('');
                }

                const regWrap = document.getElementById('dash-regions-grid');"""
    if "dash-agents-list" in text and "const agentsWrap =" not in text:
        text = text.replace(old_reg_end, agents_hydration)

    # Refresh operator & campaigns on switchStudioMode and createVoiceCampaign and DOMContentLoaded
    text = text.replace(
        "if (mode === 'dashboard' && typeof loadDashboardStats === 'function') loadDashboardStats();",
        "if (mode === 'dashboard' && typeof loadDashboardStats === 'function') loadDashboardStats();\n            if (mode === 'operator' && typeof loadOperatorDesk === 'function') loadOperatorDesk();"
    )
    text = text.replace(
        "else if (mode === 'governance') {",
        "else if (mode === 'operator') {\n                const navOp = document.getElementById('nav-pinned-operator');\n                if (navOp) navOp.classList.add('active');\n            } else if (mode === 'governance') {"
    )
    text = text.replace(
        "if (typeof loadCustomFields === 'function') loadCustomFields();",
        "if (typeof loadCustomFields === 'function') loadCustomFields();\n            if (typeof loadCampaigns === 'function') loadCampaigns();\n            if (typeof loadOperatorDesk === 'function') loadOperatorDesk();"
    )
    text = text.replace(
        "showToast(`Campaign \"${data.campaign.name}\" launched (${data.campaign.contacts_count} contacts queued)!`);",
        "showToast(`Campaign \"${data.campaign.name}\" launched (${data.campaign.contacts_count} contacts queued)!`);\n                    if (typeof loadCampaigns === 'function') loadCampaigns();"
    )

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    # Syntax check
    scripts = re.findall(r'<script[^>]*>([\s\S]*?)<\/script>', text)
    for idx, s in enumerate(scripts):
        if not s.strip(): continue
        tmp = os.path.join(tempfile.gettempdir(), f'op_chk_{os.path.basename(path)}_{idx}.js')
        with open(tmp, 'w', encoding='utf-8') as tf: tf.write(s)
        p = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
    print(f"Updated & verified {path}")

