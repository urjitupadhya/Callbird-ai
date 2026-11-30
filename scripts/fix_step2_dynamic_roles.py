#!/usr/bin/env python3
"""
scripts/fix_step2_dynamic_roles.py
Updates frontend/public/dashboard.html, frontend/dashboards/index.html, and ui/index.html:
1. Gives IDs to Step 1 quote elements (#ob-quote-text, #ob-quote-author)
2. Gives ID #ob-quick-chips to Step 2 quick prompt chips container
3. Gives ID #ob-template-grid to Step 2 enterprise template grid
4. Attaches oninput="onOrgNameInputChange(this.value)" to #ob-org-name
5. Implements full ROLE_DATA dictionary for all 8 enterprise roles with:
   - Customized prompt textarea value & placeholder
   - Customized quote and quoteAuthor in Step 1
   - 4 role-specific quick prompt chips in Step 2
   - 4 role-specific enterprise template cards in Step 2
6. Updates selectSarvamRole() to dynamically populate all of the above
7. Connects onOrgNameInputChange() for real-time live typing
8. Ensures Phone Simulator dynamically speaks and displays using the selected organization
"""

import sys
import re

TARGET_FILES = [
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
    "ui/index.html"
]

JS_ROLE_DATA_AND_FUNCTIONS = '''
    // Enterprise Role Configurations for Onboarding & Simulator
    window.ROLE_DATA = {
        'automotive': {
            orgName: 'BMW ConnectedDrive Concierge',
            category: 'AUTOMOTIVE',
            prompt: 'Build a voice agent that answers customer calls for BMW ConnectedDrive. Greet the caller warmly, triage warning alerts (battery low, tire pressure, brake pads), book an authorized service appointment, and enforce our strict $250 roadside assistance ceiling...',
            quote: '"Our BMW ConnectedDrive roadside triage and aftersales service calls now run across four languages with zero hallucinations and strict $250 repair caps."',
            quoteAuthor: '— VP of Connected Fleet & Customer Operations',
            defaultVoice: 'priya',
            chips: [
                { id: 'roadside', label: '🚗 Roadside Triage', prompt: 'Build a 24/7 Roadside Assistance agent for BMW ConnectedDrive. Diagnose battery, tire pressure, and engine alerts, dispatch authorized towing, and enforce our $250 repair ceiling.' },
                { id: 'service', label: '🔧 Recall & Service', prompt: 'Build an Aftersales Service Booking agent that schedules routine maintenance, recall checks, and reserves loaner vehicles with automated calendar sync.' },
                { id: 'warranty', label: '🛡️ Warranty Escrow', prompt: 'Build a Warranty Claims Escrow agent that validates customer VINs, approves repairs under $250, and requests supervisor approval for larger claims.' },
                { id: 'ev', label: '⚡ EV Fast-Charge', prompt: 'Build an EV Fleet Telematics assistant that triages low battery warnings, routes drivers to high-speed DC charging stations, and updates fleet telemetry.' }
            ],
            templates: [
                { id: 'bmw_roadside', icon: '🚗', tag: 'AUTOMOTIVE', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Roadside Emergency & Triage', desc: 'Dispatches tow truck, validates vehicle VIN, checks warranty status, and enforces $250 autonomous spend cap.', active: true },
                { id: 'service_booking', icon: '🔧', tag: 'AFTERSALES', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Service & Recall Scheduler', desc: 'Books maintenance appointments, reserves loaner vehicles, and checks open OEM recall campaigns.', active: false },
                { id: 'warranty_escrow', icon: '🛡️', tag: 'GOVERNANCE', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Warranty Claim & Escrow', desc: 'Approves repairs up to $250 immediately. Larger amounts trigger human operator sign-off with Merkle hash.', active: false },
                { id: 'ev_telematics', icon: '⚡', tag: 'EV FLEET', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'EV Battery & Range SOS', desc: 'Detects low battery alerts (<8%), directs driver to nearest high-speed DC charger, updates fleet map.', active: false }
            ]
        },
        'logistics': {
            orgName: 'TransGlobal Freight & Fleet',
            category: 'LOGISTICS',
            prompt: 'Build a 24/7 Fleet Dispatch & Logistics voice agent for TransGlobal Freight & Fleet. Triage driver route alerts, track shipment ETA, coordinate warehouse bay handoffs, and handle urgent breakdown logistics.',
            quote: '"TransGlobal Freight & Fleet dispatch agents triage driver route disruptions and cold-chain temperature alerts in real time with sub-150ms voice latency."',
            quoteAuthor: '— VP of Global Logistics & Fleet Operations',
            defaultVoice: 'priya',
            chips: [
                { id: 'dispatch_triage', label: '🚚 Dispatch Triage', prompt: 'Build a 24/7 driver dispatch triage agent for TransGlobal Freight & Fleet to handle route deviations, traffic rerouting, and bay assignments.' },
                { id: 'shipment_eta', label: '📦 Track Shipment ETA', prompt: 'Build a real-time freight tracking voice bot that validates BOL numbers and provides live GPS arrival windows.' },
                { id: 'cold_chain', label: '❄️ Cold-Chain Alert', prompt: 'Build an emergency cold-chain monitoring agent that alerts drivers to reefer temperature spikes and re-routes perishable cargo.' },
                { id: 'breakdown_sos', label: '🚨 Driver Breakdown', prompt: 'Build an emergency roadside dispatch agent for heavy commercial trucks to coordinate mobile mechanics and authorized towing under $250.' }
            ],
            templates: [
                { id: 'fleet_dispatch', icon: '🚚', tag: 'LOGISTICS', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Fleet Dispatch & Route Triage', desc: 'Coordinates freight routing, warehouse dock appointments, and handles driver check-in autonomously.', active: true },
                { id: 'cargo_tracking', icon: '📦', tag: 'FREIGHT', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Shipment Tracking & ETA', desc: 'Verifies bill of lading (BOL), pulls real-time telematics GPS coordinates, and predicts dock arrival.', active: false },
                { id: 'coldchain_guard', icon: '❄️', tag: 'TELEMETRICS', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Cold-Chain Telemetry Guard', desc: 'Monitors refrigerated trailer sensors, detects temperature anomalies, and alerts dispatchers instantly.', active: false },
                { id: 'fleet_breakdown', icon: '🚨', tag: 'ROADSIDE SOS', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Commercial Vehicle Breakdown', desc: 'Dispatches emergency heavy-duty towing and mobile roadside repair with $250 pre-approved authorization.', active: false }
            ]
        },
        'dealership': {
            orgName: 'Apex Motor Group Dealership',
            category: 'AFTERSALES',
            prompt: 'Build an Aftersales Service Booking voice agent for Apex Motor Group. Greet callers warmly, schedule routine maintenance and recall checks, reserve loaner vehicles, and provide instant transparent repair quotes.',
            quote: '"Apex Motor Group service booking agents schedule routine maintenance and reserve loaner vehicles with automated calendar sync, reducing hold times to zero."',
            quoteAuthor: '— Director of Dealership Aftersales & Service',
            defaultVoice: 'rachel',
            chips: [
                { id: 'service_booking', label: '🔧 Service Booking', prompt: 'Build an Aftersales Service Booking agent for Apex Motor Group that schedules routine maintenance, 10k-mile inspections, and loaner cars.' },
                { id: 'loaner_reserve', label: '📅 Reserve Loaner', prompt: 'Build a loaner vehicle reservation concierge that checks vehicle availability and syncs with dealership schedule.' },
                { id: 'oem_recall', label: '🚗 Recall Check', prompt: 'Build an OEM safety recall checker that queries active recall campaigns by VIN and schedules complimentary recall fixes.' },
                { id: 'repair_quote', label: '💰 Repair Estimate', prompt: 'Build an automated repair estimate advisor that provides transparent itemized parts and labor pricing.' }
            ],
            templates: [
                { id: 'service_booking', icon: '🔧', tag: 'AFTERSALES', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Service & Recall Scheduler', desc: 'Books maintenance appointments, reserves loaner vehicles, and checks open OEM recall campaigns.', active: true },
                { id: 'loaner_concierge', icon: '📅', tag: 'COURTESY FLEET', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Loaner Vehicle Concierge', desc: 'Verifies driver insurance, reserves dealership loaner vehicles, and sends digital pickup passes.', active: false },
                { id: 'parts_pricing', icon: '💰', tag: 'ESTIMATES', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Transparent Repair Estimates', desc: 'Generates itemized labor and parts quotes, answers warranty coverage questions, and sends SMS estimates.', active: false },
                { id: 'tradein_eval', icon: '🚗', tag: 'SALES & TRADE', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Trade-In & Appraisal Booking', desc: 'Collects mileage and condition details, provides preliminary trade estimates, and books appraisals.', active: false }
            ]
        },
        'warranty': {
            orgName: 'ShieldGuard Auto Warranty',
            category: 'GOVERNANCE',
            prompt: 'Build a Warranty Claims Escrow voice agent for ShieldGuard Auto Warranty. Validate policy numbers, verify claim eligibility, authorize covered repairs under our strict $250 spend cap, and route complex claims to adjusters.',
            quote: '"ShieldGuard warranty claims agents validate policy numbers and authorize repair claims under our strict $250 ceiling with tamper-evident Merkle logging."',
            quoteAuthor: '— Head of Claims & Underwriting Governance',
            defaultVoice: 'hans',
            chips: [
                { id: 'file_claim', label: '🛡️ File Claim', prompt: 'Build an intake agent for ShieldGuard Warranty that validates policy coverage, VIN, and reported diagnostic failure codes.' },
                { id: 'instant_payout', label: '💵 Under $250 Payout', prompt: 'Build an automated approval agent that instantly validates and disburses claims under $250 with cryptographic audit trails.' },
                { id: 'policy_check', label: '📋 Policy Verification', prompt: 'Build an automated policy lookup agent that confirms deductible amounts, remaining term, and covered component exclusions.' },
                { id: 'adjuster_escrow', label: '👤 Escalate to Adjuster', prompt: 'Build an escalation coordinator that packages telemetry, estimates, and photos before warm-transferring to a senior adjuster.' }
            ],
            templates: [
                { id: 'warranty_escrow', icon: '🛡️', tag: 'GOVERNANCE', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Warranty Claim & Escrow', desc: 'Approves repairs up to $250 immediately. Larger amounts trigger human operator sign-off with Merkle hash.', active: true },
                { id: 'policy_verifier', icon: '📋', tag: 'ELIGIBILITY', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Policy Eligibility Checker', desc: 'Validates customer VIN, verifies active coverage dates, and determines deductible liabilities.', active: false },
                { id: 'mechanic_direct', icon: '🔧', tag: 'DIRECT REPAIR', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Certified Repair Shop Portal', desc: 'Enables certified mechanics to submit diagnostic codes (DTC) and receive instant electronic payout authorization.', active: false },
                { id: 'fraud_prevention', icon: '⚡', tag: 'AUDIT & AST', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Tamper-Evident Claims Ledger', desc: 'Logs every claim decision and operator override to a SHA-256 Merkle chain for SOC2 / ISO compliance.', active: false }
            ]
        },
        'developer': {
            orgName: 'Autonomous Voice Lab',
            category: 'TELEPHONY',
            prompt: 'Build a programmable duplex voice telephony agent for Autonomous Voice Lab. Stream real-time WebRTC audio, execute custom LangGraph tool calling, and trigger Merkle-signed ledger webhooks.',
            quote: '"Autonomous Voice Lab streams duplex WebRTC audio with deterministic safety policies executed outside LLM prompts with sub-150ms round-trip latency."',
            quoteAuthor: '— Lead Systems Architect',
            defaultVoice: 'rachel',
            chips: [
                { id: 'webrtc_stream', label: '💻 WebRTC Streaming', prompt: 'Build a high-performance WebRTC bidirectional audio stream agent with live acoustic VAD and turn barge-in.' },
                { id: 'langgraph_hook', label: '⚡ LangGraph Hook', prompt: 'Build an agent that executes a 7-node LangGraph state machine with deterministic JSON schema validation.' },
                { id: 'merkle_audit', label: '🔗 Merkle SHA-256', prompt: 'Build a compliance agent that writes cryptographic hashes of every voice transaction to a tamper-evident audit ledger.' },
                { id: 'latency_eval', label: '📊 Latency Benchmark', prompt: 'Build a test agent that benchmarks STT, LLM inference, and TTS latency SLAs on live telephony lines.' }
            ],
            templates: [
                { id: 'dev_telephony', icon: '💻', tag: 'TELEPHONY', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Duplex WebRTC Voice Gateway', desc: 'Direct browser WebRTC and SIP telephony bridging with sub-150ms acoustic response time.', active: true },
                { id: 'langgraph_agent', icon: '⚡', tag: 'LANGGRAPH', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: '7-Node State Machine Agent', desc: 'Orchestrates intent classification, RAG retrieval, AST policy gating, and external API tool calling.', active: false },
                { id: 'audit_webhook', icon: '🔗', tag: 'WEBHOOKS', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Merkle SHA-256 Ledger Hook', desc: 'Cryptographically records every spoken commitment and spend authorization to immutable ledger.', active: false },
                { id: 'latency_sla', icon: '📊', tag: 'BENCHMARK', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Acoustic SLA Latency Monitor', desc: 'Profiles STT, LLM time-to-first-token, and TTS chunking latency in real time.', active: false }
            ]
        },
        'contactcenter': {
            orgName: 'Horizon Customer Operations',
            category: 'CONTACT CENTER',
            prompt: 'Build an enterprise Contact Center voice agent for Horizon Customer Operations. Answer high-volume customer inquiries, resolve tier-1 tickets, provide instant account lookups, and route VIP callers to specialist queues.',
            quote: '"Horizon Customer Operations handles 24/7 high-volume customer inquiries and resolves 74% of tier-1 support tickets autonomously with zero human burnout."',
            quoteAuthor: '— VP of Customer Experience & Operations',
            defaultVoice: 'priya',
            chips: [
                { id: 'tier1_support', label: '🎧 Tier-1 Support', prompt: 'Build a 24/7 customer support voice agent that resolves common account questions, billing inquiries, and reset requests.' },
                { id: 'ticket_lookup', label: '⚡ Ticket Lookup', prompt: 'Build an agent that checks Zendesk/Jira support ticket status and updates customers on ongoing investigations.' },
                { id: 'vip_queue', label: '👤 VIP Specialist', prompt: 'Build an intelligent IVR agent that identifies high-value enterprise accounts and routes them to dedicated account managers.' },
                { id: 'csat_survey', label: '⭐ CSAT Survey', prompt: 'Build a friendly post-call satisfaction surveyor that collects voice feedback and NPS scores.' }
            ],
            templates: [
                { id: 'tier1_support', icon: '🎧', tag: 'CONTACT CENTER', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Tier-1 Customer Support Desk', desc: 'Handles high-volume inbound inquiries, resolves account queries, and deflects repetitive tickets.', active: true },
                { id: 'smart_ivr', icon: '⚡', tag: 'INTELLIGENT IVR', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Conversational Call Router', desc: 'Replaces rigid touch-tone menus with natural conversational intent recognition and VIP escalation.', active: false },
                { id: 'knowledge_rag', icon: '📚', tag: 'KNOWLEDGE RAG', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Grounding & Policy Assistant', desc: 'Answers complex policy inquiries with strict citation grounding and anti-hallucination guardrails.', active: false },
                { id: 'postcall_csat', icon: '⭐', tag: 'EVALS & CSAT', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Automated CSAT Voice Survey', desc: 'Conducts concise 2-question post-interaction surveys with automated sentiment analysis.', active: false }
            ]
        },
        'billing': {
            orgName: 'RevStream Escrow & Billing',
            category: 'FINANCE',
            prompt: 'Build an Inbound Invoicing & Collections voice agent for RevStream Escrow & Billing. Process invoice payments, send Net-30 reminders, verify account balances, and issue secure digital payment links.',
            quote: '"RevStream Inbound Invoicing processes payments and automates Net-30 payment reminders seamlessly, reducing DSO by 18 days."',
            quoteAuthor: '— Head of Revenue Operations & Billing',
            defaultVoice: 'rachel',
            chips: [
                { id: 'pay_invoice', label: '💳 Pay Invoice', prompt: 'Build a PCI-compliant voice agent that accepts phone payments and transmits tokenized receipts via SMS.' },
                { id: 'digital_receipt', label: '🧾 Digital Receipt', prompt: 'Build an automated billing assistant that verifies paid invoice numbers and sends PDF receipts instantly.' },
                { id: 'net30_remind', label: '📅 Net-30 Extension', prompt: 'Build a payment arrangement coordinator that approves 14-day payment extensions within company policy bounds.' },
                { id: 'balance_check', label: '💰 Account Balance', prompt: 'Build a secure voice portal that authenticates customer account IDs and reads current outstanding balances.' }
            ],
            templates: [
                { id: 'invoice_pay', icon: '💳', tag: 'BILLING & ESCROW', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Inbound Invoicing & Payments', desc: 'Processes telephone payments securely, issues tokenized receipts, and updates ERP records.', active: true },
                { id: 'net30_arrangements', icon: '📅', tag: 'COLLECTIONS', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Payment Plan Negotiator', desc: 'Assesses overdue invoices and sets up structured Net-30 payment arrangements within policy limits.', active: false },
                { id: 'dispute_escrow', icon: '🛡️', tag: 'DISPUTE ESCROW', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Invoice Dispute & Escrow Hold', desc: 'Places disputed line-items into escrow while releasing uncontested invoice balances.', active: false },
                { id: 'account_auth', icon: '💰', tag: 'SECURITY', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Account Verification & Receipts', desc: 'Sends multi-factor verification codes before reading statement balances or emailing statements.', active: false }
            ]
        },
        'exploring': {
            orgName: 'Acme Corporation',
            category: 'ENTERPRISE',
            prompt: 'Build an intelligent 24/7 customer concierge voice agent for Acme Corporation. Greet callers warmly, answer product and service FAQs, schedule consultations, and route complex inquiries.',
            quote: '"Callbird AI enterprise voice agents deliver sub-150ms duplex voice intelligence with deterministic spend caps and full telephony integration."',
            quoteAuthor: '— Enterprise Voice Architect',
            defaultVoice: 'priya',
            chips: [
                { id: 'concierge', label: '🤖 Enterprise Assistant', prompt: 'Build an intelligent 24/7 corporate concierge that greets callers, answers company FAQs, and routes calls.' },
                { id: 'schedule_demo', label: '📅 Book Consultation', prompt: 'Build a scheduling agent that checks representative availability and books executive product demos.' },
                { id: 'faq_rag', label: '💡 Product FAQ RAG', prompt: 'Build a voice agent grounded in company knowledge base documents to answer technical product questions.' },
                { id: 'operator_xfer', label: '📞 Live Transfer', prompt: 'Build an agent that collects caller context and smoothly transfers the call to a human operator desk.' }
            ],
            templates: [
                { id: 'enterprise_concierge', icon: '🤖', tag: 'ENTERPRISE', tagBg: 'rgba(2, 132, 199, 0.1)', tagColor: '#0284c7', title: 'Enterprise Omnichannel Concierge', desc: 'Answers company FAQs, captures inbound lead details, and routes priority callers to representatives.', active: true },
                { id: 'demo_booker', icon: '📅', tag: 'SCHEDULING', tagBg: 'rgba(14, 165, 233, 0.1)', tagColor: '#0284c7', title: 'Executive Consultation Booker', desc: 'Syncs with Google/Outlook calendars to seamlessly book qualified enterprise trial demonstrations.', active: false },
                { id: 'product_advisor', icon: '💡', tag: 'SOLUTIONS', tagBg: 'rgba(16, 185, 129, 0.1)', tagColor: '#059669', title: 'Product & Pricing Advisor', desc: 'Provides transparent packaging information, answers technical requirements, and generates quotes.', active: false },
                { id: 'operator_desk', icon: '📞', tag: 'DISPATCH', tagBg: 'rgba(245, 158, 11, 0.1)', tagColor: '#d97706', title: 'Warm Operator Transfer Queue', desc: 'Performs pre-screening and context packaging before bridging callers to human operators.', active: false }
            ]
        }
    };

    // Live Organization Name Input Listener
    window.onOrgNameInputChange = function(val) {
        var cleanVal = (val || '').trim() || 'Callbird Support';
        try {
            localStorage.setItem('callbird_active_org', cleanVal);
        } catch(e) {}
        if (typeof updateSimulatorOrgBadge === 'function') {
            updateSimulatorOrgBadge(cleanVal);
        }
        var sOrg = document.getElementById('ob-summary-org');
        if (sOrg) sOrg.textContent = cleanVal;
    };

    // Render Quick Prompt Chips for Current Role
    window.renderStep2Chips = function(roleKey) {
        var container = document.getElementById('ob-quick-chips');
        if (!container) return;
        var cfg = window.ROLE_DATA[roleKey] || window.ROLE_DATA['automotive'];
        var chipsHtml = '';
        cfg.chips.forEach(function(chip) {
            chipsHtml += '<button type="button" onclick="setAgentPromptExampleText(' + JSON.stringify(chip.prompt) + ')" style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 0.72rem; color: var(--text-muted); cursor: pointer; transition: all 0.15s ease;" onmouseover="this.style.color=\\'#0284c7\\';this.style.borderColor=\\'#0284c7\\'" onmouseout="this.style.color=\\'var(--text-muted)\\';this.style.borderColor=\\'var(--border)\\'">' + chip.label + '</button>';
        });
        container.innerHTML = chipsHtml;
    };

    // Render Step 2 Enterprise Templates for Current Role
    window.renderStep2Templates = function(roleKey) {
        var grid = document.getElementById('ob-template-grid');
        if (!grid) return;
        var cfg = window.ROLE_DATA[roleKey] || window.ROLE_DATA['automotive'];
        var tplHtml = '';
        cfg.templates.forEach(function(tpl, idx) {
            var activeClass = tpl.active ? ' active-template' : '';
            var activeBadge = tpl.active 
                ? '<div style="margin-top: 14px; font-size: 0.74rem; font-weight: 700; color: #0284c7;">✓ Template Active</div>'
                : '<div style="margin-top: 14px; font-size: 0.74rem; font-weight: 600; color: var(--text-muted);">Use Template →</div>';
            tplHtml += '<div class="sarvam-template-card' + activeClass + '" onclick="applyDynamicTemplate(' + JSON.stringify(tpl.id) + ', this, ' + JSON.stringify(tpl.desc) + ')">'
                + '<div>'
                + '<div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">'
                + '<span style="font-size: 1.3rem;">' + tpl.icon + '</span>'
                + '<span style="font-size: 0.68rem; font-weight: 800; background: ' + tpl.tagBg + '; color: ' + tpl.tagColor + '; padding: 2px 8px; border-radius: 4px;">' + tpl.tag + '</span>'
                + '</div>'
                + '<div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); margin-bottom: 4px;">' + tpl.title + '</div>'
                + '<p style="font-size: 0.75rem; color: var(--text-muted); margin: 0; line-height: 1.45;">' + tpl.desc + '</p>'
                + '</div>'
                + activeBadge
                + '</div>';
        });
        grid.innerHTML = tplHtml;
    };

    // Set custom text directly into Step 2 Prompt Area
    window.setAgentPromptExampleText = function(text) {
        var ta = document.getElementById('ob-agent-prompt');
        if (ta) {
            ta.value = text;
            ta.focus();
            if (typeof showToast === 'function') showToast('Prompt blueprint applied!', 'info');
        }
    };

    // Apply template dynamically
    window.applyDynamicTemplate = function(tplId, cardEl, tplDesc) {
        document.querySelectorAll('.sarvam-template-card').forEach(function(el) {
            el.classList.remove('active-template');
            var footer = el.querySelector('div:last-child');
            if (footer) {
                footer.textContent = 'Use Template →';
                footer.style.color = 'var(--text-muted)';
                footer.style.fontWeight = '600';
            }
        });
        if (cardEl) {
            cardEl.classList.add('active-template');
            var footer = cardEl.querySelector('div:last-child');
            if (footer) {
                footer.textContent = '✓ Template Active';
                footer.style.color = '#0284c7';
                footer.style.fontWeight = '700';
            }
        }
        var ta = document.getElementById('ob-agent-prompt');
        if (ta && tplDesc) {
            var activeOrg = window.getActiveOrgName();
            ta.value = 'Build a voice agent for ' + activeOrg + '. ' + tplDesc;
        }
        if (typeof showToast === 'function') showToast('Enterprise template calibrated!', 'success');
    };

    // Dynamically Select Role in Step 1
    window.selectSarvamRole = function(cardEl, roleKey, defaultOrgName) {
        document.querySelectorAll('.sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        currentSarvamRole = roleKey;
        
        var cfg = window.ROLE_DATA[roleKey] || window.ROLE_DATA['automotive'];
        var chosenOrg = defaultOrgName || cfg.orgName;

        // 1. Update Org Input
        var nameInput = document.getElementById('ob-org-name');
        if (nameInput) {
            nameInput.value = chosenOrg;
        }

        // 2. Update Step 1 Left Sidebar Testimonial Quote
        var quoteText = document.getElementById('ob-quote-text');
        if (quoteText) quoteText.textContent = cfg.quote;
        var quoteAuthor = document.getElementById('ob-quote-author');
        if (quoteAuthor) quoteAuthor.textContent = cfg.quoteAuthor;

        // 3. Update Step 2 Prompt Textarea & Placeholder
        var promptTa = document.getElementById('ob-agent-prompt');
        if (promptTa) {
            promptTa.value = cfg.prompt;
            promptTa.placeholder = cfg.prompt;
        }

        // 4. Update Step 2 Quick Prompt Chips
        window.renderStep2Chips(roleKey);

        // 5. Update Step 2 Curated Templates
        window.renderStep2Templates(roleKey);

        // 6. Save in LocalStorage
        try {
            localStorage.setItem('callbird_active_org', chosenOrg);
            localStorage.setItem('callbird_active_role', roleKey);
        } catch(e) {}

        // 7. Update Live Simulator Org Badge
        if (typeof updateSimulatorOrgBadge === 'function') {
            updateSimulatorOrgBadge(chosenOrg);
        }

        // 8. Update Summary Org in Step 5
        var summaryOrg = document.getElementById('ob-summary-org');
        if (summaryOrg) summaryOrg.textContent = chosenOrg;

        if (typeof showToast === 'function') showToast('Enterprise Domain: ' + chosenOrg, 'info');
    };
'''

