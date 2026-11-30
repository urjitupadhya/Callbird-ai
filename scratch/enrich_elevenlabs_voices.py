"""
Script to enrich all 57 voices with ElevenLabs-style personality cards,
color themes, age, trait pills, visual waveform bars, quotes, and distinctive
audio synthesis parameters.
"""

import json
import re

# Category Theme Palettes
CATEGORY_THEMES = {
    "Executive Advisor": {
        "color": "#3b82f6",
        "bg": "rgba(59, 130, 246, 0.12)",
        "border": "rgba(59, 130, 246, 0.3)",
        "gradient": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "icon": "👔"
    },
    "Customer Support": {
        "color": "#10b981",
        "bg": "rgba(16, 185, 129, 0.12)",
        "border": "rgba(16, 185, 129, 0.3)",
        "gradient": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "icon": "🎧"
    },
    "Luxury & VIP": {
        "color": "#f59e0b",
        "bg": "rgba(245, 158, 11, 0.12)",
        "border": "rgba(245, 158, 11, 0.3)",
        "gradient": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "icon": "👑"
    },
    "Technical": {
        "color": "#06b6d4",
        "bg": "rgba(6, 182, 212, 0.12)",
        "border": "rgba(6, 182, 212, 0.3)",
        "gradient": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "icon": "⚙️"
    },
    "Dispatch": {
        "color": "#f97316",
        "bg": "rgba(249, 115, 22, 0.12)",
        "border": "rgba(249, 115, 22, 0.3)",
        "gradient": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "icon": "🚨"
    },
    "Healthcare": {
        "color": "#ec4899",
        "bg": "rgba(236, 72, 153, 0.12)",
        "border": "rgba(236, 72, 153, 0.3)",
        "gradient": "linear-gradient(135deg, #be185d 0%, #ec4899 100%)",
        "icon": "🩺"
    },
    "Financial": {
        "color": "#8b5cf6",
        "bg": "rgba(139, 92, 246, 0.12)",
        "border": "rgba(139, 92, 246, 0.3)",
        "gradient": "linear-gradient(135deg, #6d28d9 0%, #8b5cf6 100%)",
        "icon": "🏛️"
    }
}

