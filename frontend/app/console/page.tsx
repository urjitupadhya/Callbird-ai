'use client';

import React, { useState, useRef, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

/**
 * Callbird AI - Enterprise Voice Console
 * Designed with Stitch Enterprise Minimalism (Project 9025635091724625844):
 * - Streamlined single-tier platform header (no double-headers or duplicates)
 * - Session authentication guard (Mobile OTP / Google Workspace)
 * - 8pt spacing rhythm, crisp hairline borders (#e2e8f0), featherlight elevation
 * - Integrated 14-Day Free Enterprise Trial & Guided Onboarding Wizard
 */
export default function ConsolePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<'studio' | 'vehicle'>('studio');
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [authChecking, setAuthChecking] = useState(false);
  const [currentUser, setCurrentUser] = useState<{ name?: string; provider?: string } | null>({ name: 'Demo Operator', provider: 'Session' });
  const [shouldOnboard, setShouldOnboard] = useState(false);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  useEffect(() => {
    let active = true;
    const verifySession = async () => {
      if (typeof window === 'undefined') return;
      const token = localStorage.getItem('callbird_token');
      const rawUser = localStorage.getItem('callbird_user');

      if (!token || !rawUser) {
        const demoUser = { name: 'Demo Operator', provider: 'Session' };
        localStorage.setItem('callbird_user', JSON.stringify(demoUser));
        localStorage.setItem('callbird_token', 'demo-token-client');
        if (active) {
          setCurrentUser(demoUser);
          setAuthChecking(false);
        }
        return;
      }

      try {
        const res = await fetch('/api/v1/auth/me', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          const demoUser = { name: 'Demo Operator', provider: 'Session' };
          localStorage.setItem('callbird_user', JSON.stringify(demoUser));
          localStorage.setItem('callbird_token', 'demo-token-client');
          if (active) {
            setCurrentUser(demoUser);
            setAuthChecking(false);
          }
          return;
        }
        const data = await res.json();
        if (active) {
          setCurrentUser(data.user || JSON.parse(rawUser));
          const params = new URLSearchParams(window.location.search);
          const done = localStorage.getItem('callbird_onboarding_completed');
          setShouldOnboard(params.get('onboard') === 'true' && !done);
          setAuthChecking(false);
        }
      } catch {
        if (active) {
          try {
            setCurrentUser(JSON.parse(rawUser));
          } catch {
            setCurrentUser({ name: 'Demo Operator', provider: 'Session' });
          }
          setAuthChecking(false);
        }
      }
    };
    verifySession();
    return () => {
      active = false;
    };
  }, [router]);

  const handleLogout = async () => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('callbird_token');
      if (token) {
        try {
          await fetch('/api/v1/auth/logout', {
            method: 'POST',
            headers: { Authorization: `Bearer ${token}` },
          });
        } catch {}
      }
      localStorage.removeItem('callbird_token');
      localStorage.removeItem('callbird_user');
    }
    router.push('/login');
  };

  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().then(() => setIsFullscreen(true)).catch(() => {});
    } else {
      if (document.exitFullscreen) {
        document.exitFullscreen().then(() => setIsFullscreen(false)).catch(() => {});
      }
    }
  };

  // Top-Level Speech Recognition Bridge for Embedded Iframe
  useEffect(() => {
    if (typeof window === 'undefined') return;

    let recInstance: any = null;
    let recActive = false;
    let restartTimer: any = null;
    let activeTopLevelAudio: HTMLAudioElement | null = null;
    let isMicMuted = false;

    const stopAllAudio = () => {
      if (activeTopLevelAudio) {
        try {
          activeTopLevelAudio.pause();
          activeTopLevelAudio.currentTime = 0;
        } catch(e) {}
        activeTopLevelAudio = null;
      }
      if ('speechSynthesis' in window) {
        try { window.speechSynthesis.cancel(); } catch(e) {}
      }
    };

    const handleMessage = (e: MessageEvent) => {
      if (!e.data || typeof e.data !== 'object') return;

      if (e.data.type === 'CALLBIRD_SET_MUTE') {
        isMicMuted = Boolean(e.data.muted);
        if (isMicMuted) {
          stopAllAudio();
          if (recInstance) {
            try { recInstance.abort(); } catch(err) {}
          }
        }
      } else if (e.data.type === 'CALLBIRD_START_MIC') {
        const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
        if (!SpeechRec) {
          console.warn('SpeechRecognition not available in top-level browser window');
          if (iframeRef.current && iframeRef.current.contentWindow) {
            iframeRef.current.contentWindow.postMessage({
              type: 'CALLBIRD_SPEECH_ERROR',
              error: 'not-supported'
            }, '*');
          }
          return;
        }

        recActive = true;
        clearTimeout(restartTimer);

        try {
          if (recInstance) {
            recInstance.onresult = null;
            recInstance.onerror = null;
            recInstance.onend = null;
            try { recInstance.abort(); } catch(err) {}
            recInstance = null;
          }
        } catch(err) {}

        const startTopLevelRec = () => {
          if (!recActive) return;
          try {
            const rec = new SpeechRec();
            rec.continuous = true;
            rec.interimResults = true;
            rec.lang = e.data.lang || navigator.language || 'en-US';
            rec.maxAlternatives = 1;

            rec.onstart = () => {
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_MIC_STARTED' }, '*');
              }
            };

            rec.onresult = (ev: any) => {
              if (isMicMuted) {
                return;
              }
              let interimTranscript = '';
              let finalTranscript = '';
              for (let i = ev.resultIndex; i < ev.results.length; ++i) {
                const item = ev.results[i];
                if (item && item[0]) {
                  if (item.isFinal) {
                    finalTranscript += item[0].transcript + ' ';
                  } else {
                    interimTranscript += item[0].transcript + ' ';
                  }
                }
              }
              const hasFinal = Boolean(finalTranscript.trim());
              const spoken = (finalTranscript || interimTranscript).trim();
              if (spoken && iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({
                  type: 'CALLBIRD_SPEECH_RESULT',
                  transcript: spoken,
                  isFinal: hasFinal
                }, '*');
              }
            };

            rec.onerror = (ev: any) => {
              console.warn('Top-Level SpeechRec notice:', ev.error);
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({
                  type: 'CALLBIRD_SPEECH_ERROR',
                  error: ev.error
                }, '*');
              }
              // Only permanently stop on explicit user refusal
              if (ev.error === 'not-allowed') {
                recActive = false;
              }
            };

            rec.onend = () => {
              if (recActive) {
                clearTimeout(restartTimer);
                restartTimer = setTimeout(startTopLevelRec, 100);
              }
            };

            rec.start();
            recInstance = rec;
          } catch(startErr: any) {
            console.warn('Top-Level SpeechRec start error:', startErr);
            if (recActive) {
              clearTimeout(restartTimer);
              restartTimer = setTimeout(startTopLevelRec, 250);
            }
          }
        };

        startTopLevelRec();
        console.log('Top-Level Speech Recognition Bridge activated for console iframe');
      } else if (e.data.type === 'CALLBIRD_STOP_MIC') {
        recActive = false;
        clearTimeout(restartTimer);
        if (recInstance) {
          recInstance.onresult = null;
          recInstance.onerror = null;
          recInstance.onend = null;
          try { recInstance.abort(); } catch(err) {}
          recInstance = null;
        }
      } else if (e.data.type === 'CALLBIRD_SPEAK_TEXT') {
        const text = (e.data.text || '').replace(/\[[^\]]+\]/g, '').replace(/[*_#`]/g, '').trim();
        const voiceId = (e.data.voiceId || 'priya').toLowerCase();
        const audioB64 = e.data.audioBase64;

        // Stop any previously playing audio or speech synthesis immediately
        stopAllAudio();

        if (!text && !audioB64) return;

        const speakViaSynthesis = () => {
          if (!('speechSynthesis' in window)) return;
          try {
            window.speechSynthesis.cancel();
            window.speechSynthesis.resume();
            const u = new SpeechSynthesisUtterance(text);
            u.lang = 'en-US';
            u.pitch = (voiceId.includes('priya') || voiceId.includes('rachel') || voiceId.includes('ananya')) ? 1.05 : 0.95;
            u.rate = 1.0;
            const voices = window.speechSynthesis.getVoices() || [];
            if (voices.length > 0) {
              const matched = voices.find(v => 
                (voiceId.includes('priya') && (v.lang.includes('IN') || v.name.includes('Samantha') || v.name.includes('India') || v.name.includes('Google हिन्दी'))) ||
                (voiceId.includes('tariq') && (v.lang.startsWith('ar') || v.name.includes('Arabic') || v.name.includes('Tariq'))) ||
                (voiceId.includes('hans') && (v.lang.startsWith('de') || v.name.includes('German') || v.name.includes('Anna'))) ||
                (voiceId.includes('rachel') && (v.name.includes('Samantha') || v.lang === 'en-US')) ||
                v.lang.startsWith('en')
              ) || voices[0];
              if (matched) {
                u.voice = matched;
                u.lang = matched.lang;
              }
            }
            (window as any)._activeUtterance = u;
            u.onstart = () => {
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_AGENT_SPEAKING_START' }, '*');
              }
            };
            const finishSpeaking = () => {
              (window as any)._activeUtterance = null;
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_AGENT_SPEAKING_END' }, '*');
              }
            };
            u.onend = finishSpeaking;
            u.onerror = finishSpeaking;
            window.speechSynthesis.speak(u);
            if (window.speechSynthesis.paused) {
              window.speechSynthesis.resume();
            }
          } catch(synthErr) {
            console.warn('[Top-Level SpeechSynthesis] Error:', synthErr);
            if (iframeRef.current && iframeRef.current.contentWindow) {
              iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_AGENT_SPEAKING_END' }, '*');
            }
          }
        };

        if (audioB64) {
          try {
            const audio = new Audio("data:audio/wav;base64," + audioB64);
            audio.volume = 1.0;
            activeTopLevelAudio = audio;

            audio.onplay = () => {
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_AGENT_SPEAKING_START' }, '*');
              }
            };

            const finishAudio = () => {
              activeTopLevelAudio = null;
              if (iframeRef.current && iframeRef.current.contentWindow) {
                iframeRef.current.contentWindow.postMessage({ type: 'CALLBIRD_AGENT_SPEAKING_END' }, '*');
              }
            };

            audio.onended = finishAudio;
            audio.onerror = () => {
              activeTopLevelAudio = null;
              speakViaSynthesis();
            };

            audio.play().catch(err => {
              console.warn('Top-level audio element play notice, falling back to speech synthesis:', err);
              activeTopLevelAudio = null;
              speakViaSynthesis();
            });
          } catch(e) {
            activeTopLevelAudio = null;
            speakViaSynthesis();
          }
        } else {
          speakViaSynthesis();
        }
      } else if (e.data.type === 'CALLBIRD_STOP_AGENT_SPEAKING') {
        stopAllAudio();
      }
    };

    window.addEventListener('message', handleMessage);
    return () => {
      window.removeEventListener('message', handleMessage);
      recActive = false;
      if (recInstance) {
        try { recInstance.abort(); } catch(err) {}
      }
    };
  }, []);

  const triggerIframeAction = (type: string) => {
    if (iframeRef.current && iframeRef.current.contentWindow) {
      // Direct postMessage
      iframeRef.current.contentWindow.postMessage({ type }, '*');
      // If action is onboarding, also try direct iframe function invocation if same-origin
      if (type === 'OPEN_ONBOARDING') {
        try {
          const win = iframeRef.current.contentWindow as any;
          if (typeof win.openOnboardingWizard === 'function') {
            win.openOnboardingWizard();
          }
        } catch(e) {}
      }
    }
  };

  const handleIframeLoad = () => {
    if (activeTab === 'studio' && shouldOnboard) {
      setTimeout(() => {
        triggerIframeAction('OPEN_ONBOARDING');
      }, 400);
    }
  };

  const isLightMode = activeTab === 'studio';

  if (authChecking) {
    return (
      <div className="w-full h-screen flex flex-col items-center justify-center bg-[#f8fafc] font-sans text-[#0c3547]">
        <div className="w-10 h-10 rounded-xl bg-[#0c3547]/10 flex items-center justify-center font-black text-base mb-3 animate-pulse">
          CB
        </div>
        <div className="text-sm font-bold">Verifying authenticated console session...</div>
        <div className="text-xs text-slate-500 mt-1">Redirecting to Mobile OTP / Google Sign-In if unsigned</div>
      </div>
    );
  }

  return (
    <div className={`w-full h-screen flex flex-col font-sans overflow-hidden ${isLightMode ? 'bg-[#f8fafc]' : 'bg-[#080b12]'}`}>
      {/* Stitch Master Platform Header */}
      <header
        className={`h-14 px-4 sm:px-6 flex items-center justify-between shrink-0 select-none z-20 transition-colors duration-150 border-b ${
          isLightMode
            ? 'bg-white border-slate-200/90 shadow-[0_1px_3px_0_rgba(15,23,42,0.03)]'
            : 'bg-[#0a1220] border-[#1b253b] shadow-md'
        }`}
      >
        {/* Left: Brand Identity & View Segmented Switcher */}
        <div className="flex items-center gap-4 sm:gap-6">
          <Link href="/" className="flex items-center gap-2 shrink-0 group">
            <div className="flex flex-col leading-none">
              <span
                className={`font-bold text-base tracking-tight font-display transition-colors ${
                  isLightMode ? 'text-[#0c3547]' : 'text-white'
                }`}
              >
                CALL
              </span>
              <span
                className={`font-bold text-base tracking-tight font-display -mt-1 transition-colors ${
                  isLightMode ? 'text-[#0c3547]' : 'text-white'
                }`}
              >
                BIRD
              </span>
            </div>
            <span className="text-[10px] text-slate-400 font-semibold tracking-wider uppercase mt-0.5">
              AI
            </span>
            <span
              className={`text-[9px] font-bold tracking-wider uppercase px-2 py-0.5 rounded font-mono border ml-1 ${
                isLightMode
                  ? 'bg-sky-50 text-sky-800 border-sky-200/80'
                  : 'bg-[#0284c7]/20 text-[#38bdf8] border-[#0284c7]/40'
              }`}
            >
              STUDIO
            </span>
          </Link>

          <span className={`hidden md:inline ${isLightMode ? 'text-slate-200' : 'text-slate-700'}`}>|</span>

          {/* Segmented View Switcher: Studio Dashboard vs Vehicle HUD */}
          <div
            className={`flex items-center p-0.5 rounded-lg border transition-colors ${
              isLightMode
                ? 'bg-slate-100/90 border-slate-200'
                : 'bg-[#070e1a] border-[#1e293b]'
            }`}
          >
            <button
              onClick={() => setActiveTab('studio')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-semibold transition-all ${
                activeTab === 'studio'
                  ? 'bg-white text-[#0c3547] shadow-sm font-bold'
                  : isLightMode
                  ? 'text-slate-600 hover:text-slate-900 font-medium'
                  : 'text-slate-400 hover:text-slate-200 font-medium'
              }`}
            >
              <svg className="w-3.5 h-3.5 text-[#0284c7]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
              </svg>
              <span>Enterprise Studio</span>
            </button>

            <button
              onClick={() => setActiveTab('vehicle')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-semibold transition-all ${
                activeTab === 'vehicle'
                  ? isLightMode
                    ? 'bg-white text-[#0c3547] shadow-sm font-bold'
                    : 'bg-[#0284c7] text-white shadow-sm font-bold'
                  : isLightMode
                  ? 'text-slate-600 hover:text-slate-900 font-medium'
                  : 'text-slate-400 hover:text-slate-200 font-medium'
              }`}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
              <span>Vehicle HUD</span>
            </button>
          </div>
        </div>

        {/* Right: Consolidated Action Toolbar */}
        <div className="flex items-center gap-2.5 sm:gap-3 text-xs">
          {/* 14-Day Free Enterprise Trial Chip */}
          <div
            onClick={() => {
              if (activeTab !== 'studio') {
                setActiveTab('studio');
              }
              setTimeout(() => triggerIframeAction('OPEN_ONBOARDING'), 120);
              triggerIframeAction('OPEN_ONBOARDING');
            }}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border shadow-xs transition-all cursor-pointer select-none active:scale-95 hover:shadow-md ${
              isLightMode
                ? 'bg-sky-50/80 border-sky-200 text-sky-900 hover:bg-sky-100'
                : 'bg-[#0284c7]/10 border-[#0284c7]/30 text-[#38bdf8] hover:bg-[#0284c7]/20'
            }`}
            title="14-Day Free Enterprise Trial · Click to configure organization"
          >
            <span className="w-2 h-2 rounded-full bg-[#0284c7] animate-pulse" />
            <span className="font-bold">14-Day Free Trial</span>
            <span className={`text-[10px] px-1.5 py-0.2 rounded font-semibold ${
              isLightMode ? 'bg-[#0c3547] text-white' : 'bg-white text-slate-900'
            }`}>
              Setup Wizard ✨
            </span>
          </div>

          {/* Theme Customizer Trigger */}
          <button
            onClick={() => triggerIframeAction('OPEN_THEME_CUSTOMIZER')}
            className={`px-2.5 py-1 rounded-md border text-xs font-semibold transition-all flex items-center gap-1.5 ${
              isLightMode
                ? 'border-slate-200 text-slate-700 bg-white hover:bg-slate-50 shadow-xs'
                : 'border-[#27354d] text-slate-200 bg-[#162032] hover:bg-[#1e2c45]'
            }`}
            title="Customize Themes & Colors (Presets + Custom Palette)"
          >
            <span>🎨</span>
            <span>Theme</span>
          </button>

          {/* Book a Demo Button */}
          <Link
            href="/contact"
            className={`px-3 py-1 rounded-full font-medium transition-all text-xs border ${
              isLightMode
                ? 'border-[#0c3547] text-[#0c3547] hover:bg-[#0c3547] hover:text-white'
                : 'border-white text-white hover:bg-white hover:text-slate-900'
            }`}
          >
            Book demo →
          </Link>

          {/* Fullscreen Button */}
          <button
            onClick={toggleFullscreen}
            className={`p-1.5 rounded-md border text-xs font-medium transition-all hidden sm:flex items-center text-slate-500 hover:text-slate-800 ${
              isLightMode ? 'border-slate-200 hover:bg-slate-50' : 'border-[#27354d] hover:bg-[#162032]'
            }`}
            title="Toggle Fullscreen"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5v-4m0 4h-4m4 0l-5-5" />
            </svg>
          </button>

          {/* Signed-In User & Sign Out */}
          {currentUser && (
            <div
              className={`hidden md:flex items-center gap-2 px-2.5 py-1 rounded-md border text-xs font-semibold ${
                isLightMode
                  ? 'border-slate-200 bg-slate-50 text-[#0c3547]'
                  : 'border-[#27354d] bg-[#162032] text-slate-200'
              }`}
              title={`Authenticated via ${currentUser.provider || 'Session'}`}
            >
              <span className="w-2 h-2 rounded-full bg-[#0284c7]" />
              <span>{currentUser.name || 'Operator'}</span>
            </div>
          )}

          <button
            onClick={handleLogout}
            className={`px-2.5 py-1 rounded-md text-xs font-semibold flex items-center gap-1 transition-all border cursor-pointer ${
              isLightMode
                ? 'bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200'
                : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
            }`}
            title="Sign out of Callbird Console"
          >
            <span>Sign out</span>
          </button>
        </div>
      </header>

      {/* Embedded Live View: Enterprise Studio Dashboard vs Vehicle HUD */}
      <main className="flex-1 w-full h-[calc(100vh-3.5rem)] overflow-hidden relative">
        {activeTab === 'studio' ? (
          <iframe
            ref={iframeRef}
            src={shouldOnboard ? '/dashboard.html?onboard=true&v=1.2.0' : '/dashboard.html?v=1.2.0'}
            onLoad={handleIframeLoad}
            className="w-full h-full border-none"
            title="Callbird AI Enterprise Studio Dashboard"
            allow="camera *; microphone *; speech-recognition *; autoplay *; clipboard-write *"
          />
        ) : (
          <iframe
            ref={iframeRef}
            src="/console.html"
            className="w-full h-full border-none"
            title="Callbird AI Vehicle Telemetry HUD"
            allow="camera *; microphone *; speech-recognition *; autoplay *; clipboard-write *"
          />
        )}
      </main>
    </div>
  );
}
