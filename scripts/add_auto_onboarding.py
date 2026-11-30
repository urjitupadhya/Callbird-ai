files_to_update = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

target = '''        } else if (event.data.type === 'OPEN_ONBOARDING') {
            if (typeof openOnboardingWizard === 'function') {
                openOnboardingWizard();
            }
        }
    });'''

replacement = '''        } else if (event.data.type === 'OPEN_ONBOARDING') {
            if (typeof openOnboardingWizard === 'function') {
                openOnboardingWizard();
            }
        }
    });

    // Auto-launch Onboarding Flow when opening console
    (function checkAutoOnboarding() {
        const urlParams = new URLSearchParams(window.location.search);
        const forceOnboard = urlParams.get('onboard') === 'true' || window.location.search.includes('onboard');
        const completed = localStorage.getItem('callbird_onboarding_completed');
        if (forceOnboard || !completed) {
            setTimeout(function() {
                if (typeof openOnboardingWizard === 'function') {
                    openOnboardingWizard();
                }
            }, 600);
        }
    })();'''

for path in files_to_update:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    if target in content and "checkAutoOnboarding" not in content:
        content = content.replace(target, replacement)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Added auto-onboarding to {path}")
    else:
        print(f"Skipped {path} (already present or target not matched)")