def patch_file(path):
    print(f"Patching {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add id="ob-quote-text" and id="ob-quote-author" to Step 1 quote
    # Look for the testimonial block
    old_quote_pattern = r'(<div style="background:\s*rgba\(2,\s*132,\s*199,\s*0\.1\);[^>]*>[\s\S]*?<p\s+)(style="font-size:\s*0\.78rem;[^>]*>)([\s\S]*?<\/p>[\s\S]*?<div\s+)(style="font-size:\s*0\.72rem;[^>]*>)'
    if re.search(old_quote_pattern, content):
        content = re.sub(
            old_quote_pattern,
            r'\1id="ob-quote-text" \2\3id="ob-quote-author" \4',
            content,
            count=1
        )
        print("  -> Added #ob-quote-text and #ob-quote-author")
    else:
        print("  (Note: Quote IDs might already exist or pattern differed)")

    # 2. Add id="ob-quick-chips" to the quick chips container in Step 2
    old_chips_div = '<div style="display: flex; flex-wrap: wrap; gap: 6px;">'
    new_chips_div = '<div id="ob-quick-chips" style="display: flex; flex-wrap: wrap; gap: 6px;">'
    if old_chips_div in content:
        content = content.replace(old_chips_div, new_chips_div, 1)
        print("  -> Added #ob-quick-chips container id")

    # 3. Add id="ob-template-grid" to the template grid in Step 2
    old_tpl_grid = '<div class="sarvam-template-grid">'
    new_tpl_grid = '<div class="sarvam-template-grid" id="ob-template-grid">'
    if old_tpl_grid in content:
        content = content.replace(old_tpl_grid, new_tpl_grid, 1)
        print("  -> Added #ob-template-grid id")

    # 4. Add oninput="onOrgNameInputChange(this.value)" to #ob-org-name
    old_org_input = 'id="ob-org-name" value="BMW ConnectedDrive Concierge"'
    new_org_input = 'id="ob-org-name" oninput="onOrgNameInputChange(this.value)" value="BMW ConnectedDrive Concierge"'
    if old_org_input in content:
        content = content.replace(old_org_input, new_org_input, 1)
        print("  -> Attached onOrgNameInputChange to #ob-org-name")

    # 5. Replace existing window.selectSarvamRole definition with JS_ROLE_DATA_AND_FUNCTIONS
    # Find window.selectSarvamRole = function(
    select_role_start = content.find("window.selectSarvamRole = function")
    if select_role_start != -1:
        # Find where it ends (usually around window.selectSarvamVoice)
        select_voice_start = content.find("window.selectSarvamVoice = function", select_role_start)
        if select_voice_start != -1:
            content = content[:select_role_start] + JS_ROLE_DATA_AND_FUNCTIONS.strip() + "\n\n    " + content[select_voice_start:]
            print("  -> Replaced selectSarvamRole with complete dynamic ROLE_DATA engine")
        else:
            print("  [ERROR] Could not find window.selectSarvamVoice boundary")
    else:
        print("  [ERROR] Could not find window.selectSarvamRole")

    # 6. Ensure openOnboardingWizard calls renderStep2Chips and renderStep2Templates
    if "openOnboardingWizard = function" in content:
        target_open = "console.log('Opening Onboarding Wizard (Split-Screen Mode)...');"
        injection = target_open + "\n        if (typeof renderStep2Chips === 'function') renderStep2Chips(currentSarvamRole || 'automotive');\n        if (typeof renderStep2Templates === 'function') renderStep2Templates(currentSarvamRole || 'automotive');"
        if target_open in content and "renderStep2Chips" not in content[content.find(target_open):content.find(target_open)+250]:
            content = content.replace(target_open, injection, 1)
            print("  -> Hooked renderStep2Chips and renderStep2Templates into openOnboardingWizard")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Successfully saved {path}\n")

if __name__ == "__main__":
    for p in TARGET_FILES:
        patch_file(p)
    print("All files patched successfully!")
