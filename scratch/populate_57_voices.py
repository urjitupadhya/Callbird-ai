import json
import re

VOICES = [
    # English (12)
    {
        "id": "rachel",
        "name": "Rachel",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Female",
        "accent": "American",
        "category": "Customer Support",
        "description": "Calm, warm, and highly articulate. The industry benchmark for 5-star inbound customer support.",
        "recommended": "Helpdesk Tier-1 Support",
        "sample": "Hello! I am Rachel, your Callbird AI customer support advisor. How may I assist you today?",
        "initials": "RC",
        "pitch": 1.05,
        "rate": 1.0,
        "stability": 75,
        "similarity": 85,
        "elevenlabs_id": "21m00Tcm4TlvDq8ikWAM",
    },
    {
        "id": "adam",
        "name": "Adam",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Male",
        "accent": "American",
        "category": "Executive Advisor",
        "description": "Deep, confident, and commanding. Projects ultimate authority and reassurance on complex cases.",
        "recommended": "Executive & VIP Relations",
        "sample": "Good day. I am Adam, senior advisor at Callbird AI. Let's resolve your vehicle inquiry.",
        "initials": "AD",
        "pitch": 0.85,
        "rate": 0.98,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
    },
    {
        "id": "antoni",
        "name": "Antoni",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Male",
        "accent": "American",
        "category": "Customer Support",
        "description": "Friendly, approachable, and balanced. Natural pace that puts callers immediately at ease.",
        "recommended": "Routine Booking & FAQs",
        "sample": "Hi there! Antoni here. I can quickly look up your service schedule or warranty status.",
        "initials": "AN",
        "pitch": 0.95,
        "rate": 1.02,
        "stability": 70,
        "similarity": 80,
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
    },
    {
        "id": "bella",
        "name": "Bella",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Female",
        "accent": "American",
        "category": "Customer Support",
        "description": "Bright, uplifting, and empathetic. Exceptional for de-escalating customer friction.",
        "recommended": "Retention & Loyalty Care",
        "sample": "Hello! I'm Bella. I'm delighted to assist you with your appointment or account updates.",
        "initials": "BL",
        "pitch": 1.15,
        "rate": 1.0,
        "stability": 72,
        "similarity": 82,
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
    },
    {
        "id": "dom",
        "name": "Dom",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Male",
        "accent": "American",
        "category": "Dispatch",
        "description": "Energetic, punchy, and quick-thinking. Fast audio delivery for urgent tasks.",
        "recommended": "Roadside Assistance & Dispatch",
        "sample": "Hey! Dom here from Callbird Express Dispatch. What can I get moving for you today?",
        "initials": "DM",
        "pitch": 0.92,
        "rate": 1.1,
        "stability": 65,
        "similarity": 75,
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
    },
    {
        "id": "elli",
        "name": "Elli",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Female",
        "accent": "American",
        "category": "Luxury & VIP",
        "description": "Gentle, articulate, and polite. Ideal for luxury service booking and concierge requests.",
        "recommended": "Luxury Concierge",
        "sample": "Welcome to Callbird VIP desk. My name is Elli. May I arrange your appointment details?",
        "initials": "EL",
        "pitch": 1.08,
        "rate": 0.96,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
    },
    {
        "id": "josh",
        "name": "Josh",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Male",
        "accent": "American",
        "category": "Technical",
        "description": "Deep, radio-like, trustworthy. Reassuring authority on technical recalls and repairs.",
        "recommended": "Fleet Diagnostics & Recalls",
        "sample": "Hello, this is Josh with vehicle diagnostics. I have your telematics and error codes ready.",
        "initials": "JS",
        "pitch": 0.88,
        "rate": 1.0,
        "stability": 76,
        "similarity": 80,
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
    },
    {
        "id": "serena",
        "name": "Serena",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "gender": "Female",
        "accent": "British",
        "category": "Luxury & VIP",
        "description": "Polished, sophisticated British cadence. Exceptional for premium automotive dealerships.",
        "recommended": "High-Net-Worth Advisory",
        "sample": "Good afternoon. I am Serena, representing Callbird Prestige Client Services. How may I be of service?",
        "initials": "SR",
        "pitch": 1.02,
        "rate": 0.98,
        "stability": 82,
        "similarity": 88,
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
    },
    {
        "id": "oliver",
        "name": "Oliver",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "gender": "Male",
        "accent": "British",
        "category": "Executive Advisor",
        "description": "Distinguished, articulate British tone. Ideal for corporate accounts and fleet lease negotiations.",
        "recommended": "Corporate Accounts & Fleet",
        "sample": "Good day. Oliver here. Let us examine your fleet management contract and schedule options.",
        "initials": "OL",
        "pitch": 0.88,
        "rate": 0.97,
        "stability": 85,
        "similarity": 88,
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
    },
    {
        "id": "sam",
        "name": "Sam",
        "language": "English",
        "lang_code": "en-AU",
        "flag": "🇦🇺",
        "gender": "Male",
        "accent": "Australian",
        "category": "Dispatch",
        "description": "Dynamic, direct, and straightforward Australian accent. Great for field mechanics and dispatch.",
        "recommended": "Field Operations & Mobile Repair",
        "sample": "G'day! Sam here from Callbird Field Ops. Let's get your vehicle sorted right away.",
        "initials": "SM",
        "pitch": 0.95,
        "rate": 1.05,
        "stability": 70,
        "similarity": 78,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },
    {
        "id": "charlotte",
        "name": "Charlotte",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "gender": "Female",
        "accent": "British",
        "category": "Customer Support",
        "description": "Warm, courteous, and precise British tone. Excellent for reservation and hospitality.",
        "recommended": "Customer Service & Booking",
        "sample": "Hello, my name is Charlotte. Thank you for calling Callbird. How may I assist you this morning?",
        "initials": "CH",
        "pitch": 1.05,
        "rate": 1.0,
        "stability": 77,
        "similarity": 82,
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
    },
    {
        "id": "nicole",
        "name": "Nicole",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "gender": "Female",
        "accent": "American",
        "category": "Customer Support",
        "description": "Soft, reassuring, caring. Specialized in emergency escalations and post-incident care.",
        "recommended": "Escalations & Claims",
        "sample": "Hello, this is Nicole from client escalations. I am here to personally resolve this issue for you.",
        "initials": "NC",
        "pitch": 0.98,
        "rate": 0.95,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
    },

    # Arabic (6)
    {
        "id": "tariq",
        "name": "Tariq (طارق)",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "gender": "Male",
        "accent": "Saudi / Khaleeji",
        "category": "Executive Advisor",
        "description": "Formal Modern Standard Arabic with native Gulf inflection. Diplomatic and respectful.",
        "recommended": "GCC Enterprise & Government",
        "sample": "مرحباً بك. أنا طارق، مستشارك الذكي في كولبيرد. كيف يمكنني خدمتك اليوم بخصوص مواعيدك أو الضمان؟",
        "initials": "TQ",
        "pitch": 0.92,
        "rate": 1.0,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "wViXBPUzp2ZZixvn1xQW",
    },
    {
        "id": "fatima",
        "name": "Fatima (فاطمة)",
        "language": "Arabic",
        "lang_code": "ar-AE",
        "flag": "🇦🇪",
        "gender": "Female",
        "accent": "Emirati / Gulf",
        "category": "Luxury & VIP",
        "description": "Warm, prestigious Emirati tone. Perfect for luxury hotels, real estate, and VIP dealerships.",
        "recommended": "UAE VIP Concierge",
        "sample": "أهلاً وسهلاً بك في خدمة كولبيرد المتميزة. معك فاطمة، يسعدني الترحيب بك ومساعدتك في كافة استفساراتك.",
        "initials": "FT",
        "pitch": 1.06,
        "rate": 0.98,
        "stability": 82,
        "similarity": 88,
        "elevenlabs_id": "z9fAnlkOXtuZ14zbGlC8",
    },
    {
        "id": "omar",
        "name": "Omar (عمر)",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "gender": "Male",
        "accent": "Saudi / Khaleeji",
        "category": "Technical",
        "description": "Articulate Saudi tone specialized in automotive diagnostics, spare parts, and fleet.",
        "recommended": "Fleet & Diagnostics",
        "sample": "أهلاً بك، معك المهندس عمر من الدعم الفني لأسطول المركبات. سأتحقق فوراً من حالة فحص سيارتك والضمان.",
        "initials": "OM",
        "pitch": 0.88,
        "rate": 1.0,
        "stability": 78,
        "similarity": 82,
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
    },
    {
        "id": "laila",
        "name": "Laila (ليلى)",
        "language": "Arabic",
        "lang_code": "ar-AE",
        "flag": "🇦🇪",
        "gender": "Female",
        "accent": "Emirati / Gulf",
        "category": "Customer Support",
        "description": "Empathetic, clear, and reassuring Gulf customer care representative.",
        "recommended": "Tier-1 Customer Helpdesk",
        "sample": "مرحباً، معك ليلى من خدمة العملاء. يسعدني مساعدتك في تأكيد أو تعديل موعد الصيانة الخاص بك.",
        "initials": "LL",
        "pitch": 1.04,
        "rate": 1.0,
        "stability": 75,
        "similarity": 80,
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
    },
    {
        "id": "zayd",
        "name": "Zayd (زيد)",
        "language": "Arabic",
        "lang_code": "ar-EG",
        "flag": "🇪🇬",
        "gender": "Male",
        "accent": "Egyptian / Pan-Arab",
        "category": "Customer Support",
        "description": "Clear, conversational, and energetic Modern Standard Arabic with Egyptian warmth.",
        "recommended": "Pan-Arab Support & Retail",
        "sample": "أهلاً بحضرتك! أنا زيد من كولبيرد. تحت أمرك في أي استفسار بخصوص خدماتنا أو استرداد المدفوعات.",
        "initials": "ZY",
        "pitch": 0.96,
        "rate": 1.02,
        "stability": 74,
        "similarity": 80,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },
    {
        "id": "nour",
        "name": "Nour (نور)",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "gender": "Female",
        "accent": "Levantine / GCC",
        "category": "Healthcare",
        "description": "Gentle, clinical, and reassuring tone. Ideal for medical intake and appointments.",
        "recommended": "Healthcare & Clinic Desk",
        "sample": "أهلاً وسهلاً، معك نور من العيادات المعتمدة. كيف يمكنني التنسيق لك لحجز الموعد الطبي؟",
        "initials": "NR",
        "pitch": 1.08,
        "rate": 0.97,
        "stability": 80,
        "similarity": 86,
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
    },

    # Hindi (4)
    {
        "id": "priya",
        "name": "Priya (प्रिया)",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "gender": "Female",
        "accent": "Indian / Delhi",
        "category": "Customer Support",
        "description": "Sweet, highly articulate, polite Hindi with natural Hinglish code-switching.",
        "recommended": "Indian Customer Support",
        "sample": "नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?",
        "initials": "PR",
        "pitch": 1.08,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
    },
    {
        "id": "aarav",
        "name": "Aarav (आरव)",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "gender": "Male",
        "accent": "Indian / Mumbai",
        "category": "Dispatch",
        "description": "Fast-paced, confident Mumbai cadence. Ideal for delivery logistics and rapid roadside dispatch.",
        "recommended": "Logistics & Dispatch",
        "sample": "नमस्ते, मैं आरव बोल रहा हूँ कॉलबर्ड डिस्पैच से। आपकी गाड़ी की लोकेशन क्या है, हम तुरंत मदद भेज रहे हैं।",
        "initials": "AR",
        "pitch": 0.92,
        "rate": 1.08,
        "stability": 72,
        "similarity": 78,
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
    },
    {
        "id": "ananya",
        "name": "Ananya (अनन्या)",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "gender": "Female",
        "accent": "Indian / Bengaluru",
        "category": "Technical",
        "description": "Crisp, modern tech-savvy accent. Tailored for software, IT support, and diagnostics.",
        "recommended": "Tech Support & IT Desk",
        "sample": "हेलो, मैं अनन्या हूँ। मैंने आपके सिस्टम के डायग्नोस्टिक्स चेक कर लिए हैं। आइए इस समस्या को ठीक करते हैं।",
        "initials": "AN",
        "pitch": 1.04,
        "rate": 1.02,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
    },
    {
        "id": "vikram",
        "name": "Vikram (विक्रम)",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "gender": "Male",
        "accent": "Indian / Delhi",
        "category": "Financial",
        "description": "Mature, authoritative, and trustworthy voice. Specialized for banking and KYC verifications.",
        "recommended": "Banking & Financial Services",
        "sample": "नमस्कार, मैं विक्रम हूँ कॉलबर्ड सत्यापन डेस्क से। आपकी सुरक्षा के लिए हम इस ट्रांज़ैक्शन को वेरीफाई करेंगे।",
        "initials": "VK",
        "pitch": 0.86,
        "rate": 0.98,
        "stability": 82,
        "similarity": 88,
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
    },

    # Spanish (5)
    {
        "id": "mateo",
        "name": "Mateo",
        "language": "Spanish",
        "lang_code": "es-ES",
        "flag": "🇪🇸",
        "gender": "Male",
        "accent": "Castilian Spanish",
        "category": "Executive Advisor",
        "description": "Formal, cultured Castilian Spanish. Projects institutional trust and authority.",
        "recommended": "European Enterprise",
        "sample": "Buenos días. Le atiende Mateo de Callbird España. Estoy a su entera disposición para gestionar sus requerimientos.",
        "initials": "MT",
        "pitch": 0.90,
        "rate": 0.98,
        "stability": 80,
        "similarity": 86,
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
    },
    {
        "id": "sofia",
        "name": "Sofía",
        "language": "Spanish",
        "lang_code": "es-MX",
        "flag": "🇲🇽",
        "gender": "Female",
        "accent": "Mexican Spanish",
        "category": "Customer Support",
        "description": "Warm, welcoming Latin American Spanish with crisp diction and friendly empathy.",
        "recommended": "Latin America Tier-1 Support",
        "sample": "¡Hola! Qué gusto saludarte. Soy Sofía de atención a clientes Callbird. ¿En qué puedo apoyarte con tu servicio hoy?",
        "initials": "SF",
        "pitch": 1.06,
        "rate": 1.0,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
    },
    {
        "id": "diego",
        "name": "Diego",
        "language": "Spanish",
        "lang_code": "es-MX",
        "flag": "🇲🇽",
        "gender": "Male",
        "accent": "Mexican Spanish",
        "category": "Technical",
        "description": "Practical, clear, and reassuring automotive specialist for fleet and workshop repairs.",
        "recommended": "Automotive & Fleet Care",
        "sample": "Hola, soy Diego del taller de servicio Callbird. Revisemos el estado de la batería y la garantía de tu unidad.",
        "initials": "DG",
        "pitch": 0.92,
        "rate": 1.04,
        "stability": 74,
        "similarity": 80,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },
    {
        "id": "valentina",
        "name": "Valentina",
        "language": "Spanish",
        "lang_code": "es-CO",
        "flag": "🇨🇴",
        "gender": "Female",
        "accent": "Colombian Spanish",
        "category": "Healthcare",
        "description": "Gentle, neutral, and exceptionally clear Latin American pronunciation.",
        "recommended": "Healthcare & Inbound",
        "sample": "Bienvenido a la línea de atención. Mi nombre es Valentina. Con gusto le ayudo a coordinar su cita médica.",
        "initials": "VL",
        "pitch": 1.08,
        "rate": 0.98,
        "stability": 78,
        "similarity": 85,
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
    },
    {
        "id": "carlos",
        "name": "Carlos",
        "language": "Spanish",
        "lang_code": "es-US",
        "flag": "🇺🇸",
        "gender": "Male",
        "accent": "US Bilingual Spanish",
        "category": "Dispatch",
        "description": "Natural bilingual voice for North American Hispanic customer service and emergency roadside.",
        "recommended": "Bilingual Emergency Dispatch",
        "sample": "Hola, habla Carlos de asistencia vial de Callbird. Indíqueme su ubicación para enviar la grúa de inmediato.",
        "initials": "CR",
        "pitch": 0.94,
        "rate": 1.06,
        "stability": 70,
        "similarity": 76,
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
    },

    # French (4)
    {
        "id": "camille",
        "name": "Camille",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "gender": "Female",
        "accent": "Parisian French",
        "category": "Luxury & VIP",
        "description": "Elegant, poised Parisian French. High-end concierge, fragrance, luxury automotive.",
        "recommended": "Luxury Concierge & VIP",
        "sample": "Bonjour et bienvenue chez Callbird Concierge. Je m'appelle Camille. Comment puis-je sublimer votre expérience aujourd'hui ?",
        "initials": "CM",
        "pitch": 1.06,
        "rate": 0.98,
        "stability": 84,
        "similarity": 88,
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
    },
    {
        "id": "antoine",
        "name": "Antoine",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "gender": "Male",
        "accent": "French",
        "category": "Executive Advisor",
        "description": "Refined, articulate corporate French. Exceptional for legal and corporate consultations.",
        "recommended": "Corporate & Legal Relations",
        "sample": "Bonjour. Antoine à votre écoute pour Callbird Solutions. Examinons ensemble votre dossier et vos garanties.",
        "initials": "AT",
        "pitch": 0.88,
        "rate": 0.98,
        "stability": 82,
        "similarity": 86,
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
    },
    {
        "id": "juliette",
        "name": "Juliette",
        "language": "French",
        "lang_code": "fr-CA",
        "flag": "🇨🇦",
        "gender": "Female",
        "accent": "Quebecois French",
        "category": "Customer Support",
        "description": "Energetic, warm Canadian French for bilingual enterprise helpdesks.",
        "recommended": "North American French Support",
        "sample": "Bonjour! Ici Juliette du service à la clientèle Callbird. C'est un plaisir de vous aider avec votre réservation.",
        "initials": "JL",
        "pitch": 1.04,
        "rate": 1.02,
        "stability": 75,
        "similarity": 80,
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
    },
    {
        "id": "etienne",
        "name": "Étienne",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "gender": "Male",
        "accent": "French",
        "category": "Technical",
        "description": "Technical precision, calm and analytical. Diagnostic inspections and engineering helpdesks.",
        "recommended": "Engineering & Telemetry",
        "sample": "Bonjour, ici Étienne du support technique flotte. J'ai bien reçu les télémesures de votre véhicule.",
        "initials": "ET",
        "pitch": 0.92,
        "rate": 1.0,
        "stability": 78,
        "similarity": 82,
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
    },

    # German (4)
    {
        "id": "hans",
        "name": "Hans",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "gender": "Male",
        "accent": "German / Hochdeutsch",
        "category": "Technical",
        "description": "Precise, calm, engineered Hochdeutsch. Definitive authority for German automotive OEM support.",
        "recommended": "German OEM & Fleet",
        "sample": "Guten Tag! Hier spricht Hans vom Callbird Automobil-Service. Ich prüfe umgehend Ihren Garantie- und Inspektionsstatus.",
        "initials": "HN",
        "pitch": 0.90,
        "rate": 1.0,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "g5CIjZEefAph4nJUwfWv",
    },
    {
        "id": "greta",
        "name": "Greta",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "gender": "Female",
        "accent": "German / Berlin",
        "category": "Customer Support",
        "description": "Clear, polite, and efficient German. Tailored for enterprise B2B inbound support.",
        "recommended": "Enterprise Customer Care",
        "sample": "Guten Tag, mein Name ist Greta vom Callbird Kundenservice. Wie kann ich Ihnen heute bei Ihrer Buchung behilflich sein?",
        "initials": "GR",
        "pitch": 1.04,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
    },
    {
        "id": "lukas",
        "name": "Lukas",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "gender": "Male",
        "accent": "German / Frankfurt",
        "category": "Financial",
        "description": "Confident, sober, and business-focused tone. Corporate banking and compliance.",
        "recommended": "Banking & Corporate Desk",
        "sample": "Guten Tag, Lukas mein Name von Callbird Financial Services. Lassen Sie uns die Transaktionsdetails verifizieren.",
        "initials": "LK",
        "pitch": 0.88,
        "rate": 0.98,
        "stability": 82,
        "similarity": 88,
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
    },
    {
        "id": "heidi",
        "name": "Heidi",
        "language": "German",
        "lang_code": "de-CH",
        "flag": "🇨🇭",
        "gender": "Female",
        "accent": "Swiss German",
        "category": "Luxury & VIP",
        "description": "Warm, welcoming Swiss multilingual tone. Private banking and Swiss hospitality.",
        "recommended": "Swiss Private Banking",
        "sample": "Grüezi und herzlich willkommen bei Callbird. Mein Name ist Heidi. Wie darf ich Sie heute unterstützen?",
        "initials": "HD",
        "pitch": 1.06,
        "rate": 0.96,
        "stability": 84,
        "similarity": 88,
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
    },

    # Italian (3)
    {
        "id": "gianna",
        "name": "Gianna",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "gender": "Female",
        "accent": "Milanese Italian",
        "category": "Luxury & VIP",
        "description": "Chic, rhythmic, and sophisticated Italian. Perfect for luxury automotive and fashion.",
        "recommended": "Italian Luxury Concierge",
        "sample": "Buongiorno e benvenuti a Callbird Concierge. Sono Gianna. È un vero piacere assistervi nella gestione del vostro veicolo.",
        "initials": "GN",
        "pitch": 1.08,
        "rate": 0.98,
        "stability": 82,
        "similarity": 88,
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
    },
    {
        "id": "lorenzo",
        "name": "Lorenzo",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "gender": "Male",
        "accent": "Italian / Rome",
        "category": "Customer Support",
        "description": "Warm, articulate, and conversational Roman Italian for inbound customer care.",
        "recommended": "Customer Support Tier-1",
        "sample": "Buongiorno! Mi chiamo Lorenzo dell'assistenza clienti Callbird. Come posso esserle utile oggi con il suo appuntamento?",
        "initials": "LR",
        "pitch": 0.92,
        "rate": 1.02,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
    },
    {
        "id": "matteo_it",
        "name": "Matteo",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "gender": "Male",
        "accent": "Italian / Turin",
        "category": "Technical",
        "description": "Direct, technical Italian. Great for automotive engineering and industrial machinery.",
        "recommended": "Industrial Machinery & Auto",
        "sample": "Salve, sono Matteo dell'ufficio tecnico. Ho verificato la telemetria della vettura e la copertura della garanzia.",
        "initials": "MI",
        "pitch": 0.88,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },

    # Japanese (3)
    {
        "id": "kenji",
        "name": "Kenji (健二)",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "gender": "Male",
        "accent": "Japanese / Tokyo",
        "category": "Executive Advisor",
        "description": "Formal, respectful Keigo Japanese. Projects corporate dignity and institutional precision.",
        "recommended": "Corporate Business Desk",
        "sample": "お電話ありがとうございます。コールバード・エグゼクティブデスクの健二と申します。本日のご用件を承ります。",
        "initials": "KJ",
        "pitch": 0.88,
        "rate": 0.98,
        "stability": 85,
        "similarity": 90,
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
    },
    {
        "id": "sakura",
        "name": "Sakura (さくら)",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "gender": "Female",
        "accent": "Japanese / Tokyo",
        "category": "Customer Support",
        "description": "Polite, gentle, and courteous Japanese customer service voice.",
        "recommended": "Tier-1 Customer Helpdesk",
        "sample": "こんにちは！コールバードカスタマーサポートのさくらです。点検のご予約や保証について、何でもお申し付けください。",
        "initials": "SK",
        "pitch": 1.10,
        "rate": 1.0,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
    },
    {
        "id": "daiki",
        "name": "Daiki (大樹)",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "gender": "Male",
        "accent": "Japanese / Osaka",
        "category": "Dispatch",
        "description": "Energetic, efficient Japanese for rapid logistics, dispatch, and emergency response.",
        "recommended": "Logistics & Quick Dispatch",
        "sample": "お世話になっております！コールバード緊急配車デスクの大樹です。迅速にお手配を進めさせていただきます。",
        "initials": "DK",
        "pitch": 0.94,
        "rate": 1.08,
        "stability": 74,
        "similarity": 80,
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
    },

    # Portuguese (3)
    {
        "id": "rodrigo",
        "name": "Rodrigo",
        "language": "Portuguese",
        "lang_code": "pt-BR",
        "flag": "🇧🇷",
        "gender": "Male",
        "accent": "Brazilian / São Paulo",
        "category": "Financial",
        "description": "Dynamic, modern Brazilian Portuguese. FinTech, banking, and high-tech startups.",
        "recommended": "FinTech & Banking",
        "sample": "Olá! Aqui é o Rodrigo do atendimento Callbird. Como posso te ajudar hoje com a sua conta ou agendamento?",
        "initials": "RD",
        "pitch": 0.92,
        "rate": 1.04,
        "stability": 75,
        "similarity": 80,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },
    {
        "id": "camila",
        "name": "Camila",
        "language": "Portuguese",
        "lang_code": "pt-BR",
        "flag": "🇧🇷",
        "gender": "Female",
        "accent": "Brazilian / Rio",
        "category": "Customer Support",
        "description": "Warm, cheerful, and approachable Brazilian Portuguese for customer support.",
        "recommended": "Consumer Inbound Support",
        "sample": "Oi! Tudo bem? Meu nome é Camila da Callbird. Vai ser um prazer tirar suas dúvidas e confirmar seu atendimento.",
        "initials": "CL",
        "pitch": 1.06,
        "rate": 1.02,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
    },
    {
        "id": "duarte",
        "name": "Duarte",
        "language": "Portuguese",
        "lang_code": "pt-PT",
        "flag": "🇵🇹",
        "gender": "Male",
        "accent": "European Portuguese",
        "category": "Executive Advisor",
        "description": "Formal, classic European Portuguese. Institutional, legal, and public sector consultations.",
        "recommended": "European Portuguese Desk",
        "sample": "Bom dia. Fala Duarte dos serviços corporativos da Callbird. Estou inteiramente ao seu dispor para resolver a sua questão.",
        "initials": "DT",
        "pitch": 0.88,
        "rate": 0.98,
        "stability": 82,
        "similarity": 86,
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
    },

    # Mandarin Chinese (3)
    {
        "id": "wei",
        "name": "Wei (伟)",
        "language": "Chinese",
        "lang_code": "zh-CN",
        "flag": "🇨🇳",
        "gender": "Male",
        "accent": "Standard Mandarin",
        "category": "Executive Advisor",
        "description": "Deep, articulate Standard Mandarin. High-level corporate and automotive client relations.",
        "recommended": "Enterprise & VIP Relations",
        "sample": "您好，我是Callbird客户顾问小伟。很高兴为您服务，请问有什么可以协助您处理的汽车保养或保修事宜？",
        "initials": "WE",
        "pitch": 0.90,
        "rate": 0.98,
        "stability": 84,
        "similarity": 88,
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
    },
    {
        "id": "lin",
        "name": "Lin (林)",
        "language": "Chinese",
        "lang_code": "zh-CN",
        "flag": "🇨🇳",
        "gender": "Female",
        "accent": "Standard Mandarin",
        "category": "Customer Support",
        "description": "Gentle, friendly, and crystal-clear Standard Mandarin for consumer helpdesks.",
        "recommended": "Tier-1 Customer Support",
        "sample": "您好！欢迎致电Callbird智能客服中心，我是小林。请问您需要预约保养还是查询车辆保修呢？",
        "initials": "LN",
        "pitch": 1.08,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
    },
    {
        "id": "chen",
        "name": "Chen (陈)",
        "language": "Chinese",
        "lang_code": "zh-TW",
        "flag": "🇹🇼",
        "gender": "Male",
        "accent": "Taiwanese Mandarin",
        "category": "Technical",
        "description": "Polite, clear conversational Mandarin. Tech support and warranty claims processing.",
        "recommended": "Technical Support & Claims",
        "sample": "您好，我是Callbird技术服务部的陈专员。已为您调取车辆诊断记录，我们立即为您确认保修范围。",
        "initials": "CN",
        "pitch": 0.94,
        "rate": 1.02,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
    },

    # Korean (2)
    {
        "id": "minjun",
        "name": "Min-jun (민준)",
        "language": "Korean",
        "lang_code": "ko-KR",
        "flag": "🇰🇷",
        "gender": "Male",
        "accent": "Korean / Seoul",
        "category": "Technical",
        "description": "High-tech, clear, and modern Seoul Korean. Electronics, battery diagnostics, and auto support.",
        "recommended": "High-Tech Diagnostics",
        "sample": "안녕하십니까. 콜버드 기술지원팀 민준입니다. 고객님 차량의 배터리 상태 및 보증 내역을 확인해 드리겠습니다.",
        "initials": "MJ",
        "pitch": 0.92,
        "rate": 1.0,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
    },
    {
        "id": "seoyeon",
        "name": "Seo-yeon (서연)",
        "language": "Korean",
        "lang_code": "ko-KR",
        "flag": "🇰🇷",
        "gender": "Female",
        "accent": "Korean / Seoul",
        "category": "Customer Support",
        "description": "Polite, melodic, and respectful Korean. High-volume inbound customer care.",
        "recommended": "Customer Care & Booking",
        "sample": "안녕하세요! 콜버드 고객센터 서연입니다. 서비스 예약 변경이나 문의사항을 친절히 안내해 드리겠습니다.",
        "initials": "SY",
        "pitch": 1.08,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
    },

    # Dutch (2)
    {
        "id": "bram",
        "name": "Bram",
        "language": "Dutch",
        "lang_code": "nl-NL",
        "flag": "🇳🇱",
        "gender": "Male",
        "accent": "Dutch / Amsterdam",
        "category": "Customer Support",
        "description": "Direct, pragmatic, and friendly Dutch. Customer care, logistics, and service booking.",
        "recommended": "Dutch Commercial Support",
        "sample": "Goedemorgen! U spreekt met Bram van Callbird klantenservice. Waarmee kan ik u vandaag van dienst zijn?",
        "initials": "BR",
        "pitch": 0.92,
        "rate": 1.02,
        "stability": 76,
        "similarity": 80,
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
    },
    {
        "id": "anouk",
        "name": "Anouk",
        "language": "Dutch",
        "lang_code": "nl-NL",
        "flag": "🇳🇱",
        "gender": "Female",
        "accent": "Dutch / Rotterdam",
        "category": "Executive Advisor",
        "description": "Articulate, professional Dutch tone. Corporate fleet and maritime logistics.",
        "recommended": "Fleet & Logistics Desk",
        "sample": "Hallo, mijn naam is Anouk van Callbird Fleet Management. Laten we uw onderhoudsplanning doornemen.",
        "initials": "AK",
        "pitch": 1.04,
        "rate": 1.0,
        "stability": 80,
        "similarity": 85,
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
    },

    # Turkish (2)
    {
        "id": "emre",
        "name": "Emre",
        "language": "Turkish",
        "lang_code": "tr-TR",
        "flag": "🇹🇷",
        "gender": "Male",
        "accent": "Turkish / Istanbul",
        "category": "Customer Support",
        "description": "Warm, welcoming, and energetic Turkish. Automotive, travel, and retail service.",
        "recommended": "Automotive & Travel Desk",
        "sample": "Merhaba! Ben Emre, Callbird müşteri danışmanınız. Bugün araç servisiniz veya garantiniz konusunda nasıl yardımcı olabilirim?",
        "initials": "EM",
        "pitch": 0.92,
        "rate": 1.02,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
    },
    {
        "id": "elif",
        "name": "Elif",
        "language": "Turkish",
        "lang_code": "tr-TR",
        "flag": "🇹🇷",
        "gender": "Female",
        "accent": "Turkish / Ankara",
        "category": "Customer Support",
        "description": "Polite, clear, and helpful Turkish customer service representative.",
        "recommended": "Customer Support Tier-1",
        "sample": "İyi günler, Callbird destek hattına hoş geldiniz. Ben Elif. Randevu değişikliklerinizi hemen gerçekleştirebilirim.",
        "initials": "EL",
        "pitch": 1.06,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
    },

    # Russian (2)
    {
        "id": "dmitry",
        "name": "Dmitry (Дмитрий)",
        "language": "Russian",
        "lang_code": "ru-RU",
        "flag": "🌐",
        "gender": "Male",
        "accent": "Russian",
        "category": "Technical",
        "description": "Calm, analytical, and authoritative Russian. Automotive telematics and engineering support.",
        "recommended": "Telematics & Technical Support",
        "sample": "Здравствуйте. Меня зовут Дмитрий, специалист технической поддержки Callbird. Готов проверить диагностику вашего автомобиля.",
        "initials": "DM",
        "pitch": 0.90,
        "rate": 0.98,
        "stability": 80,
        "similarity": 86,
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
    },
    {
        "id": "elena_ru",
        "name": "Elena (Елена)",
        "language": "Russian",
        "lang_code": "ru-RU",
        "flag": "🌐",
        "gender": "Female",
        "accent": "Russian",
        "category": "Customer Support",
        "description": "Polite, professional, and reassuring Russian customer care voice.",
        "recommended": "Customer Care & Claims",
        "sample": "Добрый день! Вас приветствует служба поддержки Callbird, меня зовут Елена. Чем я могу помочь вам сегодня?",
        "initials": "EL",
        "pitch": 1.05,
        "rate": 1.0,
        "stability": 78,
        "similarity": 84,
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
    },

    # Bonus Global English Specialists (2)
    {
        "id": "maya",
        "name": "Maya",
        "language": "English",
        "lang_code": "en-IN",
        "flag": "🇮🇳",
        "gender": "Female",
        "accent": "Indian English",
        "category": "Customer Support",
        "description": "Polite, global Indian English accent. International BPO and tech operations center.",
        "recommended": "Global Support Desk",
        "sample": "Hello! This is Maya from Callbird Global Operations. I am happy to help you with your service booking.",
        "initials": "MY",
        "pitch": 1.06,
        "rate": 1.02,
        "stability": 76,
        "similarity": 82,
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
    },
    {
        "id": "liam",
        "name": "Liam",
        "language": "English",
        "lang_code": "en-AU",
        "flag": "🇦🇺",
        "gender": "Male",
        "accent": "Australian",
        "category": "Customer Support",
        "description": "Friendly, relaxed Australian tone. Outstanding for conflict resolution and customer loyalty.",
        "recommended": "Customer Loyalty & Retention",
        "sample": "Hey there! Liam from Callbird Customer Care. Let's get this sorted out for you in no time.",
        "initials": "LM",
        "pitch": 0.94,
        "rate": 1.02,
        "stability": 74,
        "similarity": 80,
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
    }
]

