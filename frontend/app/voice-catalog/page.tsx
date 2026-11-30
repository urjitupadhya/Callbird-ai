'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

interface Voice {
  id: string;
  name: string;
  lang: string;
  provider: string;
  category: string;
  role: string;
  desc: string;
  sampleText: string;
}

const VOICES: Voice[] = [
  {
    id: 'priya',
    name: 'Priya (प्रिया)',
    lang: 'Hindi & English (Bilingual)',
    provider: 'Sarvam Bulbul v3',
    category: 'Customer Support',
    role: 'BMW India Bilingual Concierge',
    desc: 'Delhi CX tone, natural code-switching between Devanagari Hindi and English, 8kHz telephony calibrated.',
    sampleText: 'नमस्ते! मैं प्रिया हूँ, आपकी BMW ConnectedDrive सहायता विशेषज्ञ। आज मैं आपकी गाड़ी की सर्विस में क्या सहायता कर सकती हूँ?',
  },
  {
    id: 'aarav',
    name: 'Aarav (आरव)',
    lang: 'Hindi & Hinglish',
    provider: 'Sarvam Bulbul v3',
    category: 'Dispatch',
    role: 'Emergency Dispatch & Roadside',
    desc: 'Fast-paced, high-urgency street-smart acoustics for breakdown logistics and tow truck assignment.',
    sampleText: 'नमस्ते सर! मैं आरव बोल रहा हूँ BMW रोडसाइड असिस्टेंस से। तुरंत अपनी लोकेशन शेयर कीजिए, क्रेन डिस्पैच कर रहा हूँ!',
  },
  {
    id: 'rachel',
    name: 'Rachel',
    lang: 'English (US)',
    provider: 'ElevenLabs Turbo v2.5',
    category: 'Concierge',
    role: 'BMW North America Concierge',
    desc: 'Deeply empathetic, clear, calm timbre for warranty inquiries and appointment bookings.',
    sampleText: 'Welcome to BMW ConnectedDrive Concierge. I have your 3 Series telemetry verified. How can I assist you today?',
  },
  {
    id: 'marcus',
    name: 'Marcus',
    lang: 'English (UK)',
    provider: 'ElevenLabs Multilingual',
    category: 'Executive',
    role: 'BMW Executive Desk',
    desc: 'Sophisticated British Received Pronunciation for high-touch luxury aftersales and M-Sport owners.',
    sampleText: 'Good day. This is Marcus at BMW Executive Services. I am reviewing your scheduled maintenance reservation.',
  },
  {
    id: 'hans',
    name: 'Hans',
    lang: 'German (DE)',
    provider: 'ElevenLabs Multilingual',
    category: 'Technical',
    role: 'BMW Munich Engineering HQ',
    desc: 'Articulate, calm Hochdeutsch German for precision engineering inquiries and recall notices.',
    sampleText: 'Guten Tag! Hier ist der BMW Kundenservice München. Wie kann ich Ihnen bei Ihrem Fahrzeug behilflich sein?',
  },
  {
    id: 'tariq',
    name: 'Tariq (طارق)',
    lang: 'Arabic (Gulf & Modern Standard)',
    provider: 'ElevenLabs Multilingual',
    category: 'Concierge',
    role: 'MENA Hotline & Support',
    desc: 'Authoritative, respectful Gulf Arabic cadence with full eastern numeral normalization.',
    sampleText: 'أهلاً بك في دعم بي إم دبليو كونكتد درايف. معك طارق، كيف يمكنني مساعدتك في خدمة سيارتك اليوم؟',
  },
  {
    id: 'dom',
    name: 'Dom',
    lang: 'English (US)',
    provider: 'Cartesia Ultra-Fast',
    category: 'Emergency',
    role: 'Ultra-Low Latency Dispatch',
    desc: 'Sub-180ms time-to-first-audio acoustic profile for critical safety escalations.',
    sampleText: 'Emergency line active. Highway safety protocol engaged. Confirming your mile marker.',
  },
  {
    id: 'ananya',
    name: 'Ananya (अनन्या)',
    lang: 'Hindi & English',
    provider: 'Sarvam Bulbul v3',
    category: 'Technical',
    role: 'BMW Genius Technical Advisor',
    desc: 'Detailed, patient explanations for iDrive navigation anomalies and TPMS sensor diagnostics.',
    sampleText: 'आपकी कार का TPMS सेंसर कोल्ड टायर प्रेशर 36 PSI रेकमेंड कर रहा है।',
  },
];

