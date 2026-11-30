'use client';

import { useState, useRef } from 'react';
import Link from 'next/link';

interface VoiceOption {
  id: string;
  name: string;
  lang: string;
  role: string;
  accent: string;
  sample: string;
  tag: string;
  badge: string;
  speechLang: string;
}

const SAMPLE_VOICES: VoiceOption[] = [
  {
    id: 'priya',
    name: 'Priya (प्रिया)',
    lang: 'Hindi / English',
    role: 'Customer Support',
    accent: 'Delhi CX · Bilingual',
    sample: 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?',
    tag: 'Sarvam Bulbul v3',
    badge: '★ Most Popular',
    speechLang: 'hi-IN',
  },
  {
    id: 'rachel',
    name: 'Rachel',
    lang: 'English (US)',
    role: 'Concierge & Scheduling',
    accent: 'Calm & Professional',
    sample: 'Hello! Thanks for calling Callbird Automotive Service. I can confirm your service slot is reserved for tomorrow at 10 AM.',
    tag: 'ElevenLabs Turbo',
    badge: 'Ultra Low Latency',
    speechLang: 'en-US',
  },
  {
    id: 'aarav',
    name: 'Aarav (आरव)',
    lang: 'Hindi / Hinglish',
    role: 'Rapid Dispatch',
    accent: 'Street-smart Logistics',
    sample: 'हाँजी सर, आपकी गाड़ी का टो-ट्रक 12 मिनट में आपकी लोकेशन पर पहुँच रहा है। ड्राइवर का नाम राजेश है।',
    tag: 'Sarvam Bulbul v3',
    badge: '8kHz Telephony',
    speechLang: 'hi-IN',
  },
  {
    id: 'adam',
    name: 'Adam',
    lang: 'English (US)',
    role: 'Claims & Warranty',
    accent: 'Deep & Authoritative',
    sample: 'I have verified your powertrain warranty claim #CW-8924. Your claim complies with all policy guidelines and has been approved.',
    tag: 'ElevenLabs Multilingual',
    badge: 'Deterministic Policy',
    speechLang: 'en-US',
  },
];

const QUICK_PROMPTS: Record<string, string[]> = {
  priya: [
    'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?',
    'आपकी बैटरी वारंटी 2026 तक पूरी तरह सुरक्षित है। क्या मैं आपकी शुक्रवार की सर्विस बुक कर दूँ?',
    'कॉलबर्ड एआई टेलीफोनी गेटवे 8kHz पर सक्रिय है। आपकी कॉल सुरक्षित रूप से रिकॉर्ड की जा रही है।',
  ],
  rachel: [
    'Hello! Thanks for calling Callbird Automotive Service. I can confirm your service slot is reserved for tomorrow at 10 AM.',
    'I have reviewed your BMW ConnectedDrive telemetry. All tire pressures are nominal at 36 PSI.',
    'Your policy ceiling is verified at $250. This transaction has been settled automatically.',
  ],
  aarav: [
    'हाँजी सर, आपकी गाड़ी का टो-ट्रक 12 मिनट में आपकी लोकेशन पर पहुँच रहा है। ड्राइवर का नाम राजेश है।',
    'आपकी लोकेशन मिल गई है। दिल्ली-मेरठ एक्सप्रेसवे पर सहायता टीम रास्ते में है।',
    'गाड़ी का इंजन ऑइल लेवल 12% पर है। नजदीकी ऑथराइज्ड सेंटर पर स्लॉट ब्लॉक कर दिया गया है।',
  ],
  adam: [
    'I have verified your powertrain warranty claim #CW-8924. Your claim complies with all policy guidelines and has been approved.',
    'Zero-trust policy validation complete. AST evaluation passed all 12 sovereign guardrails.',
    'Under enterprise warranty rule 4.2, loaner vehicle coverage is confirmed for 48 hours.',
  ],
};

