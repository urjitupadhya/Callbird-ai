import os

def generate_home_pane_html():
    return '''
        <!-- ========================================== -->
        <!-- MODE 0: HOME / ONBOARDING ACTION LIST      -->
        <!-- (Inspired by MyOperator Enterprise Setup)  -->
        <!-- ========================================== -->
        <div class="studio-mode-pane" id="pane-home" style="display: none;">
            <!-- Welcome Banner -->
            <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin-bottom: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
                <div>
                    <h2 style="font-size: 1.4rem; font-weight: 800; color: #0c3547; margin: 0; display: flex; align-items: center; gap: 8px;">
                        <span>Hello Urjit, Welcome to Callbird AI!</span>
                        <span style="font-size: 1.4rem;">👋</span>
                    </h2>
                    <p style="font-size: 0.88rem; color: var(--text-muted); margin: 6px 0 0 0;">
                        Your 14-day Enterprise Voice Agent trial is active. Complete the setup actions below to launch your autonomous telephony agents.
                    </p>
                </div>
                <div style="display: flex; align-items: center; gap: 10px;">
                    <div style="background: rgba(2, 132, 199, 0.08); border: 1px solid rgba(2, 132, 199, 0.25); padding: 8px 14px; border-radius: 8px; text-align: right;">
                        <div style="font-size: 0.72rem; color: #0284c7; font-weight: 700; text-transform: uppercase;">Trial Status</div>
                        <div style="font-size: 0.92rem; font-weight: 800; color: #0c3547;">14 Days Left · Full Core</div>
                    </div>
                    <button onclick="switchStudioMode('workbench')" style="background: #0c3547; color: #fff; border: none; padding: 10px 18px; border-radius: 8px; font-size: 0.82rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; gap: 6px; box-shadow: var(--shadow-sm);">
                        <span>Open Voice Studio</span>
                        <span>→</span>
                    </button>
                </div>
            </div>

            <!-- Two-Column Layout: Left (Action List ~68%) + Right (Help & Updates ~32%) -->
            <div style="display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 20px;">
                <!-- Left: Action List & Video Resources -->
                <div style="display: flex; flex-direction: column; gap: 20px;">
                    <!-- Action List Card -->
                    <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm);">
                        <div style="display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 20px;">
                            <h3 style="font-size: 1.05rem; font-weight: 800; color: #0c3547; margin: 0;">Action list</h3>
                            <span id="action-list-progress-badge" style="font-size: 0.75rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 4px 10px; border-radius: 999px; border: 1px solid rgba(2, 132, 199, 0.2);">2 of 6 Completed</span>
                        </div>

                        <!-- Group 1: Get started with WhatsApp & Omnichannel -->
                        <div style="margin-bottom: 24px;">
                            <div style="display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 0.92rem; color: #0c3547; margin-bottom: 12px;">
                                <span style="font-size: 1.1rem;">💬</span>
                                <span>Get started with WhatsApp & Omnichannel</span>
                            </div>

                            <div style="display: flex; flex-direction: column; gap: 10px;">
                                <!-- Item 1 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" checked onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Connect Facebook Business Manager account</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Link FBM for ad attribution and customer engagement sync.</div>
                                        </div>
                                    </label>
                                    <button onclick="showActionVideo('Connect Business Manager')" style="background: #fff; border: 1px solid var(--border); padding: 6px 14px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; color: #0c3547; cursor: pointer; white-space: nowrap;">Watch Video</button>
                                </div>

                                <!-- Item 2 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" checked onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Connect phone number</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Verify and link your business telephony SIP/WebRTC endpoint (+1 555 019-2834).</div>
                                        </div>
                                    </label>
                                    <button onclick="showActionVideo('Connect Phone Number')" style="background: #fff; border: 1px solid var(--border); padding: 6px 14px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; color: #0c3547; cursor: pointer; white-space: nowrap;">Watch Video</button>
                                </div>

                                <!-- Item 3 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #fff;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Create message templates</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Save time on recurring vehicle service reminders, recall alerts, and appointments.</div>
                                        </div>
                                    </label>
                                    <button onclick="showActionVideo('Create Message Templates')" style="background: #fff; border: 1px solid var(--border); padding: 6px 14px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; color: #0c3547; cursor: pointer; white-space: nowrap;">Watch Video</button>
                                </div>
                            </div>
                        </div>

                        <!-- Group 2: Get started with Autonomous Calls -->
                        <div>
                            <div style="display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 0.92rem; color: #0c3547; margin-bottom: 12px;">
                                <span style="font-size: 1.1rem;">📞</span>
                                <span>Get started with Autonomous Calls</span>
                            </div>

                            <div style="display: flex; flex-direction: column; gap: 10px;">
                                <!-- Item 4 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #fff;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Initiate incoming call on business number</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Route incoming customer calls to your Callbird Governed Voice Agent.</div>
                                        </div>
                                    </label>
                                    <button onclick="openTestCallModal()" style="background: #0284c7; color: #fff; border: none; padding: 6px 16px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; white-space: nowrap;">Start</button>
                                </div>

                                <!-- Item 5 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #fff;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Invite teammates & set role-based access</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Keep data secure with zero-trust operator permissions and supervisor escalations.</div>
                                        </div>
                                    </label>
                                    <button onclick="showInviteModal()" style="background: #0c3547; color: #fff; border: none; padding: 6px 16px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; white-space: nowrap;">Start</button>
                                </div>

                                <!-- Item 6 -->
                                <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 14px; border: 1px solid var(--border); border-radius: 8px; background: #fff;">
                                    <label style="display: flex; align-items: flex-start; gap: 10px; cursor: pointer; flex: 1;">
                                        <input type="checkbox" onchange="toggleActionItem(this)" style="margin-top: 3px; accent-color: #0284c7; cursor: pointer;" />
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.86rem; color: #0c3547;">Define call routing & AST policy rules</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Enforce strict $250 authorization ceiling, refund limits, and round-robin dispatch.</div>
                                        </div>
                                    </label>
                                    <button onclick="navToGuardrails()" style="background: #0284c7; color: #fff; border: none; padding: 6px 16px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; white-space: nowrap;">Start</button>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Video Resources Card -->
                    <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 20px 24px; box-shadow: var(--shadow-sm);">
                        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px;">
                            <h3 style="font-size: 0.95rem; font-weight: 800; color: #0c3547; margin: 0;">Video Resources</h3>
                            <a href="#resources" onclick="showToast('Loading full documentation catalog...')" style="font-size: 0.78rem; font-weight: 700; color: #0284c7; text-decoration: none;">View all</a>
                        </div>
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px;">
                            <div onclick="showActionVideo('Setting up Autonomous Voice AI')" style="border: 1px solid var(--border); border-radius: 8px; padding: 14px; background: #f8fafc; cursor: pointer; transition: all 0.2s;" onmouseover="this.style.borderColor='#0284c7'" onmouseout="this.style.borderColor='var(--border)'">
                                <div style="font-size: 1.4rem; margin-bottom: 6px;">📹</div>
                                <div style="font-weight: 700; font-size: 0.82rem; color: #0c3547;">Setting up Autonomous Voice AI</div>
                                <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 2px;">3 min walkthrough · Sarvam & ElevenLabs</div>
                            </div>
                            <div onclick="showActionVideo('Connecting SIP & CRM Telephony')" style="border: 1px solid var(--border); border-radius: 8px; padding: 14px; background: #f8fafc; cursor: pointer; transition: all 0.2s;" onmouseover="this.style.borderColor='#0284c7'" onmouseout="this.style.borderColor='var(--border)'">
                                <div style="font-size: 1.4rem; margin-bottom: 6px;">🌐</div>
                                <div style="font-weight: 700; font-size: 0.82rem; color: #0c3547;">Connecting SIP & CRM Telephony</div>
                                <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 2px;">4 min walkthrough · ZIWO & Webhooks</div>
                            </div>
                            <div onclick="showActionVideo('Zero-Trust AST Guardrails')" style="border: 1px solid var(--border); border-radius: 8px; padding: 14px; background: #f8fafc; cursor: pointer; transition: all 0.2s;" onmouseover="this.style.borderColor='#0284c7'" onmouseout="this.style.borderColor='var(--border)'">
                                <div style="font-size: 1.4rem; margin-bottom: 6px;">🛡️</div>
                                <div style="font-weight: 700; font-size: 0.82rem; color: #0c3547;">Zero-Trust AST Guardrails</div>
                                <div style="font-size: 0.72rem; color: var(--text-muted); margin-top: 2px;">2 min walkthrough · $250 Bound Rule</div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Right: Help & Support, G2 Review, Latest Updates -->
                <div style="display: flex; flex-direction: column; gap: 20px;">
                    <!-- Help & Support -->
                    <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 22px; box-shadow: var(--shadow-sm);">
                        <h4 style="font-size: 0.95rem; font-weight: 800; color: #0c3547; margin: 0 0 6px 0;">Help & Support</h4>
                        <p style="font-size: 0.78rem; color: var(--text-muted); margin: 0 0 16px 0;">Get a technical walkthrough with our team.</p>
                        <button onclick="openTestCallModal()" style="width: 100%; background: #0c3547; color: #fff; border: none; padding: 10px 14px; border-radius: 8px; font-size: 0.82rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px; margin-bottom: 12px; box-shadow: var(--shadow-sm);">
                            <span>💬</span>
                            <span>Live chat / Simulator</span>
                        </button>
                        <a href="/docs" target="_blank" style="display: block; text-align: center; font-size: 0.78rem; color: #0284c7; font-weight: 700; text-decoration: none;">View all articles →</a>
                    </div>

                    <!-- G2 Rating Callout -->
                    <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 22px; box-shadow: var(--shadow-sm);">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                            <span style="font-weight: 800; color: #ea580c; font-size: 1rem;">★</span>
                            <span style="font-weight: 800; font-size: 0.9rem; color: #0c3547;">Enjoying Callbird so far?</span>
                        </div>
                        <p style="font-size: 0.78rem; color: var(--text-muted); margin: 0 0 14px 0;">Let us know how your autonomous agent deployment is performing.</p>
                        <button onclick="showToast('Thank you for your feedback! ⭐⭐⭐⭐⭐')" style="width: 100%; background: #fff; border: 1px solid var(--border); color: #0c3547; padding: 8px 14px; border-radius: 8px; font-size: 0.78rem; font-weight: 700; cursor: pointer;">
                            ☆ Rate Us
                        </button>
                    </div>

                    <!-- Latest Updates -->
                    <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 22px; box-shadow: var(--shadow-sm);">
                        <h4 style="font-size: 0.95rem; font-weight: 800; color: #0c3547; margin: 0 0 16px 0;">Latest updates</h4>
                        
                        <div style="display: flex; flex-direction: column; gap: 14px;">
                            <div style="border-bottom: 1px solid var(--border); padding-bottom: 12px;">
                                <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
                                    <span style="font-size: 0.65rem; font-weight: 800; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 1px 6px; border-radius: 4px;">New</span>
                                    <span style="font-size: 0.8rem; font-weight: 700; color: #0c3547;">14 Production Voices Active</span>
                                </div>
                                <p style="font-size: 0.74rem; color: var(--text-muted); margin: 0; line-height: 1.4;">
                                    Sarvam Bulbul v3, ElevenLabs Turbo, and Cartesia Sonic stream with sub-180ms latency.
                                </p>
                            </div>

                            <div>
                                <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
                                    <span style="font-size: 0.65rem; font-weight: 800; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 1px 6px; border-radius: 4px;">New</span>
                                    <span style="font-size: 0.8rem; font-weight: 700; color: #0c3547;">Deterministic AST Guardrails</span>
                                </div>
                                <p style="font-size: 0.74rem; color: var(--text-muted); margin: 0; line-height: 1.4;">
                                    Zero-trust policy intercept halts refunds exceeding $250 and routes to operator approval desk.
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
'''

