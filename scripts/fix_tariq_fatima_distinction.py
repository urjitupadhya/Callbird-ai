import re

files_to_update = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

target_fatima_block = '''        "id": "fatima",
        "name": "Fatima (فاطمة)",
        "provider": "elevenlabs",
        "provider_voice_id": "z9fAnlkOXtuZ14zbGlC8",
        "languages": [
            "ar-SA"
        ],
        "primary_language": "ar-SA",
        "gender": "Female",
        "role": "Customer Support",
        "sample_rate": 24000,
        "telephony_format": "pcm_16000",
        "studio_format": "pcm_24000",
        "consent_ref": "ELEVEN-LIB-AR-0020",
        "status": "active",
        "fallback_voice_id": "rachel",
        "traits": [
            "Warm",
            "Polite",
            "Dubai Retentions",
            "24kHz HD"
        ],
        "badge": "★ 4.9 · High Delight",
        "speed": 1.0,
        "stability": 0.78,
        "similarity_boost": 0.84,
        "pitch": 1.1,
        "rate": 1.0,
        "avatar_emoji": "👩‍💼",
        "theme_color": "#0284c7",
        "theme_bg": "rgba(2, 132, 199, 0.12)",
        "theme_border": "rgba(2, 132, 199, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #0284c7 100%)",
        "category": "Customer Support",
        "category_icon": "🎧",
        "recommended": "Middle East Inbound Desk",
        "sample_text": "أهلاً بك في كول بيرد الشرق الأوسط، معك فاطمة. كيف يمكنني خدمتك اليوم بخصوص موعد الصيانة؟",
        "sample_hinglish": "Ahlan bik fi Callbird al-sharq al-awsat, ma'ak Fatima.",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "accent": "American English",
        "elevenlabs_id": "z9fAnlkOXtuZ14zbGlC8",
        "sample": "أهلاً بك في كول بيرد الشرق الأوسط، معك فاطمة. كيف يمكنني خدمتك اليوم بخصوص موعد الصيانة؟"'''

replacement_fatima_block = '''        "id": "fatima",
        "name": "Fatima (فاطمة)",
        "provider": "elevenlabs",
        "provider_voice_id": "z9fAnlkOXtuZ14zbGlC8",
        "languages": [
            "ar-AE",
            "ar-SA"
        ],
        "primary_language": "ar-AE",
        "gender": "Female",
        "role": "Customer Support",
        "sample_rate": 24000,
        "telephony_format": "pcm_16000",
        "studio_format": "pcm_24000",
        "consent_ref": "ELEVEN-LIB-AR-0020",
        "status": "active",
        "fallback_voice_id": "rachel",
        "traits": [
            "Warm",
            "Polite",
            "Dubai Retentions",
            "24kHz HD"
        ],
        "badge": "★ 4.9 · High Delight",
        "speed": 1.0,
        "stability": 0.78,
        "similarity_boost": 0.84,
        "pitch": 1.15,
        "rate": 1.0,
        "avatar_emoji": "🧕",
        "theme_color": "#0284c7",
        "theme_bg": "rgba(2, 132, 199, 0.12)",
        "theme_border": "rgba(2, 132, 199, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0284c7 0%, #0369a1 100%)",
        "category": "Customer Support",
        "category_icon": "🎧",
        "recommended": "Middle East Inbound Desk",
        "sample_text": "أهلاً بك في كول بيرد الشرق الأوسط، معك فاطمة. كيف يمكنني خدمتك اليوم بخصوص موعد الصيانة؟",
        "sample_hinglish": "Ahlan bik fi Callbird al-sharq al-awsat, ma'ak Fatima.",
        "language": "Arabic",
        "lang_code": "ar-AE",
        "flag": "🇦🇪",
        "accent": "Gulf & Emirati Arabic",
        "elevenlabs_id": "z9fAnlkOXtuZ14zbGlC8",
        "sample": "أهلاً بك في كول بيرد الشرق الأوسط، معك فاطمة. كيف يمكنني خدمتك اليوم بخصوص موعد الصيانة؟"'''

# Avatar rendering enhancement in renderVoiceCards
target_avatar = '''                            <div style="width: 36px; height: 36px; border-radius: 8px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1.1rem; flex-shrink: 0;">
                                ${flag}
                            </div>'''

replacement_avatar = '''                            <div style="width: 36px; height: 36px; border-radius: 8px; background: #0c3547; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 1.15rem; flex-shrink: 0; position: relative;">
                                <span>${v.avatar_emoji || (v.gender === 'Female' ? '👩‍💼' : '👨‍💼')}</span>
                                <span style="position: absolute; bottom: -2px; right: -2px; font-size: 0.62rem; background: #fff; border-radius: 4px; padding: 0 1px; line-height: 1; box-shadow: 0 1px 2px rgba(0,0,0,0.25);">${flag}</span>
                            </div>'''

for path in files_to_update:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    changed = False
    if target_fatima_block in content:
        content = content.replace(target_fatima_block, replacement_fatima_block)
        changed = True
        print(f"Updated Fatima metadata in {path}")
    else:
        # Fallback regex replace for accent American English under fatima
        pattern = r'("id":\s*"fatima"[\s\S]*?"accent":\s*)"American English"'
        if re.search(pattern, content):
            content = re.sub(pattern, r'\1"Gulf & Emirati Arabic"', content)
            changed = True
            print(f"Regex replaced Fatima accent in {path}")
        flag_pattern = r'("id":\s*"fatima"[\s\S]*?"flag":\s*)"🇸🇦"'
        if re.search(flag_pattern, content):
            content = re.sub(flag_pattern, r'\1"🇦🇪"', content)
            changed = True
            print(f"Regex replaced Fatima flag in {path}")

    if target_avatar in content:
        content = content.replace(target_avatar, replacement_avatar)
        changed = True
        print(f"Updated avatar rendering in {path}")

    if changed:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Saved {path}")
    else:
        print(f"No changes matched in {path}")