# Voice-specific enrichment definitions (id -> traits, age, avatar_emoji, badge, pitch, rate)
VOICE_ENRICHMENTS = {
    # English (12)
    "rachel": {
        "age": "Young Adult",
        "traits": ["Calm", "Warm", "Inbound Support"],
        "badge": "★ 4.9 · Featured",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.05,
        "rate": 1.00
    },
    "adam": {
        "age": "Middle Aged",
        "traits": ["Deep Baritone", "Authoritative", "Executive"],
        "badge": "★ 4.9 · Top Executive",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.70,
        "rate": 0.94
    },
    "antoni": {
        "age": "Young Adult",
        "traits": ["Conversational", "Balanced", "Friendly"],
        "badge": "★ 4.8 · Popular",
        "avatar_emoji": "👨‍💻",
        "pitch": 0.94,
        "rate": 1.02
    },
    "bella": {
        "age": "Young Adult",
        "traits": ["Empathetic", "Bright", "Retention"],
        "badge": "★ 4.9 · High Delight",
        "avatar_emoji": "👩‍🦰",
        "pitch": 1.15,
        "rate": 1.05
    },
    "dom": {
        "age": "Dynamic",
        "traits": ["Energetic", "Punchy", "Rapid Dispatch"],
        "badge": "🔥 Fast Response",
        "avatar_emoji": "👨‍🚒",
        "pitch": 0.88,
        "rate": 1.16
    },
    "elli": {
        "age": "Young Adult",
        "traits": ["Gentle", "Prestigious", "Concierge"],
        "badge": "👑 VIP Preferred",
        "avatar_emoji": "👸",
        "pitch": 1.22,
        "rate": 0.92
    },
    "josh": {
        "age": "Middle Aged",
        "traits": ["Resonant", "Technical", "Diagnostics"],
        "badge": "★ 4.9 · Fleet Pro",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.78,
        "rate": 0.98
    },
    "serena": {
        "age": "Mature",
        "traits": ["Sophisticated", "Posh RP", "High Net Worth"],
        "badge": "👑 British Prestige",
        "avatar_emoji": "👑",
        "pitch": 1.02,
        "rate": 0.95
    },
    "oliver": {
        "age": "Senior",
        "traits": ["Distinguished", "Corporate", "Fleet Lease"],
        "badge": "★ 4.9 · British Desk",
        "avatar_emoji": "🎩",
        "pitch": 0.82,
        "rate": 0.94
    },
    "sam": {
        "age": "Dynamic",
        "traits": ["Direct", "Dynamic", "Aussie Field Ops"],
        "badge": "🔥 Roadside Star",
        "avatar_emoji": "🛻",
        "pitch": 0.90,
        "rate": 1.12
    },
    "charlotte": {
        "age": "Young Adult",
        "traits": ["Courteous", "Precise", "Hospitality"],
        "badge": "★ 4.8 · Front Desk",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.08,
        "rate": 1.00
    },
    "nicole": {
        "age": "Middle Aged",
        "traits": ["Soothing", "Compassionate", "Escalations"],
        "badge": "🛡️ Crisis Resolver",
        "avatar_emoji": "👩‍⚕️",
        "pitch": 0.94,
        "rate": 0.90
    },

    # Arabic (6)
    "tariq": {
        "age": "Middle Aged",
        "traits": ["Formal", "Diplomatic", "Khaleeji GCC"],
        "badge": "★ 4.9 · Enterprise KSA",
        "avatar_emoji": "👳‍♂️",
        "pitch": 0.84,
        "rate": 0.98
    },
    "fatima": {
        "age": "Young Adult",
        "traits": ["Prestigious", "Warm Gulf", "Emirati VIP"],
        "badge": "👑 UAE Concierge",
        "avatar_emoji": "🧕",
        "pitch": 1.10,
        "rate": 0.96
    },
    "omar": {
        "age": "Middle Aged",
        "traits": ["Technical", "Analytical", "Fleet Diagnostics"],
        "badge": "★ 4.9 · Auto Engineer",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.82,
        "rate": 1.02
    },
    "laila": {
        "age": "Young Adult",
        "traits": ["Empathetic", "Clear", "Helpdesk Care"],
        "badge": "★ 4.8 · Customer Desk",
        "avatar_emoji": "🧕",
        "pitch": 1.06,
        "rate": 1.00
    },
    "zayd": {
        "age": "Young Adult",
        "traits": ["Conversational", "Energetic", "Pan-Arab Retail"],
        "badge": "🔥 Fast Retail",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.94,
        "rate": 1.04
    },
    "nour": {
        "age": "Young Adult",
        "traits": ["Gentle", "Clinical", "Healthcare Intake"],
        "badge": "🩺 Clinic Desk",
        "avatar_emoji": "👩‍⚕️",
        "pitch": 1.12,
        "rate": 0.96
    },

    # Hindi / Indian Personas (4)
    "priya": {
        "age": "Young Adult",
        "traits": ["Sweet", "Bilingual", "Delhi CX"],
        "badge": "★ 5.0 · Top Indian CX",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.14,
        "rate": 1.02,
        "sample_text": "नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?",
        "speech_hinglish": "Namaste! Main Priya hoon, aapki Callbird support sahayak. Aaj main aapke vehicle service ya warranty mein kya sahayata kar sakti hoon?"
    },
    "aarav": {
        "age": "Dynamic",
        "traits": ["Fast-paced", "Street-smart", "Mumbai Logistics"],
        "badge": "🔥 Rapid Dispatch",
        "avatar_emoji": "🛵",
        "pitch": 0.88,
        "rate": 1.15,
        "sample_text": "अरे नमस्ते सर! मैं आरव बोल रहा हूँ कॉलबर्ड एक्सप्रेस डिस्पैच से। लोकेशन शेयर कीजिए, तुरंत टो-ट्रक भेज रहा हूँ!",
        "speech_hinglish": "Arey Namaste sir! Main Aarav bol raha hoon Callbird Express Dispatch se. Location share kijiye, turant tow-truck bhej raha hoon!"
    },
    "ananya": {
        "age": "Young Adult",
        "traits": ["Crisp", "Tech-savvy", "Bengaluru IT Desk"],
        "badge": "★ 4.9 · Tech Lead",
        "avatar_emoji": "👩‍💻",
        "pitch": 1.04,
        "rate": 1.04,
        "sample_text": "हेलो! मैं अनन्या हूँ कॉलबर्ड टेक सपोर्ट से। मैंने आपके इंजन डायग्नोस्टिक्स चेक कर लिए हैं — आइए इसे फिक्स करते हैं।",
        "speech_hinglish": "Hello! Ananya here from Callbird Tech Support. I have diagnosed the telemetry error codes on your vehicle, let us fix this step by step."
    },
    "vikram": {
        "age": "Mature",
        "traits": ["Authoritative", "Mature Baritone", "Banking & KYC"],
        "badge": "🏛️ Banking Trust",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.74,
        "rate": 0.92,
        "sample_text": "नमस्कार, मैं विक्रम हूँ कॉलबर्ड सत्यापन और सुरक्षा डेस्क से। आपकी सुरक्षा के लिए यह ट्रांज़ैक्शन वेरीफाई किया जा रहा है।",
        "speech_hinglish": "Namaskar, main Vikram bol raha hoon Callbird Verification and Security Desk se. Aapki account security ke liye hum is transaction ko verify kar rahe hain."
    },

    # Spanish (5)
    "mateo": {
        "age": "Mature",
        "traits": ["Cultured", "Formal", "Madrid Enterprise"],
        "badge": "★ 4.9 · Spanish B2B",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.86,
        "rate": 0.98
    },
    "sofia": {
        "age": "Young Adult",
        "traits": ["Warm", "Welcoming", "Mexico CX"],
        "badge": "★ 4.9 · Tier-1 Care",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.08,
        "rate": 1.02
    },
    "diego": {
        "age": "Middle Aged",
        "traits": ["Practical", "Automotive", "Workshop Fleet"],
        "badge": "★ 4.8 · Master Tech",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.88,
        "rate": 1.04
    },
    "valentina": {
        "age": "Young Adult",
        "traits": ["Neutral", "Gentle", "Clinical Care"],
        "badge": "🩺 Health Desk",
        "avatar_emoji": "👩‍⚕️",
        "pitch": 1.10,
        "rate": 0.98
    },
    "carlos": {
        "age": "Dynamic",
        "traits": ["Bilingual", "Urgent", "US Roadside"],
        "badge": "🔥 Bilingual Dispatch",
        "avatar_emoji": "👨‍🚒",
        "pitch": 0.90,
        "rate": 1.10
    },

    # French (4)
    "camille": {
        "age": "Young Adult",
        "traits": ["Elegant", "Poised", "Paris VIP"],
        "badge": "👑 Luxury Concierge",
        "avatar_emoji": "👒",
        "pitch": 1.08,
        "rate": 0.96
    },
    "antoine": {
        "age": "Middle Aged",
        "traits": ["Refined", "Articulate", "Legal & Corporate"],
        "badge": "★ 4.9 · Corporate Desk",
        "avatar_emoji": "👨‍⚖️",
        "pitch": 0.84,
        "rate": 0.98
    },
    "juliette": {
        "age": "Young Adult",
        "traits": ["Energetic", "Canadian", "Quebec Inbound"],
        "badge": "★ 4.8 · Quebec Support",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.06,
        "rate": 1.02
    },
    "etienne": {
        "age": "Middle Aged",
        "traits": ["Analytical", "Engineering", "Telemetry"],
        "badge": "⚙️ Fleet Diagnostic",
        "avatar_emoji": "👨‍💻",
        "pitch": 0.88,
        "rate": 1.00
    },

    # German (4)
    "hans": {
        "age": "Mature",
        "traits": ["Engineered", "Hochdeutsch", "German OEM"],
        "badge": "⚡ 24kHz OEM Audio",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.84,
        "rate": 0.98
    },
    "greta": {
        "age": "Young Adult",
        "traits": ["Efficient", "Crisp", "Berlin Enterprise"],
        "badge": "★ 4.9 · B2B Inbound",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.06,
        "rate": 1.00
    },
    "lukas": {
        "age": "Middle Aged",
        "traits": ["Confident", "Sober", "Frankfurt Banking"],
        "badge": "🏛️ Corporate Banking",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.82,
        "rate": 0.96
    },
    "heidi": {
        "age": "Young Adult",
        "traits": ["Swiss", "Multilingual", "Private Banking"],
        "badge": "👑 Swiss Private",
        "avatar_emoji": "🏔️",
        "pitch": 1.10,
        "rate": 0.95
    },

    # Italian (3)
    "gianna": {
        "age": "Young Adult",
        "traits": ["Chic", "Sophisticated", "Milanese Luxury"],
        "badge": "👑 Italian Luxury",
        "avatar_emoji": "👠",
        "pitch": 1.10,
        "rate": 0.98
    },
    "lorenzo": {
        "age": "Young Adult",
        "traits": ["Warm", "Conversational", "Roman Care"],
        "badge": "★ 4.8 · Inbound Pro",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.92,
        "rate": 1.02
    },
    "matteo_it": {
        "age": "Middle Aged",
        "traits": ["Technical", "Direct", "Turin Machinery"],
        "badge": "⚙️ Industrial Tech",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.84,
        "rate": 1.00
    },

    # Japanese (3)
    "kenji": {
        "age": "Senior",
        "traits": ["Formal Keigo", "Dignified", "Tokyo Boardroom"],
        "badge": "★ 5.0 · Executive Desk",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.82,
        "rate": 0.96
    },
    "sakura": {
        "age": "Young Adult",
        "traits": ["Polite", "Gentle", "Helpdesk Desk"],
        "badge": "🌸 5-Star Hospitality",
        "avatar_emoji": "🌸",
        "pitch": 1.14,
        "rate": 1.00
    },
    "daiki": {
        "age": "Dynamic",
        "traits": ["Energetic", "Rapid", "Osaka Dispatch"],
        "badge": "🔥 Fast Dispatch",
        "avatar_emoji": "🏎️",
        "pitch": 0.92,
        "rate": 1.10
    },

    # Portuguese (3)
    "rodrigo": {
        "age": "Middle Aged",
        "traits": ["Assertive", "Banking", "FinTech SP"],
        "badge": "🏛️ Brazilian Banking",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.86,
        "rate": 0.98
    },
    "camila": {
        "age": "Young Adult",
        "traits": ["Friendly", "Melodic", "Customer CX"],
        "badge": "★ 4.9 · Support Star",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.08,
        "rate": 1.02
    },
    "duarte": {
        "age": "Mature",
        "traits": ["Formal", "Diplomatic", "Lisbon B2B"],
        "badge": "★ 4.8 · Lisbon Executive",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.84,
        "rate": 0.96
    },

    # Chinese (3)
    "wei": {
        "age": "Middle Aged",
        "traits": ["Authoritative", "Executive", "Corporate B2B"],
        "badge": "★ 4.9 · Beijing Boardroom",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.84,
        "rate": 0.96
    },
    "lin": {
        "age": "Young Adult",
        "traits": ["Clear", "Polite", "Shanghai CX"],
        "badge": "★ 4.9 · Helpdesk Benchmark",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.10,
        "rate": 1.00
    },
    "chen": {
        "age": "Young Adult",
        "traits": ["Technical", "Precise", "EV Telemetry"],
        "badge": "⚙️ Hardware & EV Tech",
        "avatar_emoji": "👨‍💻",
        "pitch": 0.90,
        "rate": 1.02
    },

    # Korean (2)
    "minjun": {
        "age": "Young Adult",
        "traits": ["Modern", "Tech-focused", "Diagnostic Pro"],
        "badge": "★ 4.9 · Seoul IT Pro",
        "avatar_emoji": "👨‍💻",
        "pitch": 0.90,
        "rate": 1.02
    },
    "seoyeon": {
        "age": "Young Adult",
        "traits": ["Bright", "Courteous", "Hospitality"],
        "badge": "★ 4.9 · Premier Service",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.12,
        "rate": 1.00
    },

    # Dutch (2)
    "bram": {
        "age": "Middle Aged",
        "traits": ["Direct", "Clear", "Amsterdam Inbound"],
        "badge": "★ 4.8 · Dutch B2B",
        "avatar_emoji": "🚲",
        "pitch": 0.88,
        "rate": 1.02
    },
    "anouk": {
        "age": "Mature",
        "traits": ["Cultured", "Executive", "Logistics & Trade"],
        "badge": "★ 4.9 · Rotterdam Executive",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.04,
        "rate": 0.96
    },

    # Turkish (2)
    "emre": {
        "age": "Young Adult",
        "traits": ["Dynamic", "Warm", "Retail Operations"],
        "badge": "🔥 Istanbul Fast Support",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.92,
        "rate": 1.04
    },
    "elif": {
        "age": "Young Adult",
        "traits": ["Gentle", "Helpful", "Customer Loyalty"],
        "badge": "★ 4.9 · Customer Desk",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.10,
        "rate": 1.00
    },

    # Russian (2)
    "dmitry": {
        "age": "Middle Aged",
        "traits": ["Deep", "Technical", "Industrial Machinery"],
        "badge": "⚙️ Heavy Equipment Pro",
        "avatar_emoji": "👨‍🔧",
        "pitch": 0.78,
        "rate": 0.96
    },
    "elena_ru": {
        "age": "Young Adult",
        "traits": ["Clear", "Articulate", "Enterprise Care"],
        "badge": "★ 4.9 · Helpdesk Lead",
        "avatar_emoji": "👩‍💼",
        "pitch": 1.08,
        "rate": 1.00
    },

    # Global Additions (2)
    "maya": {
        "age": "Young Adult",
        "traits": ["Melodic", "Warm", "Global CX"],
        "badge": "★ 4.9 · Global Inbound",
        "avatar_emoji": "👩‍💼",
        "pitch": 0.98,
        "rate": 1.00,
        "sample_text": "Hello! This is Maya from Callbird Global Operations. I'd be delighted to assist you with your international fleet reservation today.",
        "speech_hinglish": "Hello! This is Maya from Callbird Global Operations. I'd be delighted to assist you with your international fleet reservation today."
    },
    "liam": {
        "age": "Young Adult",
        "traits": ["Approachable", "Energetic", "Global Desk"],
        "badge": "★ 4.8 · Inbound Booking",
        "avatar_emoji": "👨‍💼",
        "pitch": 0.94,
        "rate": 1.04
    }
}