def generate_dashboard_pane_html():
    return '''
        <!-- ========================================== -->
        <!-- MODE 4: OPERATIONAL ANALYTICS DASHBOARD    -->
        <!-- (Inspired by MyOperator Metrics & Traffic) -->
        <!-- ========================================== -->
        <div class="studio-mode-pane" id="pane-dashboard" style="display: none;">
            <!-- Top KPI Cards: Departments & Resolution -->
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin-bottom: 20px;">
                <!-- Ring Gauge 1 -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; gap: 16px;">
                    <div style="position: relative; width: 68px; height: 68px; flex-shrink: 0;">
                        <svg viewBox="0 0 36 36" style="width: 100%; height: 100%; transform: rotate(-90deg);">
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#e2e8f0" stroke-width="3.5" />
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#0284c7" stroke-dasharray="98, 100" stroke-width="3.5" stroke-linecap="round" />
                        </svg>
                        <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.88rem; color: #0c3547;">98%</span>
                    </div>
                    <div>
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Aftersales Support</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #0c3547; margin: 2px 0;">412 Calls</div>
                        <div style="font-size: 0.72rem; color: #0284c7; font-weight: 600;">↑ 98.4% SLA Resolved</div>
                    </div>
                </div>

                <!-- Ring Gauge 2 -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; gap: 16px;">
                    <div style="position: relative; width: 68px; height: 68px; flex-shrink: 0;">
                        <svg viewBox="0 0 36 36" style="width: 100%; height: 100%; transform: rotate(-90deg);">
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#e2e8f0" stroke-width="3.5" />
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#0c3547" stroke-dasharray="85, 100" stroke-width="3.5" stroke-linecap="round" />
                        </svg>
                        <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.88rem; color: #0c3547;">85%</span>
                    </div>
                    <div>
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Automated Resolution</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #0c3547; margin: 2px 0;">Zero Wait</div>
                        <div style="font-size: 0.72rem; color: #0c3547; font-weight: 600;">Autonomous Handling</div>
                    </div>
                </div>

                <!-- Ring Gauge 3 -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; gap: 16px;">
                    <div style="position: relative; width: 68px; height: 68px; flex-shrink: 0;">
                        <svg viewBox="0 0 36 36" style="width: 100%; height: 100%; transform: rotate(-90deg);">
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#e2e8f0" stroke-width="3.5" />
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#0284c7" stroke-dasharray="100, 100" stroke-width="3.5" stroke-linecap="round" />
                        </svg>
                        <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.88rem; color: #0284c7;">100%</span>
                    </div>
                    <div>
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Policy Compliance</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #0c3547; margin: 2px 0;">0 Breaches</div>
                        <div style="font-size: 0.72rem; color: #0284c7; font-weight: 600;">Outside-Model AST</div>
                    </div>
                </div>

                <!-- Ring Gauge 4 -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 20px; box-shadow: var(--shadow-sm); display: flex; align-items: center; gap: 16px;">
                    <div style="position: relative; width: 68px; height: 68px; flex-shrink: 0;">
                        <svg viewBox="0 0 36 36" style="width: 100%; height: 100%; transform: rotate(-90deg);">
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#e2e8f0" stroke-width="3.5" />
                            <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" fill="none" stroke="#0c3547" stroke-dasharray="94, 100" stroke-width="3.5" stroke-linecap="round" />
                        </svg>
                        <span style="position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 0.82rem; color: #0c3547;">42ms</span>
                    </div>
                    <div>
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Voice Response</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #0c3547; margin: 2px 0;">&lt; 280ms</div>
                        <div style="font-size: 0.72rem; color: #0284c7; font-weight: 600;">8kHz Telephony μ-law</div>
                    </div>
                </div>
            </div>

            <!-- Middle Section: Call Traffic Chart (~68%) + Live Users/Agents (~32%) -->
            <div style="display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 20px; margin-bottom: 20px;">
                <!-- Traffic Chart Card -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm);">
                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px;">
                        <div>
                            <h3 style="font-size: 1.05rem; font-weight: 800; color: #0c3547; margin: 0;">Call Traffic Analytics</h3>
                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Inbound & Outbound volume across 24-hour cycle</div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px;">
                            <span style="display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #0284c7;"></span>
                            <span style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">Total Calls</span>
                        </div>
                    </div>

                    <!-- SVG Line Graph matching MyOperator Traffic HUD -->
                    <div style="position: relative; height: 220px; width: 100%;">
                        <svg viewBox="0 0 600 200" preserveAspectRatio="none" style="width: 100%; height: 100%;">
                            <!-- Grid lines -->
                            <line x1="40" y1="20" x2="590" y2="20" stroke="#f1f5f9" stroke-width="1" />
                            <line x1="40" y1="65" x2="590" y2="65" stroke="#f1f5f9" stroke-width="1" />
                            <line x1="40" y1="110" x2="590" y2="110" stroke="#f1f5f9" stroke-width="1" />
                            <line x1="40" y1="155" x2="590" y2="155" stroke="#e2e8f0" stroke-width="1" />

                            <!-- Y-axis labels -->
                            <text x="10" y="24" font-size="10" fill="#94a3b8" font-family="monospace">1.2k</text>
                            <text x="10" y="69" font-size="10" fill="#94a3b8" font-family="monospace">0.9k</text>
                            <text x="10" y="114" font-size="10" fill="#94a3b8" font-family="monospace">0.6k</text>
                            <text x="10" y="159" font-size="10" fill="#94a3b8" font-family="monospace">0.0</text>

                            <!-- Gradient fill area -->
                            <defs>
                                <linearGradient id="trafficGradient" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="0%" stop-color="#0284c7" stop-opacity="0.25" />
                                    <stop offset="100%" stop-color="#0284c7" stop-opacity="0.0" />
                                </linearGradient>
                            </defs>
                            <path d="M 40,155 L 40,140 Q 110,120 160,85 T 280,50 T 400,65 T 500,35 L 590,45 L 590,155 Z" fill="url(#trafficGradient)" />

                            <!-- Curve Line -->
                            <path d="M 40,140 Q 110,120 160,85 T 280,50 T 400,65 T 500,35 L 590,45" fill="none" stroke="#0284c7" stroke-width="3" stroke-linecap="round" />

                            <!-- Data Points -->
                            <circle cx="40" cy="140" r="4" fill="#0c3547" stroke="#fff" stroke-width="2" />
                            <circle cx="160" cy="85" r="4" fill="#0284c7" stroke="#fff" stroke-width="2" />
                            <circle cx="280" cy="50" r="4" fill="#0284c7" stroke="#fff" stroke-width="2" />
                            <circle cx="400" cy="65" r="4" fill="#0284c7" stroke="#fff" stroke-width="2" />
                            <circle cx="500" cy="35" r="5" fill="#0c3547" stroke="#fff" stroke-width="2" />
                            <circle cx="590" cy="45" r="4" fill="#0284c7" stroke="#fff" stroke-width="2" />
                        </svg>

                        <!-- X-axis Labels -->
                        <div style="display: flex; justify-content: space-between; margin-top: 8px; padding-left: 35px; font-size: 0.72rem; color: #94a3b8; font-family: monospace;">
                            <span>10:00 PM</span>
                            <span>12:00 AM</span>
                            <span>2:00 AM</span>
                            <span>4:00 AM</span>
                            <span>6:00 AM</span>
                            <span>8:00 AM</span>
                        </div>
                    </div>
                </div>

                <!-- Active Users & Agents Card -->
                <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm); display: flex; flex-direction: column;">
                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px;">
                        <h3 style="font-size: 1.05rem; font-weight: 800; color: #0c3547; margin: 0;">Users & AI Agents</h3>
                        <span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 8px; border-radius: 4px;">4 Active</span>
                    </div>

                    <div style="display: flex; flex-direction: column; gap: 12px; flex: 1;">
                        <!-- Agent 1 -->
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 32px; height: 32px; border-radius: 6px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1rem;">
                                    👩‍💼
                                </div>
                                <div>
                                    <div style="font-weight: 700; font-size: 0.84rem; color: #0c3547;">Priya (प्रिया) 🇮🇳</div>
                                    <div style="font-size: 0.72rem; color: var(--text-muted);">Customer Support · Sarvam v3</div>
                                </div>
                            </div>
                            <span style="font-size: 0.68rem; font-weight: 800; color: #0284c7; background: #e0f2fe; padding: 2px 6px; border-radius: 4px;">ONLINE</span>
                        </div>

                        <!-- Agent 2 -->
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 32px; height: 32px; border-radius: 6px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1rem;">
                                    👩‍💼
                                </div>
                                <div>
                                    <div style="font-weight: 700; font-size: 0.84rem; color: #0c3547;">Rachel 🇺🇸</div>
                                    <div style="font-size: 0.72rem; color: var(--text-muted);">Concierge & Scheduling · ElevenLabs</div>
                                </div>
                            </div>
                            <span style="font-size: 0.68rem; font-weight: 800; color: #0284c7; background: #e0f2fe; padding: 2px 6px; border-radius: 4px;">ONLINE</span>
                        </div>

                        <!-- Agent 3 -->
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 32px; height: 32px; border-radius: 6px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1rem;">
                                    👨‍💼
                                </div>
                                <div>
                                    <div style="font-weight: 700; font-size: 0.84rem; color: #0c3547;">Adam 🇺🇸</div>
                                    <div style="font-size: 0.72rem; color: var(--text-muted);">Warranty & Claims · $250 Bound</div>
                                </div>
                            </div>
                            <span style="font-size: 0.68rem; font-weight: 800; color: #0284c7; background: #e0f2fe; padding: 2px 6px; border-radius: 4px;">ACTIVE</span>
                        </div>

                        <!-- Supervisor Urjit -->
                        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #fff;">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <div style="width: 32px; height: 32px; border-radius: 6px; background: #0284c7; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 0.84rem; font-weight: 800;">
                                    UJ
                                </div>
                                <div>
                                    <div style="font-weight: 700; font-size: 0.84rem; color: #0c3547;">Urjit (Admin)</div>
                                    <div style="font-size: 0.72rem; color: var(--text-muted);">Operator Desk · Supervisor Authority</div>
                                </div>
                            </div>
                            <span style="font-size: 0.68rem; font-weight: 800; color: #0c3547; background: #f1f5f9; padding: 2px 6px; border-radius: 4px;">ADMIN</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Bottom Section: Regions & Omnichannel Dispatch -->
            <div style="background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 24px; box-shadow: var(--shadow-sm);">
                <h3 style="font-size: 1.05rem; font-weight: 800; color: #0c3547; margin: 0 0 16px 0;">Geographic Telephony Routing & Regions</h3>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px;">
                    <div style="padding: 14px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">North America (NA-EAST)</div>
                        <div style="font-size: 1.2rem; font-weight: 800; color: #0c3547; margin: 4px 0;">1,842 Calls</div>
                        <div style="font-size: 0.74rem; color: #0284c7; font-weight: 600;">45% of Total Traffic · Port 4210 OK</div>
                    </div>
                    <div style="padding: 14px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">India & APAC (MUMBAI-01)</div>
                        <div style="font-size: 1.2rem; font-weight: 800; color: #0c3547; margin: 4px 0;">1,432 Calls</div>
                        <div style="font-size: 0.74rem; color: #0284c7; font-weight: 600;">35% of Total Traffic · Sarvam Bulbul</div>
                    </div>
                    <div style="padding: 14px; border: 1px solid var(--border); border-radius: 8px; background: #f8fafc;">
                        <div style="font-size: 0.74rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase;">Europe & GCC (FRANKFURT / DUBAI)</div>
                        <div style="font-size: 1.2rem; font-weight: 800; color: #0c3547; margin: 4px 0;">820 Calls</div>
                        <div style="font-size: 0.74rem; color: #0284c7; font-weight: 600;">20% of Total Traffic · SIP Trunk 01</div>
                    </div>
                </div>
            </div>
        </div>
'''

