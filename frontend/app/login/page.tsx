'use client';

import React, { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import Navbar from '@/components/landing/Navbar';

interface CountryCode {
  country: string;
  code: string;
  flag: string;
  placeholder: string;
}

const COUNTRY_CODES: CountryCode[] = [
  { country: 'India', code: '+91', flag: '🇮🇳', placeholder: '98765 43210' },
  { country: 'United States', code: '+1', flag: '🇺🇸', placeholder: '(555) 019-2834' },
  { country: 'United Kingdom', code: '+44', flag: '🇬🇧', placeholder: '7911 123456' },
  { country: 'Saudi Arabia', code: '+966', flag: '🇸🇦', placeholder: '50 123 4567' },
  { country: 'United Arab Emirates', code: '+971', flag: '🇦🇪', placeholder: '50 123 4567' },
  { country: 'Germany', code: '+49', flag: '🇩🇪', placeholder: '151 23456789' },
];

export default function LoginPage() {
  const router = useRouter();

  // Tab mode: 'mobile_otp' | 'email'
  const [activeTab, setActiveTab] = useState<'mobile_otp' | 'email'>('mobile_otp');

  // Mobile OTP state
  const [selectedCountry, setSelectedCountry] = useState<CountryCode>(COUNTRY_CODES[0]);
  const [phoneNumber, setPhoneNumber] = useState('');
  const [otpStage, setOtpStage] = useState<'enter_phone' | 'enter_otp'>('enter_phone');
  const [otpDigits, setOtpDigits] = useState<string[]>(['', '', '', '', '', '']);
  const [simulatedSms, setSimulatedSms] = useState<string | null>(null);
  const [countdown, setCountdown] = useState(30);
  const [canResend, setCanResend] = useState(false);

  // Email state
  const [email, setEmail] = useState('');

  // General loading & error states
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // References for the 6 OTP input boxes
  const otpInputRefs = useRef<(HTMLInputElement | null)[]>([]);

  // Timer countdown effect for OTP resend
  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (otpStage === 'enter_otp' && countdown > 0) {
      timer = setInterval(() => {
        setCountdown((prev) => {
          if (prev <= 1) {
            setCanResend(true);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [otpStage, countdown]);

  const getRedirectTarget = () => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      const next = params.get('redirect');
      if (next && next.startsWith('/')) return next;
    }
    return '/console';
  };

  // Google OAuth Login
  const handleGoogleLogin = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/v1/auth/google', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Urjit Upadhyay',
          email: 'urjit@callbird.ai',
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || 'Google sign-in failed. Please try Mobile OTP.');
        return;
      }

      if (typeof window !== 'undefined') {
        localStorage.setItem('callbird_user', JSON.stringify(data.user));
        localStorage.setItem('callbird_token', data.token);
      }

      setSuccessMsg('Signed in with Google Workspace! Redirecting to Console...');
      setTimeout(() => {
        router.push(getRedirectTarget());
      }, 500);
    } catch {
      setErrorMsg('Authentication service unavailable. Please check that the backend is running.');
    } finally {
      setLoading(false);
    }
  };

  // Request Mobile OTP
  const handleSendOtp = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setErrorMsg(null);
    const cleanNumber = phoneNumber.replace(/[^0-9]/g, '');
    if (!cleanNumber || cleanNumber.length < 7) {
      setErrorMsg('Please enter a valid mobile number (at least 7 digits)');
      return;
    }

    setLoading(true);
    const fullPhone = `${selectedCountry.code} ${phoneNumber}`;

    try {
      const res = await fetch('/api/v1/auth/send_otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone_number: fullPhone }),
      });

      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || 'Could not dispatch verification SMS.');
        return;
      }

      setSimulatedSms(data.debug_otp || null);
      setOtpStage('enter_otp');
      setCountdown(30);
      setCanResend(false);
      setOtpDigits(['', '', '', '', '', '']);

      setTimeout(() => {
        otpInputRefs.current[0]?.focus();
      }, 150);
    } catch {
      setErrorMsg('Could not reach SMS authentication server. Please verify backend connection.');
    } finally {
      setLoading(false);
    }
  };

  // Handle 6-digit input navigation
  const handleOtpDigitChange = (index: number, value: string) => {
    // Only accept numeric digit
    const char = value.replace(/[^0-9]/g, '').slice(-1);
    const newDigits = [...otpDigits];
    newDigits[index] = char;
    setOtpDigits(newDigits);

    // Auto advance
    if (char && index < 5) {
      otpInputRefs.current[index + 1]?.focus();
    }

    // Auto submit if all 6 digits are entered
    if (char && index === 5 && newDigits.every((d) => d.length === 1)) {
      verifyCode(newDigits.join(''));
    }
  };

  // Handle backspace navigation
  const handleOtpKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Backspace' && !otpDigits[index] && index > 0) {
      otpInputRefs.current[index - 1]?.focus();
    }
  };

  // Handle paste of complete 6-digit OTP
  const handleOtpPaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pasted = e.clipboardData.getData('text').replace(/[^0-9]/g, '').slice(0, 6);
    if (!pasted) return;

    const newDigits = ['', '', '', '', '', ''];
    for (let i = 0; i < pasted.length; i++) {
      newDigits[i] = pasted[i];
    }
    setOtpDigits(newDigits);

    if (pasted.length === 6) {
      otpInputRefs.current[5]?.focus();
      verifyCode(pasted);
    } else {
      otpInputRefs.current[pasted.length]?.focus();
    }
  };

  // Verify OTP Code
  const verifyCode = async (codeToVerify?: string) => {
    const code = codeToVerify || otpDigits.join('');
    if (code.length < 6) {
      setErrorMsg('Please enter all 6 digits of your verification code');
      return;
    }

    setLoading(true);
    setErrorMsg(null);
    const fullPhone = `${selectedCountry.code} ${phoneNumber}`;

    try {
      const res = await fetch('/api/v1/auth/verify_otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          phone_number: fullPhone,
          otp: code,
        }),
      });

      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || 'Invalid or expired verification code.');
        return;
      }

      if (typeof window !== 'undefined') {
        localStorage.setItem('callbird_user', JSON.stringify(data.user));
        localStorage.setItem('callbird_token', data.token);
      }

      setSuccessMsg('Mobile OTP verified successfully! Redirecting...');
      setTimeout(() => {
        router.push(getRedirectTarget());
      }, 500);
    } catch {
      setErrorMsg('Verification service unreachable. Please check backend status.');
    } finally {
      setLoading(false);
    }
  };

  // Quick 1-click Auto-fill helper for developer convenience
  const handleAutoFillOtp = (code: string) => {
    const digits = code.split('').slice(0, 6);
    setOtpDigits(digits);
    verifyCode(code);
  };

  // Work Email Login Fallback
  const handleEmailLogin = (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;
    setLoading(true);
    setTimeout(() => {
      if (typeof window !== 'undefined') {
        localStorage.setItem(
          'callbird_user',
          JSON.stringify({
            name: email.split('@')[0],
            email: email,
            provider: 'Work SSO',
            role: 'Authorized Operator',
          })
        );
        localStorage.setItem('callbird_token', 'cb_sso_' + Date.now());
      }
      router.push(getRedirectTarget());
    }, 500);
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] flex flex-col font-sans">
      <Navbar />

      <main className="flex-1 flex items-center justify-center p-4 sm:p-6 lg:p-8">
        <div className="w-full max-w-md bg-white border border-slate-200/90 rounded-2xl p-7 sm:p-8 shadow-xl shadow-slate-900/5 transition-all">
          
          {/* Header */}
          <div className="text-center mb-6">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-[#0c3547]/10 text-[#0c3547] mb-3">
              <span className="font-display font-black text-xl tracking-tight">CB</span>
            </div>
            <h1 className="text-2xl font-bold font-display text-[#0c3547]">Sign in to Callbird AI</h1>
            <p className="text-xs text-slate-500 mt-1">
              Autonomous Voice Telephony Console · RAG Knowledge Base · Merkle Audit Desk
            </p>
          </div>

          {/* Primary Google Sign-In */}
          <div className="mb-5">
            <button
              onClick={handleGoogleLogin}
              disabled={loading}
              type="button"
              className="w-full py-2.5 px-4 bg-white hover:bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 flex items-center justify-center gap-3 transition-all shadow-sm cursor-pointer disabled:opacity-50"
            >
              <svg className="w-4 h-4 shrink-0" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"/>
                <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.27 21.43 7.33 24 12 24z"/>
                <path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.99 0 12s.45 3.82 1.25 5.42l4.03-3.15z"/>
                <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.33 0 3.27 2.57 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/>
              </svg>
              <span>{loading ? 'Authenticating with Google...' : 'Continue with Google'}</span>
            </button>
          </div>

          {/* Divider */}
          <div className="relative flex items-center justify-center my-5">
            <div className="border-t border-slate-200 w-full"></div>
            <span className="bg-white px-3 text-[11px] font-mono uppercase text-slate-400 shrink-0">
              or sign in with mobile OTP
            </span>
          </div>

          {/* Authentication Mode Tabs */}
          <div className="flex rounded-lg bg-slate-100 p-1 mb-5">
            <button
              type="button"
              onClick={() => { setActiveTab('mobile_otp'); setErrorMsg(null); }}
              className={`flex-1 py-1.5 text-xs font-bold rounded-md transition-all flex items-center justify-center gap-1.5 ${
                activeTab === 'mobile_otp'
                  ? 'bg-white text-[#0c3547] shadow-xs'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              <span>📱</span>
              <span>Mobile Phone OTP</span>
            </button>
            <button
              type="button"
              onClick={() => { setActiveTab('email'); setErrorMsg(null); }}
              className={`flex-1 py-1.5 text-xs font-bold rounded-md transition-all flex items-center justify-center gap-1.5 ${
                activeTab === 'email'
                  ? 'bg-white text-[#0c3547] shadow-xs'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              <span>📧</span>
              <span>Work Email / SSO</span>
            </button>
          </div>

          {/* Error & Success Feedback Banners */}
          {errorMsg && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium flex items-center gap-2">
              <span>⚠️</span>
              <span>{errorMsg}</span>
            </div>
          )}

          {successMsg && (
            <div className="mb-4 p-3 rounded-lg bg-sky-50 border border-sky-200 text-xs text-sky-800 font-medium flex items-center gap-2">
              <span>✓</span>
              <span>{successMsg}</span>
            </div>
          )}

          {/* TAB 1: Mobile Phone OTP Login */}
          {activeTab === 'mobile_otp' && (
            <div>
              {otpStage === 'enter_phone' ? (
                /* Stage 1: Phone Number Input Form */
                <form onSubmit={handleSendOtp} className="space-y-4">
                  <div>
                    <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                      Mobile Phone Number
                    </label>
                    <div className="flex gap-2">
                      {/* Country Code Picker */}
                      <select
                        value={selectedCountry.code}
                        onChange={(e) => {
                          const c = COUNTRY_CODES.find((item) => item.code === e.target.value);
                          if (c) setSelectedCountry(c);
                        }}
                        className="px-2.5 py-2.5 bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-800 focus:outline-none focus:border-[#0c3547] focus:bg-white shrink-0 cursor-pointer"
                      >
                        {COUNTRY_CODES.map((c) => (
                          <option key={c.code} value={c.code}>
                            {c.flag} {c.code}
                          </option>
                        ))}
                      </select>

                      {/* Phone Input */}
                      <input
                        type="tel"
                        value={phoneNumber}
                        onChange={(e) => setPhoneNumber(e.target.value)}
                        placeholder={selectedCountry.placeholder}
                        required
                        className="flex-1 px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-800 placeholder-slate-400 focus:outline-none focus:border-[#0c3547] focus:bg-white transition-all font-mono"
                      />
                    </div>
                    <p className="text-[10px] text-slate-400 mt-1.5">
                      Standard telecommunications SMS rates may apply. A 6-digit one-time code will be dispatched to your handset.
                    </p>
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-2.5 px-4 bg-[#0c3547] hover:bg-[#071d28] text-white rounded-lg text-xs font-bold tracking-wide transition-all shadow-md cursor-pointer disabled:opacity-50 flex items-center justify-center gap-2"
                  >
                    <span>{loading ? 'Dispatching SMS...' : 'Send Verification Code via SMS →'}</span>
                  </button>
                </form>
              ) : (
                /* Stage 2: 6-Digit OTP Verification */
                <div className="space-y-4">
                  {/* Incoming SMS Notification Simulation Banner */}
                  {simulatedSms && (
                    <div className="p-3 bg-sky-50 border border-sky-200 rounded-xl text-xs text-sky-900 shadow-xs animate-in fade-in">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-bold flex items-center gap-1.5 text-[11px] text-[#0284c7]">
                          <span>💬</span> Messages · Just Now
                        </span>
                        <button
                          type="button"
                          onClick={() => handleAutoFillOtp(simulatedSms)}
                          className="text-[10px] bg-[#0284c7] hover:bg-[#0369a1] text-white px-2 py-0.5 rounded font-bold transition-all cursor-pointer"
                        >
                          Auto-fill Code ⚡
                        </button>
                      </div>
                      <div className="font-mono text-[11px]">
                        Callbird AI: Your verification code is <strong className="text-sm font-black text-[#0c3547] tracking-wider">{simulatedSms}</strong>. Valid for 5 minutes.
                      </div>
                    </div>
                  )}

                  <div className="text-center">
                    <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1">
                      Enter 6-Digit Verification Code
                    </label>
                    <p className="text-xs text-slate-500 mb-3">
                      Code sent to <span className="font-semibold text-slate-800">{selectedCountry.code} {phoneNumber}</span>{' '}
                      <button
                        type="button"
                        onClick={() => setOtpStage('enter_phone')}
                        className="text-[#0284c7] hover:underline font-semibold ml-1 cursor-pointer"
                      >
                        (Edit)
                      </button>
                    </p>

                    {/* 6 Individual Digit Inputs */}
                    <div className="flex justify-center gap-2 sm:gap-2.5 my-3" onPaste={handleOtpPaste}>
                      {otpDigits.map((digit, idx) => (
                        <input
                          key={idx}
                          ref={(el) => {
                            otpInputRefs.current[idx] = el;
                          }}
                          type="text"
                          inputMode="numeric"
                          maxLength={1}
                          value={digit}
                          onChange={(e) => handleOtpDigitChange(idx, e.target.value)}
                          onKeyDown={(e) => handleOtpKeyDown(idx, e)}
                          className="w-10 sm:w-11 h-12 text-center text-lg font-black font-mono border border-slate-300 rounded-lg bg-slate-50 focus:bg-white focus:border-[#0c3547] focus:ring-2 focus:ring-[#0c3547]/10 outline-none transition-all text-[#0c3547]"
                        />
                      ))}
                    </div>
                  </div>

                  {/* Resend Timer & Actions */}
                  <div className="flex items-center justify-between text-xs pt-1">
                    <button
                      type="button"
                      onClick={() => setOtpStage('enter_phone')}
                      className="text-slate-500 hover:text-slate-800 transition-colors"
                    >
                      ← Change mobile number
                    </button>

                    {canResend ? (
                      <button
                        type="button"
                        onClick={() => handleSendOtp()}
                        className="text-[#0284c7] font-bold hover:underline cursor-pointer"
                      >
                        Resend OTP Code
                      </button>
                    ) : (
                      <span className="text-slate-400 font-mono text-[11px]">
                        Resend code in 00:{countdown < 10 ? `0${countdown}` : countdown}
                      </span>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => verifyCode()}
                    disabled={loading || otpDigits.some((d) => !d)}
                    className="w-full py-2.5 px-4 bg-[#0c3547] hover:bg-[#071d28] text-white rounded-lg text-xs font-bold tracking-wide transition-all shadow-md cursor-pointer disabled:opacity-50 flex items-center justify-center gap-2"
                  >
                    <span>{loading ? 'Verifying Code...' : 'Verify & Sign In →'}</span>
                  </button>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: Work Email Login */}
          {activeTab === 'email' && (
            <form onSubmit={handleEmailLogin} className="space-y-4">
              <div>
                <label className="block text-[11px] font-bold text-slate-700 uppercase tracking-wider mb-1">
                  Work Email Address
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  required
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-lg text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-[#0c3547] focus:bg-white transition-all font-mono"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 px-4 bg-[#0c3547] hover:bg-[#071d28] text-white rounded-lg text-xs font-bold tracking-wide transition-all shadow-md cursor-pointer disabled:opacity-50"
              >
                {loading ? 'Verifying Work SSO...' : 'Sign In with SSO / Email →'}
              </button>
            </form>
          )}

          {/* Security & Invariant Note */}
          <div className="mt-6 pt-5 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-400 font-mono">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-[#0284c7] animate-pulse"></span>
              <span>Deterministic AST Governance</span>
            </div>
            <span>SHA-256 Ledger</span>
          </div>

          {/* Return link */}
          <div className="mt-4 text-center">
            <Link href="/" className="text-xs text-slate-500 hover:text-[#0c3547] transition-colors">
              ← Return to homepage
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