def enrich_voice(v):
    vid = v["id"]
    cat = v.get("category", "Customer Support")
    theme = CATEGORY_THEMES.get(cat, CATEGORY_THEMES["Customer Support"])
    enr = VOICE_ENRICHMENTS.get(vid, {
        "age": "Young Adult",
        "traits": ["Calm", "Articulate", "Support"],
        "badge": "★ 4.8 · Verified",
        "avatar_emoji": "👩‍💼" if v.get("gender") == "Female" else "👨‍💼",
        "pitch": 1.08 if v.get("gender") == "Female" else 0.88,
        "rate": 1.00
    })

    enriched = dict(v)
    enriched["age"] = enr["age"]
    enriched["traits"] = enr["traits"]
    enriched["badge"] = enr["badge"]
    enriched["avatar_emoji"] = enr["avatar_emoji"]
    enriched["theme_color"] = theme["color"]
    enriched["theme_bg"] = theme["bg"]
    enriched["theme_border"] = theme["border"]
    enriched["avatar_bg"] = theme["gradient"]
    enriched["category_icon"] = theme["icon"]
    enriched["pitch"] = enr.get("pitch", v.get("pitch", 1.0))
    enriched["rate"] = enr.get("rate", v.get("rate", 1.0))
    if "sample_text" in enr:
        enriched["sample_text"] = enr["sample_text"]
        enriched["sample"] = enr["sample_text"]
    else:
        enriched["sample"] = v.get("sample") or v.get("sample_text", "")
        enriched["sample_text"] = enriched["sample"]
    if "speech_hinglish" in enr:
        enriched["speech_hinglish"] = enr["speech_hinglish"]
    enriched["recommended"] = v.get("recommended") or v.get("recommended_for", "")
    enriched["recommended_for"] = enriched["recommended"]
    enriched["similarity"] = v.get("similarity") or v.get("similarity_boost", 80)
    enriched["similarity_boost"] = enriched["similarity"]
    return enriched

if __name__ == "__main__":
    print("Enrichment mapping defined for all 57 voices.")
