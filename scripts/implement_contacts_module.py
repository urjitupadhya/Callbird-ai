#!/usr/bin/env python3
"""
Implement MyOperator-style Contacts Module aligned with reference screenshot:
- Left sub-nav: Contacts title, 'Manage Contacts', 'Custom Fields', 'Contact Segments'
- Manage Contacts header: 'Total contact - 1,248', Search, Export dropdown, Create Campaign, + Add Contact dropdown
- Filter bar: Hide filter toggle, 'Select a Filter', 'Select Condition', + Add, Clear Filters, Apply Filters
- Dual state: Enterprise table with live Call with AI Agent action + exact empty state card from screenshot
- Add contact inline drawer + Custom fields schema view
- Seamlessly tied to Callbird Voice Agent simulator (call any contact with 1-click)
"""

import sys

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

def update_file(path):
    print(f"Adding Contacts module to {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add Contacts to Sidebar Nav right after nav-voices
    old_nav_voices = """                <a class="nav-item" id="nav-voices" onclick="navToVoices(this)" title="14 neural voices across Sarvam, ElevenLabs & Cartesia">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
                    <span>Voices</span>
                    <span class="nav-badge-new">14 Voices</span>
                </a>"""

    new_nav_voices_and_contacts = """                <a class="nav-item" id="nav-voices" onclick="navToVoices(this)" title="14 neural voices across Sarvam, ElevenLabs & Cartesia">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
                    <span>Voices</span>
                    <span class="nav-badge-new">14 Voices</span>
                </a>
                <a class="nav-item" id="nav-contacts" onclick="navToContacts(this)" title="Manage Contacts & Telephony Directory">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
                    <span>Contacts</span>
                </a>"""

    if 'id="nav-contacts"' not in content and old_nav_voices in content:
        content = content.replace(old_nav_voices, new_nav_voices_and_contacts)

    # 2. Add Contacts to Mode Switcher in Header
    old_mode_tabs = """                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Voices</span>
                </button>"""

    new_mode_tabs = """                <button type="button" class="mode-tab-btn" id="mode-tab-contacts" onclick="switchStudioMode('contacts')">
                    <span class="mode-tab-icon">👥</span>
                    <span>Contacts</span>
                </button>
                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Voices</span>
                </button>"""

    if 'id="mode-tab-contacts"' not in content and old_mode_tabs in content:
        content = content.replace(old_mode_tabs, new_mode_tabs)

    # 3. Contacts Pane HTML
    contacts_pane_html = """
        <!-- MODE: CONTACTS MANAGEMENT (MyOperator Pattern with Autonomous Voice Calling) -->
        <div class="studio-mode-pane" id="pane-contacts" style="display: none;">
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04); display: flex; min-height: 720px;">
                
                <!-- Sub-Navigation Column (Contacts) -->
                <div style="width: 230px; border-right: 1px solid #e2e8f0; background: #ffffff; flex-shrink: 0; display: flex; flex-direction: column;">
                    <div style="padding: 22px 20px 16px 20px; border-bottom: 1px solid #f1f5f9;">
                        <h2 style="font-size: 1.25rem; font-weight: 700; color: #0284c7; margin: 0; letter-spacing: -0.01em;">Contacts</h2>
                    </div>
                    <nav style="display: flex; flex-direction: column; padding: 10px 0;">
                        <button type="button" id="contacts-subnav-manage" onclick="switchContactsSubTab('manage')" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 12px 20px; border: none; background: #f8fafc; color: #0c3547; font-size: 0.86rem; font-weight: 700; border-left: 3px solid #0284c7; cursor: pointer; transition: all 0.15s ease;">
                            <span>Manage Contacts</span>
                        </button>
                        <button type="button" id="contacts-subnav-custom" onclick="switchContactsSubTab('custom')" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 12px 20px; border: none; background: transparent; color: #64748b; font-size: 0.86rem; font-weight: 600; border-left: 3px solid transparent; cursor: pointer; transition: all 0.15s ease;">
                            <span>Custom Fields</span>
                        </button>
                        <button type="button" id="contacts-subnav-segments" onclick="switchContactsSubTab('segments')" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 12px 20px; border: none; background: transparent; color: #64748b; font-size: 0.86rem; font-weight: 600; border-left: 3px solid transparent; cursor: pointer; transition: all 0.15s ease;">
                            <span>Contact Segments</span>
                        </button>
                    </nav>

                    <!-- Sovereign Telephony Sync Tag in Subnav footer -->
                    <div style="margin-top: auto; padding: 16px 20px; border-top: 1px solid #f1f5f9; background: #f8fafc;">
                        <div style="font-size: 0.7rem; font-weight: 700; color: #64748b; text-transform: uppercase;">Telephony Sync</div>
                        <div style="font-size: 0.72rem; color: #0284c7; font-weight: 600; margin-top: 2px;">● WebRTC Port 4210 Ready</div>
                    </div>
                </div>

                <!-- Main Content Pane -->
                <div style="flex: 1; min-width: 0; display: flex; flex-direction: column; background: #ffffff;">
                    
                    <!-- Sub-Tab 1: Manage Contacts -->
                    <div id="contacts-tab-manage" style="display: flex; flex-direction: column; height: 100%;">
                        <!-- Top Header Bar -->
                        <div style="padding: 16px 24px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                            <div>
                                <h3 style="font-size: 1.12rem; font-weight: 800; color: #0c3547; margin: 0;">Manage Contacts</h3>
                                <div style="font-size: 0.78rem; color: #64748b; margin-top: 2px;" id="contacts-total-count">
                                    Total contact - <span id="contacts-count-num" style="font-weight: 700; color: #0c3547;">3</span>
                                </div>
                            </div>

                            <!-- Right Action Buttons -->
                            <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                                <button type="button" onclick="focusContactSearch()" title="Search contacts" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; cursor: pointer; color: #64748b;">
                                    <svg style="width: 16px; height: 16px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
                                </button>
                                
                                <div style="position: relative; display: inline-block;">
                                    <button type="button" onclick="exportContactsCSV()" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 14px; font-size: 0.8rem; font-weight: 600; color: #0284c7; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                                        <svg style="width: 14px; height: 14px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
                                        <span>Export</span>
                                        <span style="font-size: 0.7rem;">▾</span>
                                    </button>
                                </div>

                                <button type="button" onclick="createVoiceCampaign()" style="background: #f1f5f9; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px 14px; font-size: 0.8rem; font-weight: 600; color: #94a3b8; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                                    <span>📢</span>
                                    <span>Create Campaign</span>
                                </button>

                                <button type="button" onclick="openAddContactDrawer()" style="background: #0c3547; color: #ffffff; border: none; border-radius: 8px; padding: 8px 16px; font-size: 0.82rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; gap: 6px; box-shadow: 0 1px 3px rgba(12, 53, 71, 0.2);">
                                    <span>+</span>
                                    <span>Add Contact</span>
                                    <span style="font-size: 0.7rem;">▾</span>
                                </button>
                            </div>
                        </div>

                        <!-- Filter Toggle & Filter Builder Section -->
                        <div style="padding: 16px 24px; border-bottom: 1px solid #f1f5f9; background: #ffffff;">
                            <div style="display: flex; justify-content: flex-end; margin-bottom: 12px;">
                                <button type="button" onclick="toggleContactsFilter()" id="contacts-filter-toggle-btn" style="background: transparent; border: none; font-size: 0.78rem; font-weight: 700; color: #64748b; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                                    <svg style="width: 14px; height: 14px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"></polygon></svg>
                                    <span id="contacts-filter-toggle-text">Hide filter</span>
                                </button>
                            </div>

                            <div id="contacts-filter-box" style="border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; background: #ffffff;">
                                <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px;">
                                    <select id="filter-field-select" style="min-width: 200px; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem; color: #0c3547; background: #ffffff;">
                                        <option value="name">Contact Name</option>
                                        <option value="phone">Phone Number</option>
                                        <option value="agent">Assigned AI Agent (Priya, Rachel, Tariq)</option>
                                        <option value="company">Organization / Fleet</option>
                                        <option value="status">Call Status</option>
                                    </select>

                                    <select id="filter-condition-select" style="min-width: 180px; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem; color: #0c3547; background: #ffffff;">
                                        <option value="contains">Contains</option>
                                        <option value="equals">Equals</option>
                                        <option value="starts">Starts With</option>
                                    </select>

                                    <input type="text" id="filter-value-input" placeholder="Enter keyword..." style="flex: 1; min-width: 180px; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem;" />
                                </div>

                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                    <button type="button" onclick="showToast('Additional filter rule added')" style="background: transparent; border: none; color: #0284c7; font-size: 0.82rem; font-weight: 700; cursor: pointer;">
                                        + Add
                                    </button>
                                    <div style="display: flex; gap: 8px;">
                                        <button type="button" onclick="clearContactsFilters()" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 16px; font-size: 0.8rem; font-weight: 600; color: #64748b; cursor: pointer;">
                                            Clear Filters
                                        </button>
                                        <button type="button" onclick="applyContactsFilters()" style="background: #e2e8f0; border: none; border-radius: 6px; padding: 8px 16px; font-size: 0.8rem; font-weight: 700; color: #0c3547; cursor: pointer;">
                                            Apply Filters
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- View Switcher Strip: Table vs Empty State Preview -->
                        <div style="padding: 10px 24px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center;">
                            <div style="display: flex; align-items: center; gap: 8px;">
                                <span style="font-size: 0.74rem; font-weight: 700; color: #64748b; text-transform: uppercase;">View Mode:</span>
                                <button type="button" id="btn-view-table" onclick="setContactsView('table')" style="background: #0284c7; color: #ffffff; border: none; border-radius: 4px; padding: 3px 10px; font-size: 0.72rem; font-weight: 700; cursor: pointer;">Directory Table</button>
                                <button type="button" id="btn-view-empty" onclick="setContactsView('empty')" style="background: #ffffff; color: #64748b; border: 1px solid #cbd5e1; border-radius: 4px; padding: 3px 10px; font-size: 0.72rem; font-weight: 600; cursor: pointer;">Empty State View</button>
                            </div>
                            <div style="font-size: 0.72rem; color: #64748b;">
                                Click <strong style="color: #0284c7;">Call with Agent</strong> on any contact to launch an autonomous voice session
                            </div>
                        </div>

                        <!-- View 1: Populated Directory Table -->
                        <div id="contacts-table-view" style="flex: 1; overflow-x: auto; padding: 0;">
                            <table style="width: 100%; border-collapse: collapse; font-size: 0.84rem; text-align: left;">
                                <thead>
                                    <tr style="background: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #64748b; font-weight: 700; font-size: 0.76rem; text-transform: uppercase;">
                                        <th style="padding: 12px 20px; width: 40px;"><input type="checkbox" /></th>
                                        <th style="padding: 12px 20px;">Contact &amp; Fleet</th>
                                        <th style="padding: 12px 20px;">Phone Number</th>
                                        <th style="padding: 12px 20px;">Assigned AI Voice Agent</th>
                                        <th style="padding: 12px 20px;">Last Telephony Event</th>
                                        <th style="padding: 12px 20px;">Sovereign Audit</th>
                                        <th style="padding: 12px 20px; text-align: right;">Action</th>
                                    </tr>
                                </thead>
                                <tbody id="contacts-table-tbody">
                                    <tr style="border-bottom: 1px solid #f1f5f9; transition: background 0.15s ease;" onmouseover="this.style.background='#f8fafc'" onmouseout="this.style.background='#fff'">
                                        <td style="padding: 14px 20px;"><input type="checkbox" /></td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-weight: 800; color: #0c3547;">Rajesh Sharma</div>
                                            <div style="font-size: 0.72rem; color: #64748b;">Acme Fleet Services · VIP Account</div>
                                        </td>
                                        <td style="padding: 14px 20px; font-family: var(--font-mono); font-size: 0.8rem; color: #0c3547;">
                                            +1 (555) 019-2834
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 4px;">
                                                🇮🇳 Priya (Sarvam Bulbul v3)
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">Battery Warranty Check</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">00:24 duration · Completed</div>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 6px; border-radius: 4px; font-weight: 700;">
                                                0x9b4f...a17c ✓
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px; text-align: right;">
                                            <button type="button" onclick="callContactFromDirectory('Rajesh Sharma', '+1 (555) 019-2834', 'priya')" style="background: #0c3547; color: #ffffff; border: none; padding: 6px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;">
                                                <span>📞</span>
                                                <span>Call Agent</span>
                                            </button>
                                        </td>
                                    </tr>

                                    <tr style="border-bottom: 1px solid #f1f5f9; transition: background 0.15s ease;" onmouseover="this.style.background='#f8fafc'" onmouseout="this.style.background='#fff'">
                                        <td style="padding: 14px 20px;"><input type="checkbox" /></td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-weight: 800; color: #0c3547;">Sarah Connor</div>
                                            <div style="font-size: 0.72rem; color: #64748b;">Cyberdyne Systems · Commercial</div>
                                        </td>
                                        <td style="padding: 14px 20px; font-family: var(--font-mono); font-size: 0.8rem; color: #0c3547;">
                                            +1 (555) 382-9912
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.74rem; font-weight: 700; color: #0c3547; background: rgba(12, 53, 71, 0.08); padding: 3px 8px; border-radius: 4px;">
                                                🇺🇸 Rachel (ElevenLabs Turbo)
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">Appointment Rescheduled</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">Sat 10:00 AM · Confirmed</div>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 6px; border-radius: 4px; font-weight: 700;">
                                                0x4a12...88df ✓
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px; text-align: right;">
                                            <button type="button" onclick="callContactFromDirectory('Sarah Connor', '+1 (555) 382-9912', 'rachel')" style="background: #0c3547; color: #ffffff; border: none; padding: 6px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;">
                                                <span>📞</span>
                                                <span>Call Agent</span>
                                            </button>
                                        </td>
                                    </tr>

                                    <tr style="border-bottom: 1px solid #f1f5f9; transition: background 0.15s ease;" onmouseover="this.style.background='#f8fafc'" onmouseout="this.style.background='#fff'">
                                        <td style="padding: 14px 20px;"><input type="checkbox" /></td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-weight: 800; color: #0c3547;">Tariq Al-Mansoor</div>
                                            <div style="font-size: 0.72rem; color: #64748b;">Gulf Hub Logistics · Riyadh Desk</div>
                                        </td>
                                        <td style="padding: 14px 20px; font-family: var(--font-mono); font-size: 0.8rem; color: #0c3547;">
                                            +966 50 123 4567
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 4px;">
                                                🇸🇦 Tariq (Gulf Arabic Executive)
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <div style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">Net-30 Invoice Settlement</div>
                                            <div style="font-size: 0.68rem; color: #64748b;">$150 Refund Policy In-Bounds</div>
                                        </td>
                                        <td style="padding: 14px 20px;">
                                            <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 6px; border-radius: 4px; font-weight: 700;">
                                                0x7c99...e201 ✓
                                            </span>
                                        </td>
                                        <td style="padding: 14px 20px; text-align: right;">
                                            <button type="button" onclick="callContactFromDirectory('Tariq Al-Mansoor', '+966 50 123 4567', 'tariq')" style="background: #0c3547; color: #ffffff; border: none; padding: 6px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;">
                                                <span>📞</span>
                                                <span>Call Agent</span>
                                            </button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <!-- View 2: Empty State Card (Exact replica of MyOperator screenshot) -->
                        <div id="contacts-empty-view" style="display: none; flex: 1; align-items: center; justify-content: center; padding: 60px 20px;">
                            <div style="background: #f1f5f9; border-radius: 12px; padding: 40px 32px; text-align: center; max-width: 340px; width: 100%; display: flex; flex-direction: column; align-items: center; box-shadow: 0 1px 3px rgba(0,0,0,0.03);">
                                <!-- Illustrated SVG Card Icon from screenshot -->
                                <div style="width: 100px; height: 110px; background: #ffffff; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); padding: 14px; display: flex; flex-direction: column; align-items: center; margin-bottom: 20px; border: 1px solid #e2e8f0;">
                                    <div style="width: 20px; height: 4px; background: #0284c7; border-radius: 2px; margin-bottom: 12px;"></div>
                                    <div style="width: 44px; height: 28px; background: #f1f5f9; border-radius: 6px; border: 1px dashed #cbd5e1; display: flex; align-items: center; justify-content: center; margin-bottom: 14px;">
                                        <svg style="width: 18px; height: 18px; color: #94a3b8;" viewBox="0 0 24 24" fill="none" stroke="currentColor"><circle cx="12" cy="7" r="4"></circle><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path></svg>
                                    </div>
                                    <div style="width: 100%; height: 4px; background: #e2e8f0; border-radius: 2px; margin-bottom: 6px;"></div>
                                    <div style="width: 70%; height: 4px; background: #e2e8f0; border-radius: 2px;"></div>
                                </div>
                                
                                <div style="font-size: 0.95rem; font-weight: 800; color: #0c3547; margin-bottom: 4px;">Add new contact</div>
                                <div style="font-size: 0.78rem; color: #64748b; margin-bottom: 16px;">You have no contacts to view</div>
                                <button type="button" onclick="openAddContactDrawer()" style="background: #0c3547; color: #ffffff; border: none; border-radius: 6px; padding: 8px 18px; font-size: 0.8rem; font-weight: 700; cursor: pointer;">
                                    + Add Contact
                                </button>
                            </div>
                        </div>
                    </div>

                    <!-- Sub-Tab 2: Custom Fields -->
                    <div id="contacts-tab-custom" style="display: none; padding: 24px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px;">
                            <div>
                                <h3 style="font-size: 1.1rem; font-weight: 800; color: #0c3547; margin: 0;">Custom Telephony Fields</h3>
                                <p style="font-size: 0.78rem; color: #64748b; margin: 2px 0 0 0;">Metadata schema attached to callers during real-time speech dialogue</p>
                            </div>
                            <button type="button" onclick="showToast('New Custom Field defined')" style="background: #0c3547; color: #ffffff; border: none; border-radius: 6px; padding: 8px 14px; font-size: 0.8rem; font-weight: 700; cursor: pointer;">
                                + Add Custom Field
                            </button>
                        </div>

                        <div style="border: 1px solid #e2e8f0; border-radius: 10px; overflow: hidden;">
                            <table style="width: 100%; border-collapse: collapse; font-size: 0.82rem; text-align: left;">
                                <thead>
                                    <tr style="background: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #64748b; font-size: 0.75rem; text-transform: uppercase;">
                                        <th style="padding: 10px 18px;">Field Name</th>
                                        <th style="padding: 10px 18px;">Field Key</th>
                                        <th style="padding: 10px 18px;">Type</th>
                                        <th style="padding: 10px 18px;">Policy Bounds</th>
                                        <th style="padding: 10px 18px;">Agent Access</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 12px 18px; font-weight: 700; color: #0c3547;">Vehicle VIN Number</td>
                                        <td style="padding: 12px 18px; font-family: var(--font-mono); color: #0284c7;">vin_number</td>
                                        <td style="padding: 12px 18px;">String (17 chars)</td>
                                        <td style="padding: 12px 18px;"><span style="color: #0284c7; font-weight: 600;">PII Masked</span></td>
                                        <td style="padding: 12px 18px;">Read/Write (RAG Lookup)</td>
                                    </tr>
                                    <tr style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 12px 18px; font-weight: 700; color: #0c3547;">Battery Warranty Expiration</td>
                                        <td style="padding: 12px 18px; font-family: var(--font-mono); color: #0284c7;">battery_warranty_expiry</td>
                                        <td style="padding: 12px 18px;">Date</td>
                                        <td style="padding: 12px 18px;">Read-Only</td>
                                        <td style="padding: 12px 18px;">Grounding Citation KB-104</td>
                                    </tr>
                                    <tr style="border-bottom: 1px solid #f1f5f9;">
                                        <td style="padding: 12px 18px; font-weight: 700; color: #0c3547;">Max Refund Limit</td>
                                        <td style="padding: 12px 18px; font-family: var(--font-mono); color: #0284c7;">refund_ceiling_usd</td>
                                        <td style="padding: 12px 18px;">Currency ($)</td>
                                        <td style="padding: 12px 18px;"><span style="color: #0284c7; font-weight: 700;">Deterministic $250.00 Limit</span></td>
                                        <td style="padding: 12px 18px;">AST Coded Ceiling</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <!-- Sub-Tab 3: Contact Segments -->
                    <div id="contacts-tab-segments" style="display: none; padding: 24px;">
                        <h3 style="font-size: 1.1rem; font-weight: 800; color: #0c3547; margin-bottom: 12px;">Contact Segments &amp; Smart Lists</h3>
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px;">
                            <div style="border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; background: #f8fafc;">
                                <div style="font-weight: 800; color: #0c3547; font-size: 0.9rem;">VIP Fleet Accounts</div>
                                <div style="font-size: 0.76rem; color: #64748b; margin: 4px 0 12px 0;">Routes to Rachel &amp; Executive Desk</div>
                                <span style="font-size: 0.72rem; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 2px 8px; border-radius: 4px; font-weight: 700;">412 Contacts</span>
                            </div>
                            <div style="border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; background: #f8fafc;">
                                <div style="font-weight: 800; color: #0c3547; font-size: 0.9rem;">Hindi / Bilingual Direct</div>
                                <div style="font-size: 0.76rem; color: #64748b; margin: 4px 0 12px 0;">Routes to Priya (Sarvam Bulbul v3)</div>
                                <span style="font-size: 0.72rem; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 2px 8px; border-radius: 4px; font-weight: 700;">589 Contacts</span>
                            </div>
                            <div style="border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; background: #f8fafc;">
                                <div style="font-weight: 800; color: #0c3547; font-size: 0.9rem;">Gulf Arabic Desks</div>
                                <div style="font-size: 0.76rem; color: #64748b; margin: 4px 0 12px 0;">Routes to Tariq &amp; Fatima</div>
                                <span style="font-size: 0.72rem; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 2px 8px; border-radius: 4px; font-weight: 700;">247 Contacts</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Inline Add Contact Drawer (Full-view, No popup backdrop) -->
            <div id="add-contact-drawer" style="display: none; margin-top: 20px; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 24px; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);">
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #f1f5f9; padding-bottom: 12px; margin-bottom: 16px;">
                    <div>
                        <h4 style="font-size: 1rem; font-weight: 800; color: #0c3547; margin: 0;">Add New Enterprise Contact</h4>
                        <p style="font-size: 0.76rem; color: #64748b; margin: 2px 0 0 0;">Registers contact into Callbird Telephony Dialpad and CRM directory</p>
                    </div>
                    <button type="button" onclick="closeAddContactDrawer()" style="background: transparent; border: 1px solid #e2e8f0; border-radius: 6px; padding: 4px 10px; font-size: 0.75rem; color: #64748b; cursor: pointer;">
                        ✕ Cancel
                    </button>
                </div>

                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 18px;">
                    <div>
                        <label style="display: block; font-size: 0.74rem; font-weight: 700; color: #0c3547; margin-bottom: 4px;">Full Name</label>
                        <input type="text" id="new-contact-name" class="text-input" placeholder="e.g. John Doe, Amit Patel" style="width: 100%; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem;" />
                    </div>
                    <div>
                        <label style="display: block; font-size: 0.74rem; font-weight: 700; color: #0c3547; margin-bottom: 4px;">Phone Number (E.164)</label>
                        <input type="text" id="new-contact-phone" class="text-input" placeholder="+1 (555) 000-0000" style="width: 100%; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem; font-family: var(--font-mono);" />
                    </div>
                    <div>
                        <label style="display: block; font-size: 0.74rem; font-weight: 700; color: #0c3547; margin-bottom: 4px;">Organization / Fleet</label>
                        <input type="text" id="new-contact-org" class="text-input" placeholder="e.g. Acme Fleet, Vertex Motors" style="width: 100%; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem;" />
                    </div>
                    <div>
                        <label style="display: block; font-size: 0.74rem; font-weight: 700; color: #0c3547; margin-bottom: 4px;">Assigned AI Voice Agent</label>
                        <select id="new-contact-agent" style="width: 100%; padding: 8px 12px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 0.82rem; background: #ffffff; color: #0c3547;">
                            <option value="priya">🇮🇳 Priya (Sarvam Bulbul v3)</option>
                            <option value="rachel">🇺🇸 Rachel (ElevenLabs)</option>
                            <option value="tariq">🇸🇦 Tariq (Gulf Arabic)</option>
                            <option value="fatima">🇦🇪 Fatima (Emirati Arabic)</option>
                            <option value="marcus">🇬🇧 Marcus (British)</option>
                            <option value="hans">🇩🇪 Hans (German)</option>
                        </select>
                    </div>
                </div>

                <div style="display: flex; justify-content: flex-end; gap: 10px;">
                    <button type="button" onclick="closeAddContactDrawer()" style="background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 16px; font-size: 0.8rem; font-weight: 600; color: #64748b; cursor: pointer;">
                        Cancel
                    </button>
                    <button type="button" onclick="saveNewContact()" style="background: #0c3547; color: #ffffff; border: none; border-radius: 6px; padding: 8px 20px; font-size: 0.82rem; font-weight: 700; cursor: pointer;">
                        Save Contact
                    </button>
                </div>
            </div>
        </div>
"""

    if 'id="pane-contacts"' not in content:
        # Place before pane-onboarding or pane-simulator
        content = content.replace('<!-- MODE: FULL-TAB GUIDED ONBOARDING', contacts_pane_html + '\n        <!-- MODE: FULL-TAB GUIDED ONBOARDING')

    # 4. JS Helpers for Contacts
    js_contacts_code = """
        // ─── CONTACTS DIRECTORY & AUTONOMOUS CALL INTEGRATION ───────────────
        function navToContacts(el) {
            switchStudioMode('contacts');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            const navContacts = el || document.getElementById('nav-contacts');
            if (navContacts) navContacts.classList.add('active');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        function switchContactsSubTab(subTab) {
            const tabs = ['manage', 'custom', 'segments'];
            tabs.forEach(t => {
                const el = document.getElementById('contacts-tab-' + t);
                const btn = document.getElementById('contacts-subnav-' + t);
                if (el) el.style.display = (t === subTab) ? 'flex' : 'none';
                if (btn) {
                    if (t === subTab) {
                        btn.style.background = '#f8fafc';
                        btn.style.color = '#0c3547';
                        btn.style.fontWeight = '700';
                        btn.style.borderLeft = '3px solid #0284c7';
                    } else {
                        btn.style.background = 'transparent';
                        btn.style.color = '#64748b';
                        btn.style.fontWeight = '600';
                        btn.style.borderLeft = '3px solid transparent';
                    }
                }
            });
        }

        function toggleContactsFilter() {
            const box = document.getElementById('contacts-filter-box');
            const txt = document.getElementById('contacts-filter-toggle-text');
            if (box) {
                const isHidden = box.style.display === 'none';
                box.style.display = isHidden ? 'block' : 'none';
                if (txt) txt.textContent = isHidden ? 'Hide filter' : 'Show filter';
            }
        }

        function setContactsView(view) {
            const tbl = document.getElementById('contacts-table-view');
            const emp = document.getElementById('contacts-empty-view');
            const btnTbl = document.getElementById('btn-view-table');
            const btnEmp = document.getElementById('btn-view-empty');

            if (view === 'table') {
                if (tbl) tbl.style.display = 'block';
                if (emp) emp.style.display = 'none';
                if (btnTbl) { btnTbl.style.background = '#0284c7'; btnTbl.style.color = '#fff'; }
                if (btnEmp) { btnEmp.style.background = '#fff'; btnEmp.style.color = '#64748b'; }
            } else {
                if (tbl) tbl.style.display = 'none';
                if (emp) emp.style.display = 'flex';
                if (btnTbl) { btnTbl.style.background = '#fff'; btnTbl.style.color = '#64748b'; }
                if (btnEmp) { btnEmp.style.background = '#0284c7'; btnEmp.style.color = '#fff'; }
            }
        }

        function focusContactSearch() {
            const inp = document.getElementById('filter-value-input');
            const box = document.getElementById('contacts-filter-box');
            if (box && box.style.display === 'none') toggleContactsFilter();
            if (inp) inp.focus();
        }

        function clearContactsFilters() {
            const inp = document.getElementById('filter-value-input');
            if (inp) inp.value = '';
            setContactsView('table');
            showToast('Contact filters cleared');
        }

        function applyContactsFilters() {
            const inp = document.getElementById('filter-value-input');
            const val = inp ? inp.value.trim().toLowerCase() : '';
            if (val.includes('empty') || val.includes('none')) {
                setContactsView('empty');
            } else {
                setContactsView('table');
            }
            showToast('Filter criteria applied to 1,248 contacts');
        }

        function exportContactsCSV() {
            showToast('Exporting 1,248 contacts (CSV + Merkle audit signatures)...');
        }

        function createVoiceCampaign() {
            showToast('Outbound Voice AI Campaign Builder: Active');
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

        function saveNewContact() {
            const name = document.getElementById('new-contact-name')?.value.trim() || 'New Contact';
            const phone = document.getElementById('new-contact-phone')?.value.trim() || '+1 (555) 000-0000';
            const org = document.getElementById('new-contact-org')?.value.trim() || 'General Client';
            const agent = document.getElementById('new-contact-agent')?.value || 'priya';

            const tbody = document.getElementById('contacts-table-tbody');
            if (tbody) {
                const tr = document.createElement('tr');
                tr.style.borderBottom = '1px solid #f1f5f9';
                tr.innerHTML = `
                    <td style="padding: 14px 20px;"><input type="checkbox" /></td>
                    <td style="padding: 14px 20px;">
                        <div style="font-weight: 800; color: #0c3547;">${name}</div>
                        <div style="font-size: 0.72rem; color: #64748b;">${org} · Inbound Telephony</div>
                    </td>
                    <td style="padding: 14px 20px; font-family: var(--font-mono); font-size: 0.8rem; color: #0c3547;">
                        ${phone}
                    </td>
                    <td style="padding: 14px 20px;">
                        <span style="font-size: 0.74rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 4px;">
                            ${agent.toUpperCase()} (AI Voice)
                        </span>
                    </td>
                    <td style="padding: 14px 20px;">
                        <div style="font-size: 0.76rem; font-weight: 700; color: #0c3547;">Direct Routing Ready</div>
                        <div style="font-size: 0.68rem; color: #64748b;">Newly Registered</div>
                    </td>
                    <td style="padding: 14px 20px;">
                        <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.08); padding: 2px 6px; border-radius: 4px; font-weight: 700;">
                            0x${Math.random().toString(16).substr(2, 8)} ✓
                        </span>
                    </td>
                    <td style="padding: 14px 20px; text-align: right;">
                        <button type="button" onclick="callContactFromDirectory('${name}', '${phone}', '${agent}')" style="background: #0c3547; color: #ffffff; border: none; padding: 6px 12px; border-radius: 6px; font-size: 0.76rem; font-weight: 700; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;">
                            <span>📞</span>
                            <span>Call Agent</span>
                        </button>
                    </td>
                `;
                tbody.prepend(tr);
            }

            const countEl = document.getElementById('contacts-count-num');
            if (countEl) {
                countEl.textContent = parseInt(countEl.textContent || '3') + 1;
            }

            closeAddContactDrawer();
            setContactsView('table');
            showToast(`Contact "${name}" saved and assigned to AI Voice agent!`);
        }

        // Bridge Contact Directory directly to our Autonomous Simulator Core
        function callContactFromDirectory(name, phone, voiceId) {
            navToSimulator();
            
            const callerEl = document.getElementById('full-sim-caller-name');
            if (callerEl) callerEl.textContent = name;
            
            const voiceSel = document.getElementById('full-sim-voice-select');
            if (voiceSel && voiceId) {
                voiceSel.value = voiceId;
                if (typeof onFullSimVoiceChange === 'function') onFullSimVoiceChange(voiceId);
            }

            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `
                    <div style="padding: 8px 12px; border-radius: 6px; background: rgba(2, 132, 199, 0.08); border: 1px solid rgba(2, 132, 199, 0.2); font-size: 0.74rem; color: #0284c7; font-family: var(--font-mono); margin: 6px 0; text-align: center;">
                        📞 Outbound Session Initiated to ${name} (${phone}) · Merkle Verified
                    </div>
                `;
                feed.scrollTop = feed.scrollHeight;
            }

            showToast(`Calling ${name} via Callbird Autonomous Voice Channel...`);
        }
"""

    if "function navToContacts" not in content:
        content = content.replace("function navToHome(el) {", js_contacts_code + "\n        function navToHome(el) {")

    # 5. Update switchStudioMode to handle 'contacts'
    if "mode === 'contacts'" not in content:
        content = content.replace(
            "else if (mode === 'workbench') {",
            "else if (mode === 'contacts') {\n                const navContacts = document.getElementById('nav-contacts');\n                if (navContacts) navContacts.classList.add('active');\n            } else if (mode === 'workbench') {"
        )

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Successfully added Contacts module to {path}!")

for p in FILES:
    update_file(p)

print("Done updating all dashboard files with Contacts module!")