export default function VoiceCatalogPage() {
  const [selectedFilter, setSelectedFilter] = useState<string>('all');
  const [activePlayingId, setActivePlayingId] = useState<string | null>(null);

  const filteredVoices = VOICES.filter((v) => {
    if (selectedFilter === 'all') return true;
    if (selectedFilter === 'hindi') return v.lang.toLowerCase().includes('hindi');
    if (selectedFilter === 'english') return v.lang.toLowerCase().includes('english');
    if (selectedFilter === 'german') return v.lang.toLowerCase().includes('german');
    if (selectedFilter === 'arabic') return v.lang.toLowerCase().includes('arabic');
    return true;
  });

  const handlePlaySample = (voice: Voice) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      setActivePlayingId(voice.id);
      const utterance = new SpeechSynthesisUtterance(voice.sampleText);
      utterance.rate = 1.0;
      utterance.onend = () => setActivePlayingId(null);
      utterance.onerror = () => setActivePlayingId(null);
      window.speechSynthesis.speak(utterance);
    }
  };

  return (
    <PageShell
      eyebrow="Voice Catalog"
      title="14 Production Neural Telephony Voices"
      lede="Studio-grade acoustics across regional Hindi dialects, Hochdeutsch German, Gulf Arabic, and North American English. Zero latency penalty."
    >
      <div className="space-y-10">
        {/* Language Filters */}
        <div className="flex flex-wrap items-center justify-between gap-4 bg-white p-4 rounded-2xl border border-gray-200 shadow-sm">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase text-gray-500 mr-2">Filter by Language:</span>
            {['all', 'hindi', 'english', 'german', 'arabic'].map((lang) => (
              <button
                key={lang}
                onClick={() => setSelectedFilter(lang)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all ${
                  selectedFilter === lang
                    ? 'bg-[#0c3547] text-white shadow-sm'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                {lang === 'all' ? 'All Voices (14)' : lang}
              </button>
            ))}
          </div>

          <Link
            href="/console"
            className="px-4 py-2 bg-[#00a3e0] hover:bg-[#0092c9] text-white rounded-lg text-xs font-bold transition-all shadow-sm"
          >
            Launch in Voice Console →
          </Link>
        </div>

        {/* Voice Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredVoices.map((v) => (
            <div
              key={v.id}
              className="bg-white rounded-2xl border border-gray-200 p-6 flex flex-col justify-between shadow-sm hover:border-[#00a3e0]/40 transition-all"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[10px] font-mono font-bold bg-blue-50 text-[#00a3e0] px-2 py-0.5 rounded border border-blue-200">
                    {v.provider}
                  </span>
                  <span className="text-xs font-medium text-gray-400">{v.category}</span>
                </div>

                <h3 className="text-xl font-bold text-[#0c3547] font-display">{v.name}</h3>
                <p className="text-xs font-semibold text-[#00a3e0] mt-0.5">{v.role}</p>
                <p className="text-xs text-gray-500 mt-1 font-mono">{v.lang}</p>

                <p className="text-sm text-gray-600 mt-3 leading-relaxed">{v.desc}</p>

                {/* Sample Quote Box */}
                <div className="mt-4 p-3 bg-gray-50 rounded-xl border border-gray-100 text-xs text-gray-700 italic">
                  "{v.sampleText}"
                </div>
              </div>

              {/* Action Buttons */}
              <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between">
                <button
                  onClick={() => handlePlaySample(v)}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-xs font-semibold text-gray-800 transition-colors"
                >
                  <span>{activePlayingId === v.id ? '🔊 Playing...' : '▶ Listen Sample'}</span>
                </button>

                <Link
                  href="/console"
                  className="text-xs font-bold text-[#0c3547] hover:text-[#00a3e0] transition-colors"
                >
                  Use in Call →
                </Link>
              </div>
            </div>
          ))}
        </div>
      </div>
    </PageShell>
  );
}

