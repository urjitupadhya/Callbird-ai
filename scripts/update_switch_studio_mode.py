files_to_update = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

target = '''            if (mode === 'workbench') {
                const navHome = document.getElementById('nav-home');
                if (navHome) navHome.classList.add('active');
            } else if (mode === 'governance') {'''

replacement = '''            if (mode === 'home') {
                const navHome = document.getElementById('nav-home');
                if (navHome) navHome.classList.add('active');
            } else if (mode === 'dashboard') {
                const navDash = document.getElementById('nav-dashboard');
                if (navDash) navDash.classList.add('active');
            } else if (mode === 'workbench') {
                const navVoices = document.getElementById('nav-voices');
                if (navVoices) navVoices.classList.add('active');
            } else if (mode === 'governance') {'''

for path in files_to_update:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    if target in content:
        content = content.replace(target, replacement)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Updated switchStudioMode in {path}")
    else:
        print(f"Target not found in {path}")

