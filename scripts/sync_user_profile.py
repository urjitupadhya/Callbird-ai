#!/usr/bin/env python3
"""
Sync logged-in user profile in workspace card across:
- ui/index.html
- frontend/public/dashboard.html
- frontend/dashboards/index.html
"""

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

def update_file(path):
    print(f"Updating user profile sync in {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add IDs to workspace card
    old_card = """            <div class="workspace-card">
                <div class="workspace-avatar">CB</div>
                <div style="flex: 1; min-width: 0;">
                    <div style="font-weight: 700; color: var(--text-main); font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Demo workspace</div>
                    <div style="font-size: 0.66rem; color: #b45309;">Sample data · PCM 16kHz</div>
                </div>
            </div>"""

    new_card = """            <div class="workspace-card" onclick="window.location.href='/login'" style="cursor: pointer;" title="Signed in · Click to manage account or switch user">
                <div class="workspace-avatar" id="user-avatar-badge" style="background: #0284c7; color: #fff;">CB</div>
                <div style="flex: 1; min-width: 0;">
                    <div id="user-profile-name" style="font-weight: 700; color: var(--text-main); font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Demo workspace</div>
                    <div id="user-profile-sub" style="font-size: 0.66rem; color: #0284c7;">Sample data · PCM 16kHz</div>
                </div>
            </div>"""

    if old_card in content:
        content = content.replace(old_card, new_card)

    # 2. Add init script
    user_sync_js = """
        // ─── AUTHENTICATED USER SESSION SYNC ────────────────────────────────
        (function initLoggedInUser() {
            try {
                const raw = localStorage.getItem('callbird_user');
                if (raw) {
                    const u = JSON.parse(raw);
                    const nameEl = document.getElementById('user-profile-name');
                    const subEl = document.getElementById('user-profile-sub');
                    const avEl = document.getElementById('user-avatar-badge');
                    if (nameEl && u.name) nameEl.textContent = u.name;
                    if (subEl) subEl.textContent = (u.phone_number || u.email || u.provider || 'Active Session') + ' · Verified';
                    if (avEl && u.name) {
                        const initials = u.name.trim().split(' ').map(p => p[0]).join('').substring(0, 2).toUpperCase();
                        avEl.textContent = initials || 'CB';
                    }
                }
            } catch(e) {}
        })();
"""

    if "function initLoggedInUser" not in content:
        content = content.replace("function navToHome(el) {", user_sync_js + "\n        function navToHome(el) {")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Successfully updated {path}!")

for p in FILES:
    update_file(p)

print("Done syncing user profile in dashboard files!")