def update_file(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update navigation items in sidebar to add Dashboard right below Home
    target_nav_home = '<a class="nav-item active" id="nav-home" onclick="navToHome(this)" title="Studio Workbench">'
    if target_nav_home in content and 'id="nav-dashboard"' not in content:
        replacement_nav = '''<a class="nav-item" id="nav-home" onclick="navToHome(this)" title="Home Action List & Onboarding">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>
                    <span>Home</span>
                </a>
                <a class="nav-item" id="nav-dashboard" onclick="navToDashboard(this)" title="Operational Telephony Analytics">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>
                    <span>Dashboard</span>
                </a>'''
        content = content.replace(target_nav_home, replacement_nav)
        print(f"Added Dashboard to sidebar nav in {filepath}")

    # 2. Add header mode tab switcher buttons
    target_header_tabs = '<button class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode(\'workbench\')">'
    if target_header_tabs in content and 'id="mode-tab-home"' not in content:
        replacement_header_tabs = '''<button class="mode-tab-btn" id="mode-tab-home" onclick="switchStudioMode('home')">
                    <span>🏠</span>
                    <span>Action List</span>
                </button>
                <button class="mode-tab-btn" id="mode-tab-dashboard" onclick="switchStudioMode('dashboard')">
                    <span>📊</span>
                    <span>Dashboard</span>
                </button>
                <button class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">'''
        content = content.replace(target_header_tabs, replacement_header_tabs)
        print(f"Added Home and Dashboard tabs to header in {filepath}")

    # 3. Add pane-home and pane-dashboard HTML right before pane-workbench
    target_pane = '<div class="studio-mode-pane active" id="pane-workbench">'
    if target_pane in content and 'id="pane-home"' not in content:
        home_pane_html = generate_home_pane_html()
        dashboard_pane_html = generate_dashboard_pane_html()
        content = content.replace(target_pane, home_pane_html + '\n' + dashboard_pane_html + '\n' + target_pane)
        print(f"Injected pane-home and pane-dashboard into {filepath}")

    # 4. Add JavaScript handlers: navToDashboard, toggleActionItem, showActionVideo, showInviteModal
    target_nav_code = 'function navToHome(el) {'
    if target_nav_code in content and 'function navToDashboard' not in content:
        replacement_nav_code = '''function navToHome(el) {
            switchStudioMode('home');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            if (el) el.classList.add('active');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        function navToDashboard(el) {
            switchStudioMode('dashboard');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            if (el) el.classList.add('active');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        function toggleActionItem(cb) {
            const label = cb.closest('div');
            if (cb.checked) {
                if (label) label.style.background = '#f8fafc';
                showToast('Action item completed! ✓');
            } else {
                if (label) label.style.background = '#fff';
            }
            updateActionCount();
        }

        function updateActionCount() {
            const total = document.querySelectorAll('#pane-home input[type="checkbox"]').length;
            const checked = document.querySelectorAll('#pane-home input[type="checkbox"]:checked').length;
            const badge = document.getElementById('action-list-progress-badge');
            if (badge) badge.textContent = `${checked} of ${total} Completed`;
        }

        function showActionVideo(title) {
            showToast(`Opening interactive video guide: "${title}" 📹`);
        }

        function showInviteModal() {
            const email = prompt("Enter teammate email address to invite to Callbird Operator Console:", "operator@acmecorp.com");
            if (email) {
                showToast(`Invitation sent to ${email} with Operator Desk credentials.`);
            }
        }
'''
        # Replace the original navToHome definition
        import re
        content = re.sub(r'function navToHome\(el\) \{[\s\S]*?window\.scrollTo\(.*?\}\);[\s\S]*?\}', replacement_nav_code, content, count=1)
        print(f"Updated navToHome and added navToDashboard handlers in {filepath}")

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Saved {filepath}")

files = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

for f in files:
    update_file(f)