print(f"Total Voices configured: {len(VOICES)}")

# Format JSON for JS
voices_js = "        const VOICE_CATALOG = " + json.dumps(VOICES, indent=12, ensure_ascii=False) + ";"

# Format Python for api/app.py
py_voice_list = []
for v in VOICES:
    item = {
        "id": v["id"],
        "name": v["name"],
        "elevenlabs_id": v["elevenlabs_id"],
        "gender": v["gender"],
        "accent": v["accent"],
        "language": v["language"],
        "lang_code": v["lang_code"],
        "flag": v["flag"],
        "category": v["category"],
        "description": v["description"],
        "recommended_for": v["recommended"],
        "sample_text": v["sample"],
        "tags": [v["category"], v["language"], v["accent"]],
        "stability": v["stability"] / 100.0,
        "similarity_boost": v["similarity"] / 100.0,
        "speed": v["rate"],
    }
    py_voice_list.append(item)

voices_py = "VOICE_CATALOG_ELEVENLABS = " + json.dumps(py_voice_list, indent=4, ensure_ascii=False)

# Update api/app.py
for app_path in ["/Users/urjitupadhyay/Desktop/Voive agent/api/app.py", "/Users/urjitupadhyay/Desktop/Voive agent/backend/api/app.py"]:
    try:
        with open(app_path, "r", encoding="utf-8") as f:
            code = f.read()
        code = re.sub(r'VOICE_CATALOG_ELEVENLABS = \[[\s\S]*?\n\]', voices_py, code)
        with open(app_path, "w", encoding="utf-8") as f:
            f.write(code)
        print(f"Updated {app_path} with {len(py_voice_list)} voices!")
    except Exception as e:
        print(f"Error updating {app_path}: {e}")