export default function VoicePlaygroundSection() {
  const [selectedVoice, setSelectedVoice] = useState<VoiceOption>(SAMPLE_VOICES[0]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [customText, setCustomText] = useState(selectedVoice.sample);
  const [streamActive, setStreamActive] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const handleSelectVoice = (voice: VoiceOption) => {
    stopAllAudio();
    setSelectedVoice(voice);
    setCustomText(voice.sample);
  };

  const stopAllAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsPlaying(false);
    setStreamActive(false);
  };

  const handleTogglePlay = async () => {
    if (isPlaying) {
      stopAllAudio();
      return;
    }

    setIsPlaying(true);
    setStreamActive(true);

    const textToSpeak = customText.trim() || selectedVoice.sample;

    // 1. Play synthesized acoustic carrier / neural voice from live API
    let playedFromBackend = false;
    try {
      const apiUrl = typeof window !== 'undefined' && window.location.hostname === 'localhost'
        ? 'http://localhost:8000/api/v1/voice/synthesize'
        : '/api/v1/voice/synthesize';

      const resp = await fetch(apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          voice_id: selectedVoice.id,
          text: textToSpeak,
          telephony_native: true,
        }),
      });

      if (resp.ok) {
        const data = await resp.json();
        const b64Data = data.wav_base64 || data.audio_base64;
        if (b64Data) {
          const audio = new Audio(`data:audio/wav;base64,${b64Data}`);
          audioRef.current = audio;
          audio.onended = () => {
            if (!('speechSynthesis' in window) || !window.speechSynthesis.speaking) {
              setIsPlaying(false);
              setStreamActive(false);
            }
          };
          audio.onerror = () => {
            // Audio container error fallback
          };
          await audio.play().catch(() => {});
          playedFromBackend = true;
        }
      }
    } catch (e) {
      console.warn('Backend audio synthesis unreachable, utilizing browser voice engine...', e);
    }

    // 2. Browser Speech Synthesis for crystal-clear natural phonetic pronunciation
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(textToSpeak);
      utterance.lang = selectedVoice.speechLang;
      utterance.rate = 1.0;
      utterance.pitch = selectedVoice.id === 'priya' || selectedVoice.id === 'rachel' ? 1.08 : 0.95;

      // Select matching browser voice if present
      const voices = window.speechSynthesis.getVoices();
      const matching = voices.find((v) => v.lang.startsWith(selectedVoice.speechLang.slice(0, 2)));
      if (matching) utterance.voice = matching;

      utterance.onend = () => {
        setIsPlaying(false);
        setStreamActive(false);
      };
      utterance.onerror = () => {
        setIsPlaying(false);
        setStreamActive(false);
      };

      window.speechSynthesis.speak(utterance);
    } else if (!playedFromBackend) {
      setTimeout(() => {
        setIsPlaying(false);
        setStreamActive(false);
      }, 3500);
    }
  };

  const prompts = QUICK_PROMPTS[selectedVoice.id] || [];

  return (
    <section className="bg-slate-50/60 py-20 sm:py-24 border-t border-slate-200/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto mb-12">
          <p className="text-xs uppercase tracking-wider font-semibold text-[#0284c7] bg-sky-50 border border-sky-200/70 px-3.5 py-1 rounded-full inline-block mb-3 font-mono">
            Interactive Voice Console
          </p>
          <h2 className="text-[#0c3547] text-3xl sm:text-4xl md:text-5xl font-bold leading-tight font-display">
            Hear the difference.
            <br />
            Natural voice with zero jitter.
          </h2>
          <p className="text-slate-600 text-sm sm:text-base mt-4">
            Test any of our 14 native production voices across languages, telephony profiles, and deterministic guardrails.
          </p>
        </div>

        {/* Voice Selector Tabs */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 max-w-4xl mx-auto mb-6">
          {SAMPLE_VOICES.map((voice) => {
            const isSelected = selectedVoice.id === voice.id;
            return (
              <button
                key={voice.id}
                onClick={() => handleSelectVoice(voice)}
                className={`p-4 rounded-xl text-left transition-all border ${
                  isSelected
                    ? 'border-[#0c3547] bg-[#0c3547] text-white shadow-md'
                    : 'border-slate-200 bg-white hover:border-slate-300 text-slate-800'
                }`}
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span
                    className={`text-[11px] font-semibold px-2 py-0.5 rounded font-mono ${
                      isSelected
                        ? 'bg-white/20 text-white'
                        : 'bg-sky-50 text-sky-800 border border-sky-200/60'
                    }`}
                  >
                    {voice.badge}
                  </span>
                </div>
                <div className="font-bold text-base mt-2">{voice.name}</div>
                <div className={`text-xs mt-1 ${isSelected ? 'text-sky-100' : 'text-slate-500'}`}>
                  {voice.lang}
                </div>
              </button>
            );
          })}
        </div>

        {/* Interactive Preview Console Card - Crisp Blue & White Styling */}
        <div className="max-w-4xl mx-auto bg-white border border-slate-200/90 rounded-2xl p-6 sm:p-8 shadow-sm">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-100">
            <div>
              <div className="flex items-center gap-2.5">
                <h3 className="text-[#0c3547] font-bold text-xl font-display">{selectedVoice.name}</h3>
                <span className="text-xs font-semibold text-[#0284c7] bg-sky-50 border border-sky-200/70 px-2.5 py-0.5 rounded-full font-mono">
                  {selectedVoice.tag}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1 font-medium">
                {selectedVoice.role} • {selectedVoice.accent}
              </p>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={handleTogglePlay}
                className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#0c3547] text-white rounded-lg text-sm font-semibold hover:bg-[#071324] transition-all shadow-sm active:scale-[0.98]"
              >
                {isPlaying ? (
                  <>
                    <span className="relative flex h-2.5 w-2.5">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-500"></span>
                    </span>
                    Stop Audio
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4 fill-current text-white" viewBox="0 0 24 24">
                      <path d="M8 5v14l11-7z" />
                    </svg>
                    Play Sample
                  </>
                )}
              </button>
              <Link
                href="/console"
                className="text-xs text-[#0284c7] hover:text-[#0c3547] font-semibold transition-colors flex items-center gap-1 group"
              >
                <span>Open Full Voice Studio</span>
                <span className="group-hover:translate-x-0.5 transition-transform">→</span>
              </Link>
            </div>
          </div>

          {/* Sample Text Editor */}
          <div className="pt-6">
            <div className="flex items-center justify-between mb-2">
              <label className="block text-xs font-bold text-slate-500 uppercase tracking-wider font-mono">
                Transcript / Prompt Text:
              </label>
              <span className="text-[11px] text-slate-400 font-mono">
                {customText.length} characters
              </span>
            </div>
            <textarea
              value={customText}
              onChange={(e) => setCustomText(e.target.value)}
              rows={3}
              className="w-full bg-slate-50/50 border border-slate-200 rounded-xl p-4 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-[#0284c7]/20 focus:border-[#0284c7] transition-all font-sans"
              placeholder="Type any message to synthesize..."
            />

            {/* Quick Sample Prompts */}
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="text-[11px] text-slate-400 font-semibold uppercase font-mono">Try:</span>
              {prompts.map((p, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    stopAllAudio();
                    setCustomText(p);
                  }}
                  className="text-xs px-2.5 py-1 rounded-md bg-slate-100 hover:bg-sky-50 text-slate-700 hover:text-[#0284c7] border border-slate-200/80 transition-colors text-left truncate max-w-[280px]"
                  title={p}
                >
                  "{p.slice(0, 36)}..."
                </button>
              ))}
            </div>

            {/* Audio visualization indicator with animated blue equalizer */}
            {streamActive && (
              <div className="mt-4 flex items-center justify-between gap-3 text-xs text-[#0284c7] font-medium bg-sky-50/90 border border-sky-200/60 px-4 py-2.5 rounded-xl">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-[#0284c7] animate-pulse"></span>
                  <span className="font-semibold">Telephony Audio Stream Active</span>
                  <span className="text-slate-400 font-mono text-[11px]">(8kHz μ-law / 24kHz PCM)</span>
                </div>
                {/* Visualizer bars */}
                <div className="flex items-end gap-1 h-4">
                  <span className="w-1 bg-[#0284c7] rounded-full animate-[bounce_0.6s_ease-in-out_infinite] h-3"></span>
                  <span className="w-1 bg-[#0284c7] rounded-full animate-[bounce_0.8s_ease-in-out_infinite] h-4"></span>
                  <span className="w-1 bg-[#0284c7] rounded-full animate-[bounce_0.5s_ease-in-out_infinite] h-2"></span>
                  <span className="w-1 bg-[#0284c7] rounded-full animate-[bounce_0.7s_ease-in-out_infinite] h-4"></span>
                  <span className="w-1 bg-[#0284c7] rounded-full animate-[bounce_0.6s_ease-in-out_infinite] h-3"></span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