# Update voice/speech.py TTSVoice enum
try:
    speech_path = "/Users/urjitupadhyay/Desktop/Voive agent/voice/speech.py"
    with open(speech_path, "r", encoding="utf-8") as f:
        sp_code = f.read()

    enum_entries = []
    for v in VOICES:
        key = v["id"].upper().replace("-", "_")
        enum_entries.append(f'    {key} = "{v["id"]}"')
    
    enum_entries.extend([
        '    NOVA = "nova"',
        '    ALLOY = "alloy"',
        '    SHIMMER = "shimmer"',
        '    ECHO = "echo"',
        '    ONYX = "onyx"',
        '    FABLE = "fable"',
    ])

    new_enum = "class TTSVoice(str, enum.Enum):\n    \"\"\"Supported voice presets mapped to provider-specific voice IDs.\"\"\"\n" + "\n".join(enum_entries)
    sp_code = re.sub(r'class TTSVoice\(str, enum\.Enum\):[\s\S]*?FABLE = "fable"', new_enum, sp_code)

    with open(speech_path, "w", encoding="utf-8") as f:
        f.write(sp_code)
    print(f"Updated {speech_path} TTSVoice enum with all {len(VOICES)} voices!")
except Exception as e:
    print(f"Error updating speech.py: {e}")

# Update HTML files
UI_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/ui/index.html"
FRONTEND_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/frontend/dashboards/index.html"

# Enhanced Filter Bar and Controls HTML
CONTROLS_HTML = """                            <!-- Search & Filter Controls (57 Voices Across 14 Languages) -->
                            <div class="voice-studio-controls-bar" style="display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px;">
                                <!-- Top Row: Search Input + Counter -->
                                <div style="display: flex; gap: 10px; align-items: center; justify-content: space-between; flex-wrap: wrap;">
                                    <div style="position: relative; flex: 1; min-width: 260px;">
                                        <input type="text" id="voice-search-input" class="text-input" placeholder="🔍 Search 57 voices by name, language, or country (e.g. Fatima, Hindi, Mateo)..." oninput="onVoiceSearch(this.value)" style="padding: 8px 12px; width: 100%; border-radius: 8px; font-size: 0.82rem;" />
                                    </div>
                                    <div style="display: flex; align-items: center; gap: 8px;">
                                        <span id="voice-count-badge" style="font-size: 0.74rem; font-family: var(--font-mono); color: var(--accent-primary); background: rgba(16, 185, 129, 0.12); padding: 5px 12px; border-radius: 6px; border: 1px solid rgba(16, 185, 129, 0.25); font-weight: 700;">
                                            Showing 57 of 57 Neural Voices
                                        </span>
                                    </div>
                                </div>

                                <!-- Language Filter Scroll Bar (14 Languages) -->
                                <div class="voice-lang-scroll-bar" style="display: flex; gap: 6px; overflow-x: auto; padding-bottom: 6px; user-select: none;">
                                    <button type="button" class="filter-pill-btn active" onclick="filterByLanguage('all', this)">🌍 All Languages (57)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('English', this)">🇺🇸 English (12)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Arabic', this)">🇸🇦 العربية (6)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Hindi', this)">🇮🇳 हिन्दी (4)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Spanish', this)">🇪🇸 Español (5)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('French', this)">🇫🇷 Français (4)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('German', this)">🇩🇪 Deutsch (4)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Italian', this)">🇮🇹 Italiano (3)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Japanese', this)">🇯🇵 日本語 (3)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Portuguese', this)">🇧🇷 Português (3)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Chinese', this)">🇨🇳 中文 (3)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Korean', this)">🇰🇷 한국어 (2)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Dutch', this)">🇳🇱 Nederlands (2)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Turkish', this)">🇹🇷 Türkçe (2)</button>
                                    <button type="button" class="filter-pill-btn" onclick="filterByLanguage('Russian', this)">🌐 Русский (2)</button>
                                </div>

                                <!-- Role Filter Bar -->
                                <div class="voice-studio-filter-bar" style="display: flex; gap: 6px; overflow-x: auto; padding-bottom: 4px;">
                                    <button type="button" class="filter-btn active" onclick="filterByRole('all', this)">All Roles</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Customer Support', this)">🎧 Customer Support</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Executive Advisor', this)">💼 Executive Advisor</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Technical', this)">🔧 Technical Diagnostics</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Luxury & VIP', this)">👑 Luxury & VIP</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Dispatch', this)">⚡ Fast Dispatch</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Financial', this)">💳 Banking & KYC</button>
                                    <button type="button" class="filter-btn" onclick="filterByRole('Healthcare', this)">🏥 Clinical Desk</button>
                                </div>
                            </div>"""

# CSS for pill buttons and grid scroll
CONTROLS_CSS = """
        .filter-pill-btn {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 5px 12px;
            font-size: 0.74rem;
            font-weight: 600;
            color: var(--text-muted);
            cursor: pointer;
            white-space: nowrap;
            transition: all 0.2s ease;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        .filter-pill-btn:hover {
            border-color: var(--accent-primary);
            color: var(--text-main);
        }
        .filter-pill-btn.active {
            background: rgba(16, 185, 129, 0.12);
            border-color: var(--accent-primary);
            color: var(--accent-primary);
            font-weight: 700;
            box-shadow: 0 1px 4px rgba(16, 185, 129, 0.2);
        }
        .voice-studio-grid {
            max-height: 480px;
            overflow-y: auto;
            padding-right: 4px;
        }
        .voice-studio-grid::-webkit-scrollbar {
            width: 5px;
        }
        .voice-studio-grid::-webkit-scrollbar-thumb {
            background: var(--border);
            border-radius: 4px;
        }
        .voice-avatar-badge {
            position: absolute;
            bottom: -3px;
            right: -3px;
            font-size: 0.75rem;
            line-height: 1;
            filter: drop-shadow(0 1px 2px rgba(0,0,0,0.3));
        }
"""

# Enhanced JS functions for rendering, searching, and filtering
ENHANCED_JS = """
        // ─── Multilingual 57-Voice Controller ──────────────────────────────
        let currentLanguageFilter = 'all';
        let currentRoleFilter = 'all';
        let currentSearchQuery = '';

        function onVoiceSearch(query) {
            currentSearchQuery = (query || '').toLowerCase().trim();
            renderVoiceCards();
        }

        function filterByLanguage(lang, btnEl) {
            document.querySelectorAll('.voice-lang-scroll-bar .filter-pill-btn').forEach(b => b.classList.remove('active'));
            if (btnEl) btnEl.classList.add('active');
            currentLanguageFilter = lang;
            renderVoiceCards();
        }

        function filterByRole(role, btnEl) {
            document.querySelectorAll('.voice-studio-filter-bar .filter-btn').forEach(b => b.classList.remove('active'));
            if (btnEl) btnEl.classList.add('active');
            currentRoleFilter = role;
            renderVoiceCards();
        }

        function renderVoiceCards() {
            const container = document.getElementById('voice-cards-container');
            if (!container) return;

            let filtered = VOICE_CATALOG;

            // 1. Language Filter
            if (currentLanguageFilter !== 'all') {
                filtered = filtered.filter(v => v.language === currentLanguageFilter);
            }

            // 2. Role Filter
            if (currentRoleFilter !== 'all') {
                filtered = filtered.filter(v => v.category === currentRoleFilter || v.category.includes(currentRoleFilter));
            }

            // 3. Search Query Filter
            if (currentSearchQuery) {
                filtered = filtered.filter(v => 
                    v.name.toLowerCase().includes(currentSearchQuery) ||
                    v.language.toLowerCase().includes(currentSearchQuery) ||
                    v.accent.toLowerCase().includes(currentSearchQuery) ||
                    v.category.toLowerCase().includes(currentSearchQuery) ||
                    v.recommended.toLowerCase().includes(currentSearchQuery) ||
                    v.description.toLowerCase().includes(currentSearchQuery)
                );
            }

            // Update Count Badge
            const badge = document.getElementById('voice-count-badge');
            if (badge) {
                badge.textContent = `Showing ${filtered.length} of ${VOICE_CATALOG.length} Neural Voices`;
            }

            if (filtered.length === 0) {
                container.innerHTML = `
                    <div style="grid-column: 1 / -1; text-align: center; padding: 36px 20px; color: var(--text-muted);">
                        <div style="font-size: 1.8rem; margin-bottom: 8px;">🔍</div>
                        <div style="font-weight: 700; color: var(--text-main);">No matching neural voices found</div>
                        <div style="font-size: 0.78rem; margin-top: 4px;">Try searching for a different language, country, or role.</div>
                        <button onclick="clearVoiceFilters()" style="margin-top: 12px; background: var(--bg-card-subtle); border: 1px solid var(--border); padding: 5px 14px; border-radius: 6px; font-size: 0.75rem; cursor: pointer;">Reset All Filters</button>
                    </div>
                `;
                return;
            }

            container.innerHTML = filtered.map(v => {
                const isSelected = v.id === activeVoiceId;
                const isPlaying = currentlyPlayingVoiceId === v.id;
                return `
                <div class="voice-card ${isSelected ? 'selected' : ''}" id="vcard-${v.id}" onclick="selectVoice('${v.id}')" style="cursor: pointer; position: relative;">
                    <div>
                        <div class="voice-header">
                            <div class="voice-avatar" style="position: relative;">
                                ${v.initials}
                                <span class="voice-avatar-badge">${v.flag}</span>
                            </div>
                            <div class="voice-meta">
                                <div class="voice-name" style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
                                    <span style="font-weight: 800;">${v.name}</span>
                                    <span class="voice-accent-pill">${v.flag} ${v.language} · ${v.gender}</span>
                                </div>
                                <div class="voice-role-tag">${v.recommended}</div>
                            </div>
                        </div>
                        <div class="voice-desc">${v.description}</div>
                    </div>
                    <div class="voice-footer">
                        <button class="btn-preview-voice" onclick="event.stopPropagation(); previewVoice('${v.id}', this)" title="Listen to ${v.name} speaking native ${v.language}">
                            ${isPlaying 
                                ? '<div class="playing-waveform"><span></span><span></span><span></span></div> Speaking...' 
                                : '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg> Listen (' + v.flag + ')'
                            }
                        </button>
                        <button class="btn-select-voice" onclick="event.stopPropagation(); selectVoice('${v.id}')">
                            ${isSelected ? '✓ Active Voice' : 'Select Voice'}
                        </button>
                    </div>
                </div>
                `;
            }).join('');
        }

        function clearVoiceFilters() {
            currentLanguageFilter = 'all';
            currentRoleFilter = 'all';
            currentSearchQuery = '';
            const searchInput = document.getElementById('voice-search-input');
            if (searchInput) searchInput.value = '';
            document.querySelectorAll('.filter-pill-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.filter-pill-btn:first-child').forEach(b => b.classList.add('active'));
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.filter-btn:first-child').forEach(b => b.classList.add('active'));
            renderVoiceCards();
        }

        function selectVoice(voiceId) {
            activeVoiceId = voiceId;
            const voice = VOICE_CATALOG.find(v => v.id === voiceId);
            if (!voice) return;

            // Update UI elements
            const pill = document.getElementById('active-voice-pill');
            if (pill) pill.innerHTML = `Active: <strong>${voice.name}</strong> ${voice.flag} (${voice.language} · ${voice.category})`;
            
            // Update Active Voice Hero Card
            const heroAvatar = document.querySelector('.active-voice-meta .voice-avatar-round');
            if (heroAvatar) heroAvatar.innerHTML = `${voice.initials}<span style="position: absolute; bottom:-2px; right:-2px; font-size: 0.72rem;">${voice.flag}</span>`;
            
            const heroName = document.querySelector('.active-voice-meta .voice-meta-name');
            if (heroName) heroName.textContent = `${voice.name} ${voice.flag}`;

            const heroDesc = document.querySelector('.active-voice-meta .voice-meta-desc');
            if (heroDesc) heroDesc.textContent = `${voice.language} (${voice.accent}) · ${voice.category} · ${voice.recommended} · Neural 24kHz`;

            // Set sliders
            const stabSlider = document.getElementById('slider-stability');
            const simSlider = document.getElementById('slider-similarity');
            if (stabSlider) {
                stabSlider.value = voice.stability;
                const sv = document.getElementById('val-stability');
                if (sv) sv.textContent = voice.stability + '%';
            }
            if (simSlider) {
                simSlider.value = voice.similarity;
                const smv = document.getElementById('val-similarity');
                if (smv) smv.textContent = voice.similarity + '%';
            }

            // Update test phrase to voice sample
            const phraseInput = document.getElementById('voice-test-phrase');
            if (phraseInput) {
                phraseInput.value = voice.sample;
            }

            // Synchronize Live Mic dropdown language
            const micLangSelect = document.getElementById('mic-lang-select');
            if (micLangSelect && voice.lang_code) {
                micLangSelect.value = voice.lang_code;
            }

            renderVoiceCards();
            showToast(`Active voice switched to ${voice.name} ${voice.flag} (${voice.language})`);
        }

        function previewVoice(voiceId, btnEl) {
            const voice = VOICE_CATALOG.find(v => v.id === voiceId);
            if (!voice) return;

            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                currentlyPlayingVoiceId = voiceId;
                renderVoiceCards();

                const u = new SpeechSynthesisUtterance(voice.sample);
                u.lang = voice.lang_code || 'en-US';
                u.pitch = voice.pitch || 1.0;
                u.rate = voice.rate || 1.0;

                // Pick browser voice matching language prefix if available
                const availVoices = window.speechSynthesis.getVoices();
                if (availVoices && availVoices.length > 0) {
                    const prefix = (voice.lang_code || 'en').split('-')[0].toLowerCase();
                    const matched = availVoices.find(bv => bv.lang.toLowerCase().startsWith(prefix));
                    if (matched) u.voice = matched;
                }

                u.onend = () => {
                    currentlyPlayingVoiceId = null;
                    renderVoiceCards();
                };
                u.onerror = () => {
                    currentlyPlayingVoiceId = null;
                    renderVoiceCards();
                };

                window.speechSynthesis.speak(u);
            } else {
                showToast(`Voice sample: "${voice.sample}"`);
            }
        }
"""

for path in [UI_PATH, FRONTEND_PATH]:
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Update sidebar badges
    html = html.replace('<span class="nav-badge-new">10 Voices</span>', '<span class="nav-badge-new">57 Voices</span>')
    html = html.replace('<span class="nav-badge-new">13 Voices Available</span>', '<span class="nav-badge-new">57 Neural Voices · 14 Languages</span>')

    # 2. Add Controls CSS if needed
    if ".filter-pill-btn" not in html:
        html = html.replace("    </style>", CONTROLS_CSS + "\n    </style>")

    # 3. Replace Filter Bar HTML
    old_filter_bar_pat = r'<div class="voice-studio-filter-bar">[\s\S]*?</div>\s*<!-- Voice Cards Grid -->'
    new_filter_bar_html = CONTROLS_HTML + "\n\n                            <!-- Voice Cards Grid -->"
    html = re.sub(old_filter_bar_pat, new_filter_bar_html, html)

    # 4. Replace VOICE_CATALOG array in JS
    old_vc_pat = r'// --- ElevenLabs Voice Studio Logic ---[\s\S]*?const VOICE_CATALOG = \[[\s\S]*?\n        \];'
    new_vc_code = "// --- ElevenLabs Voice Studio Logic ---\n" + voices_js
    html = re.sub(old_vc_pat, new_vc_code, html)

    # 5. Replace renderVoiceCards and related functions
    old_render_pat = r'function renderVoiceCards\([^)]*\)\s*\{[\s\S]*?function previewVoice\([^)]*\)\s*\{[\s\S]*?\}\s*\}'
    html = re.sub(old_render_pat, ENHANCED_JS, html)

    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {path} with 57 voices and 14 languages!")

print("All updates applied successfully!")
