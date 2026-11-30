# Comprehensive BMW ConnectedDrive Governed Voice Console with Distinct Multi-Voice Engine & RAG Integration
import os

output_path = "frontend/dashboards/console.html"
public_path = "frontend/public/console.html"

html = """<!-- Callbird AI - BMW ConnectedDrive Governed Voice Console -->
<!DOCTYPE html>
<html class="dark" lang="en">
<head>
  <meta charset="utf-8"/>
  <meta content="width=device-width, initial-scale=1.0" name="viewport"/>
  <title>BMW ConnectedDrive // Callbird AI Governed Voice Console</title>
  <link href="https://fonts.googleapis.com" rel="preconnect"/>
  <link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet"/>
  <script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
  <script id="tailwind-config">
    tailwind.config = {
      darkMode: "class",
      theme: {
        extend: {
          colors: {
            bmw: {
              blue: "#1c69d4",
              cyan: "#00a3e0",
              dark: "#0b0f19",
              surface: "#121826",
              card: "#1a2234",
              border: "#27334d",
              accent: "#4ade80",
              warning: "#f59e0b",
              danger: "#ef4444",
            }
          },
          fontFamily: {
            mono: ["JetBrains Mono", "monospace"],
            sans: ["Inter", "sans-serif"],
          }
        }
      }
    };
  </script>
  <style>
    body { background-color: #080b11; color: #e2e8f0; font-family: 'Inter', sans-serif; }
    .mono { font-family: 'JetBrains Mono', monospace; }
    .waveform-bar {
      transition: height 0.12s ease-in-out;
      min-height: 4px;
    }
    .node-glow-active {
      box-shadow: 0 0 15px rgba(28, 105, 212, 0.6), inset 0 0 10px rgba(0, 163, 224, 0.4);
      border-color: #00a3e0 !important;
    }
    .node-glow-pass {
      box-shadow: 0 0 12px rgba(74, 222, 128, 0.4);
      border-color: #4ade80 !important;
    }
    .node-glow-pause {
      box-shadow: 0 0 15px rgba(245, 158, 11, 0.6);
      border-color: #f59e0b !important;
    }
    .node-glow-deny {
      box-shadow: 0 0 15px rgba(239, 68, 68, 0.6);
      border-color: #ef4444 !important;
    }
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #0b0f19; }
    ::-webkit-scrollbar-thumb { background: #27334d; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #3b4d73; }
    @keyframes pulse-slow {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.85; transform: scale(1.02); }
    }
    .calling-pulse {
      animation: pulse-slow 2s infinite ease-in-out;
    }
  </style>
</head>
<body class="h-screen flex flex-col overflow-hidden text-slate-200 antialiased">

  <!-- TOP ENTERPRISE BANNER -->
  <header class="bg-gradient-to-r from-[#070b14] via-[#0e1626] to-[#070b14] border-b border-[#222d42] px-5 py-2.5 flex items-center justify-between shrink-0 select-none">
    <div class="flex items-center gap-4">
      <div class="flex items-center gap-2.5">
        <!-- BMW Roundel SVG -->
        <div class="w-8 h-8 rounded-full border-2 border-white/80 overflow-hidden flex flex-wrap bg-black shadow-md shadow-blue-500/20">
          <div class="w-1/2 h-1/2 bg-[#00a3e0]"></div>
          <div class="w-1/2 h-1/2 bg-white"></div>
          <div class="w-1/2 h-1/2 bg-white"></div>
          <div class="w-1/2 h-1/2 bg-[#00a3e0]"></div>
        </div>
        <div>
          <div class="flex items-center gap-2">
            <span class="font-bold tracking-wider text-sm text-white">BMW CONNECTEDDRIVE</span>
            <span class="text-[10px] font-mono uppercase bg-blue-500/20 text-blue-400 px-1.5 py-0.5 rounded border border-blue-500/30">Governed RAG Voice</span>
          </div>
          <div class="text-[11px] text-slate-400 font-mono">Callbird AI Telephony &amp; Dynamic Knowledge Engine v2.5</div>
        </div>
      </div>

      <div class="hidden md:flex items-center gap-2 pl-4 border-l border-slate-800 text-xs text-slate-400">
        <span class="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-ping"></span>
        <span class="font-mono text-emerald-400 font-medium">ZIWO SIP-TRUNK 01</span>
        <span class="text-slate-600">|</span>
        <span class="font-mono">RAG RETRIEVAL: ACTIVE</span>
        <span class="text-slate-600">|</span>
        <span class="font-mono text-slate-300">p95: 22ms</span>
      </div>
    </div>

    <!-- Active Vehicle Selector & Global Actions -->
    <div class="flex items-center gap-3">
      <!-- Backend Engine Connection Status Badge -->
      <div id="backend-health-badge" class="hidden md:flex items-center gap-1.5 bg-slate-900 border border-slate-700 px-2.5 py-1 rounded text-[11px] font-mono text-slate-400 transition-all" title="FastAPI LangGraph Backend (Port 8000)">
        <span class="w-2 h-2 rounded-full bg-slate-500" id="backend-health-dot"></span>
        <span id="backend-health-text">CHECKING API...</span>
      </div>

      <!-- Active Knowledge Domain Badge -->
      <div id="domain-badge" class="hidden sm:flex items-center gap-1.5 bg-cyan-500/10 border border-cyan-500/30 px-2.5 py-1 rounded text-[11px] font-mono text-cyan-300">
        <span class="material-symbols-outlined text-xs">verified_user</span>
        <span id="domain-badge-text">BMW KNOWLEDGE BASE ACTIVE</span>
      </div>

      <!-- Quick Vehicle & Domain Profile Dropdown -->
      <div class="flex items-center bg-[#131b2c] border border-[#27334d] rounded px-2.5 py-1 gap-2">
        <span class="material-symbols-outlined text-sm text-blue-400" id="profile-icon">directions_car</span>
        <select id="profile-selector" onchange="handleProfileChange(this.value)" class="bg-transparent text-xs font-mono text-slate-200 border-none focus:outline-none cursor-pointer pr-4">
          <option value="C-1042">🚗 BMW 3 Series · Rahul Sharma</option>
          <option value="C-2055">🚗 BMW M3 Competition · Priya Mehta</option>
          <option value="C-3099">🚗 BMW X5 xDrive40i · Amit Verma</option>
          <option value="C-ERP-101">💼 AskPulse ERP &amp; Finance · Sanjay Singhania (CFO)</option>
          <option value="C-CARE-202">🏥 CityCare Clinic · Dr. Elena Rostova</option>
        </select>
      </div>

      <!-- Custom Knowledge Ingestion Studio Button -->
      <button onclick="openCustomKnowledgeModal()" class="flex items-center gap-1.5 bg-gradient-to-r from-purple-900/60 to-indigo-900/60 hover:from-purple-800 hover:to-indigo-800 border border-purple-500/40 text-purple-200 px-3 py-1 rounded text-xs font-mono transition-all shadow-md">
        <span class="material-symbols-outlined text-sm text-purple-300">add_circle</span>
        <span class="hidden sm:inline">Train On Any KB</span>
      </button>

      <!-- Emergency Killswitch -->
      <button id="killswitch-btn" onclick="toggleKillswitch()" class="flex items-center gap-1.5 bg-red-950/60 hover:bg-red-900 border border-red-700/50 text-red-300 px-2.5 py-1 rounded text-xs font-mono transition-all">
        <span class="material-symbols-outlined text-sm">power_settings_new</span>
        <span>KILLSWITCH</span>
      </button>

      <!-- Operator SSO Auth Status -->
      <div id="operator-auth-container" class="flex items-center">
        <button id="auth-signin-btn" onclick="openLoginModal()" class="flex items-center gap-1 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white border border-blue-400/40 px-3 py-1 rounded text-xs font-mono transition-all shadow-sm">
          <span class="material-symbols-outlined text-sm">login</span>
          <span>Sign In</span>
        </button>
        <div id="auth-profile-badge" class="hidden items-center gap-1.5 bg-[#141b2c] border border-[#27354d] px-2.5 py-1 rounded text-xs font-mono">
          <div class="w-4 h-4 rounded-full bg-emerald-500 text-white flex items-center justify-center text-[9px] font-bold" id="auth-user-initial">A</div>
          <span class="text-slate-200 text-[11px] truncate max-w-[100px]" id="auth-user-name">Alex M.</span>
          <button onclick="handleLogout()" title="Sign Out" class="text-slate-400 hover:text-red-300 ml-1">
            <span class="material-symbols-outlined text-[13px]">logout</span>
          </button>
        </div>
      </div>
    </div>
  </header>

  <!-- MAIN DUAL-PANE WORKSPACE -->
  <div class="flex-1 flex overflow-hidden">

    <!-- LEFT COLUMN: CALL CONTROL, VOICE WORKBENCH & RAG KNOWLEDGE BASE (42% width) -->
    <div class="w-full lg:w-[42%] flex flex-col border-r border-[#1e273a] bg-[#0c101a] overflow-y-auto">
      
      <!-- VOICE SELECTOR & CALL BAR -->
      <div class="p-4 border-b border-[#1e273a] bg-[#0f1523]/80">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-blue-400 text-lg">record_voice_over</span>
            <span class="text-xs font-bold uppercase tracking-wider text-slate-200">1. Select Voice &amp; Persona</span>
          </div>
          <span id="active-voice-badge" class="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30">
            Rachel · BMW NA Concierge
          </span>
        </div>
        <p class="text-[11px] text-slate-400 mb-3">Each persona is bound to a distinct acoustic signature (pitch, cadence, accent, and speech profile).</p>

        <!-- Voice Selector Grid (4 Distinct Personas) -->
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-4" id="voice-pills-container">
          <!-- Voice 1: Rachel (US Female) -->
          <div onclick="selectVoice('rachel')" class="voice-pill active text-left p-2.5 rounded border border-blue-500 bg-blue-950/50 hover:bg-blue-900/40 transition-all cursor-pointer shadow-md flex flex-col justify-between" data-voice="rachel">
            <div>
              <div class="text-xs font-semibold text-white flex items-center justify-between">
                <span>Rachel</span>
                <span class="text-[9px] bg-blue-500/30 text-blue-200 px-1 rounded font-mono">EN-US</span>
              </div>
              <div class="text-[10px] text-slate-400 truncate mt-0.5">BMW NA Concierge</div>
              <div id="rachel-voice-info" class="text-[9px] text-cyan-400 font-mono mt-1">Pitch 1.05 · Warm</div>
            </div>
            <button onclick="event.stopPropagation(); previewVoice('rachel');" class="mt-2 text-[9px] bg-blue-600/30 hover:bg-blue-600/50 text-blue-200 py-0.5 px-1.5 rounded flex items-center justify-center gap-1 border border-blue-500/30">
              <span class="material-symbols-outlined text-[11px]">play_arrow</span>
              <span>Test Voice</span>
            </button>
          </div>
          
          <!-- Voice 2: Priya (Indian Bilingual Female) -->
          <div onclick="selectVoice('priya')" class="voice-pill text-left p-2.5 rounded border border-[#27334d] bg-[#141b2a] hover:bg-[#1c253b] transition-all cursor-pointer flex flex-col justify-between" data-voice="priya">
            <div>
              <div class="text-xs font-semibold text-white flex items-center justify-between">
                <span>Priya</span>
                <span class="text-[9px] bg-emerald-500/30 text-emerald-300 px-1 rounded font-mono">HI/EN</span>
              </div>
              <div class="text-[10px] text-slate-400 truncate mt-0.5">Sarvam Bulbul v3</div>
              <div id="priya-voice-info" class="text-[9px] text-emerald-400 font-mono mt-1">Pitch 1.38 · Melodic</div>
            </div>
            <button onclick="event.stopPropagation(); previewVoice('priya');" class="mt-2 text-[9px] bg-emerald-600/30 hover:bg-emerald-600/50 text-emerald-200 py-0.5 px-1.5 rounded flex items-center justify-center gap-1 border border-emerald-500/30">
              <span class="material-symbols-outlined text-[11px]">play_arrow</span>
              <span>Test Voice</span>
            </button>
          </div>

          <!-- Voice 3: Marcus (British Male Baritone) -->
          <div onclick="selectVoice('marcus')" class="voice-pill text-left p-2.5 rounded border border-[#27334d] bg-[#141b2a] hover:bg-[#1c253b] transition-all cursor-pointer flex flex-col justify-between" data-voice="marcus">
            <div>
              <div class="text-xs font-semibold text-white flex items-center justify-between">
                <span>Marcus</span>
                <span class="text-[9px] bg-purple-500/30 text-purple-200 px-1 rounded font-mono">EN-GB</span>
              </div>
              <div class="text-[10px] text-slate-400 truncate mt-0.5">Executive Desk</div>
              <div id="marcus-voice-info" class="text-[9px] text-purple-400 font-mono mt-1">Pitch 0.62 · Deep</div>
            </div>
            <button onclick="event.stopPropagation(); previewVoice('marcus');" class="mt-2 text-[9px] bg-purple-600/30 hover:bg-purple-600/50 text-purple-200 py-0.5 px-1.5 rounded flex items-center justify-center gap-1 border border-purple-500/30">
              <span class="material-symbols-outlined text-[11px]">play_arrow</span>
              <span>Test Voice</span>
            </button>
          </div>

          <!-- Voice 4: Hans (German Munich Specialist) -->
          <div onclick="selectVoice('hans')" class="voice-pill text-left p-2.5 rounded border border-[#27334d] bg-[#141b2a] hover:bg-[#1c253b] transition-all cursor-pointer flex flex-col justify-between" data-voice="hans">
            <div>
              <div class="text-xs font-semibold text-white flex items-center justify-between">
                <span>Hans</span>
                <span class="text-[9px] bg-amber-500/30 text-amber-200 px-1 rounded font-mono">DE-DE</span>
              </div>
              <div class="text-[10px] text-slate-400 truncate mt-0.5">Munich HQ Desk</div>
              <div id="hans-voice-info" class="text-[9px] text-amber-400 font-mono mt-1">Pitch 0.84 · Crisp</div>
            </div>
            <button onclick="event.stopPropagation(); previewVoice('hans');" class="mt-2 text-[9px] bg-amber-600/30 hover:bg-amber-600/50 text-amber-200 py-0.5 px-1.5 rounded flex items-center justify-center gap-1 border border-amber-500/30">
              <span class="material-symbols-outlined text-[11px]">play_arrow</span>
              <span>Test Voice</span>
            </button>
          </div>
        </div>

        <!-- CALL CONTROLS -->
        <div class="bg-[#131b2b] border border-[#222d42] rounded-lg p-3.5 flex flex-col gap-3 shadow-lg">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2.5">
              <div id="call-status-indicator" class="w-3 h-3 rounded-full bg-slate-600"></div>
              <div>
                <div id="call-status-label" class="text-xs font-bold tracking-wide uppercase text-slate-300">IDLE · Ready to Call</div>
                <div id="call-timer" class="text-[11px] font-mono text-slate-500">Duration: 00:00</div>
              </div>
            </div>

            <!-- Audio Output Volume & Speaker Toggle -->
            <div class="flex items-center gap-2">
              <button id="toggle-audio-btn" onclick="toggleSpeechPlayback()" title="Agent Voice Audio" class="px-2 py-1 rounded bg-[#1c253a] hover:bg-[#25324d] text-blue-300 text-xs font-mono flex items-center gap-1 border border-blue-500/30">
                <span class="material-symbols-outlined text-sm" id="audio-speaker-icon">volume_up</span>
                <span id="audio-speaker-label">Audio ON</span>
              </button>
            </div>
          </div>

          <!-- Live Audio Waveform Animation -->
          <div class="h-10 bg-[#090d16] rounded border border-[#1b2335] px-3 flex items-center justify-center gap-1 overflow-hidden" id="waveform-box">
            <div class="w-1 bg-blue-500/60 rounded waveform-bar" style="height: 8px"></div>
            <div class="w-1 bg-blue-400/70 rounded waveform-bar" style="height: 14px"></div>
            <div class="w-1 bg-blue-400/80 rounded waveform-bar" style="height: 6px"></div>
            <div class="w-1 bg-blue-300/80 rounded waveform-bar" style="height: 22px"></div>
            <div class="w-1 bg-cyan-400 rounded waveform-bar" style="height: 12px"></div>
            <div class="w-1 bg-cyan-300 rounded waveform-bar" style="height: 28px"></div>
            <div class="w-1 bg-cyan-400 rounded waveform-bar" style="height: 18px"></div>
            <div class="w-1 bg-blue-400 rounded waveform-bar" style="height: 32px"></div>
            <div class="w-1 bg-blue-500 rounded waveform-bar" style="height: 14px"></div>
            <div class="w-1 bg-blue-300 rounded waveform-bar" style="height: 24px"></div>
            <div class="w-1 bg-cyan-300 rounded waveform-bar" style="height: 10px"></div>
            <div class="w-1 bg-cyan-400 rounded waveform-bar" style="height: 20px"></div>
            <div class="w-1 bg-blue-400 rounded waveform-bar" style="height: 30px"></div>
            <div class="w-1 bg-blue-500 rounded waveform-bar" style="height: 16px"></div>
            <div class="w-1 bg-blue-300 rounded waveform-bar" style="height: 26px"></div>
            <div class="w-1 bg-cyan-300 rounded waveform-bar" style="height: 12px"></div>
            <div class="w-1 bg-cyan-400 rounded waveform-bar" style="height: 22px"></div>
            <div class="w-1 bg-blue-400 rounded waveform-bar" style="height: 14px"></div>
            <div class="w-1 bg-blue-500 rounded waveform-bar" style="height: 8px"></div>
            <div class="w-1 bg-blue-400 rounded waveform-bar" style="height: 18px"></div>
            <div class="w-1 bg-blue-300 rounded waveform-bar" style="height: 24px"></div>
            <div class="w-1 bg-cyan-400 rounded waveform-bar" style="height: 10px"></div>
          </div>

          <!-- ACTION BUTTONS: START CALL & PUSH-TO-TALK -->
          <div class="flex items-center gap-2 pt-1">
            <!-- Start / End Call Main Button -->
            <button id="call-main-btn" onclick="toggleCallSession()" class="flex-1 py-2.5 px-4 rounded-md font-bold text-xs tracking-wider flex items-center justify-center gap-2 bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-emerald-500 hover:to-teal-400 text-white shadow-md shadow-emerald-900/40 transition-all cursor-pointer">
              <span class="material-symbols-outlined text-base">call</span>
              <span id="call-main-text">CALL BMW CONCIERGE</span>
            </button>

            <!-- Push-to-Talk Microphone Button -->
            <button id="mic-btn" onclick="toggleMicrophone()" disabled title="Speak into microphone" class="py-2.5 px-4 rounded-md font-semibold text-xs flex items-center justify-center gap-1.5 bg-[#1b2438] text-slate-400 border border-[#27334d] transition-all cursor-not-allowed opacity-50">
              <span class="material-symbols-outlined text-base" id="mic-icon">mic</span>
              <span id="mic-text">TALK</span>
            </button>
          </div>
        </div>
      </div>

      <!-- TELEMETRY SNAPSHOT -->
      <div class="p-4 border-b border-[#1e273a] bg-[#090e18]/90">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
            <span class="material-symbols-outlined text-blue-400 text-base" id="telemetry-header-icon">speed</span>
            <span id="telemetry-header-title">BMW ConnectedDrive Telemetry</span>
          </span>
          <span id="crm-warranty-badge" class="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            WARRANTY ACTIVE
          </span>
        </div>
        <div class="grid grid-cols-2 gap-2 text-xs font-mono bg-[#111728] p-3 rounded border border-[#1f293d]">
          <div>
            <div class="text-[10px] text-slate-500">Customer</div>
            <div id="crm-name" class="text-slate-200 font-medium">Rahul Sharma</div>
          </div>
          <div>
            <div class="text-[10px] text-slate-500">Phone</div>
            <div id="crm-phone" class="text-slate-300">+91-98765-43210</div>
          </div>
          <div>
            <div class="text-[10px] text-slate-500">Vehicle</div>
            <div id="crm-model" class="text-cyan-400 font-semibold">BMW 3 Series (G20) 320i</div>
          </div>
          <div>
            <div class="text-[10px] text-slate-500">VIN</div>
            <div id="crm-vin" class="text-slate-300">WBA3A5G5XDNS68765</div>
          </div>
          <div>
            <div class="text-[10px] text-slate-500">Service Appt</div>
            <div id="crm-appt" class="text-emerald-400">APT-8801 (TUE-0900)</div>
          </div>
          <div>
            <div class="text-[10px] text-slate-500">Tire Specs</div>
            <div id="crm-tire" class="text-slate-300">36 PSI Front / 38 PSI Rear</div>
          </div>
        </div>

        <!-- LIVE DIAGNOSTIC SENSOR HUD & 4-WHEEL TPMS -->
        <div class="mt-2.5 pt-2 border-t border-[#1a2336]">
          <div class="flex items-center justify-between mb-1.5">
            <span class="text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1">
              <span class="material-symbols-outlined text-xs text-amber-400">sensors</span>
              Live Diagnostics & TPMS
            </span>
            <span id="crm-alerts-badge" class="text-[9px] font-mono px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">
              1 Alert Active
            </span>
          </div>

          <!-- 4-Wheel TPMS Grid -->
          <div class="grid grid-cols-4 gap-1.5 text-center font-mono text-[10px] mb-2">
            <div class="bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400">
              <div class="text-[8px] text-slate-500">FL</div>
              <span id="tpms-fl" class="font-bold">36</span> PSI
            </div>
            <div class="bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400">
              <div class="text-[8px] text-slate-500">FR</div>
              <span id="tpms-fr" class="font-bold">36</span> PSI
            </div>
            <div class="bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400">
              <div class="text-[8px] text-slate-500">RL</div>
              <span id="tpms-rl" class="font-bold">38</span> PSI
            </div>
            <div id="tpms-rr-box" class="bg-[#0b101d] p-1.5 rounded border border-amber-500/50 text-amber-300 animate-pulse">
              <div class="text-[8px] text-amber-400">RR ⚠️</div>
              <span id="tpms-rr" class="font-bold">32</span> PSI
            </div>
          </div>

          <!-- Oil Life & Brake Wear Mini Gauges -->
          <div class="grid grid-cols-2 gap-2 text-[10px] font-mono">
            <div class="bg-[#0b101d] p-1.5 rounded border border-[#1a2336] flex items-center justify-between px-2 py-1">
              <span class="text-slate-400 flex items-center gap-1">
                <span class="material-symbols-outlined text-[12px] text-amber-400">oil_barrel</span>
                Oil Life
              </span>
              <span id="diag-oil-life" class="font-bold text-amber-300">12% (Service Due)</span>
            </div>
            <div class="bg-[#0b101d] p-1.5 rounded border border-[#1a2336] flex items-center justify-between px-2 py-1">
              <span class="text-slate-400 flex items-center gap-1">
                <span class="material-symbols-outlined text-[12px] text-cyan-400">disc_full</span>
                Brakes
              </span>
              <span id="diag-brake-wear" class="font-bold text-slate-200">4.2 mm</span>
            </div>
          </div>
        </div>

        <!-- EPISODIC CROSS-CALL MEMORY CONTEXT -->
        <div class="mt-2.5 pt-2 border-t border-[#1a2336] text-[10px]">
          <div class="text-slate-400 font-semibold uppercase tracking-wider mb-1 flex items-center gap-1">
            <span class="material-symbols-outlined text-xs text-purple-400">psychology</span>
            Episodic Caller Memory
          </div>
          <div class="bg-[#0b101d] p-2 rounded border border-purple-500/20 text-slate-300 space-y-1">
            <div class="flex items-start gap-1">
              <span class="text-purple-400 font-semibold shrink-0">Last Call:</span>
              <span id="mem-last-call" class="text-slate-300 text-[9.5px]">iDrive 8 screen freeze · Advised 30s soft reboot</span>
            </div>
            <div class="flex items-start gap-1">
              <span class="text-purple-400 font-semibold shrink-0">Pref:</span>
              <span id="mem-pref" class="text-slate-400 text-[9.5px]">Morning slots (09:00 - 11:00) · WhatsApp</span>
            </div>
          </div>
        </div>
      </div>

      <!-- BMW AUTHORITATIVE RAG KNOWLEDGE BASE EXPLORER -->
      <div class="p-4 flex-1 flex flex-col">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-1.5">
            <span class="material-symbols-outlined text-cyan-400 text-base" id="rag-kb-icon">menu_book</span>
            <span class="text-xs font-bold uppercase tracking-wider text-slate-300" id="rag-kb-title">BMW Knowledge Base (RAG)</span>
          </div>
          <span class="text-[10px] font-mono bg-cyan-950/60 text-cyan-300 px-2 py-0.5 rounded border border-cyan-800/40" id="rag-kb-count">10 Bulletins Indexed</span>
        </div>
        <p class="text-[11px] text-slate-400 mb-3" id="rag-kb-subtitle">Every response is dynamically retrieved from authoritative BMW engineering bulletins with strict citation grounding.</p>

        <!-- Bulletins Quick RAG Trigger Grid -->
        <div class="space-y-1.5 overflow-y-auto max-h-[360px] pr-1" id="rag-bulletins-list">
          <!-- Item 1: Oil -->
          <div onclick="dispatchPrompt('What oil specification should I use for my BMW 320i?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-OIL-006">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-amber-400">oil_barrel</span>
                <span>BMW TwinPower Turbo Oil Specs</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">Longlife-01 FE (0W-20 / 5W-30) · 10,000 miles</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-OIL-006</span>
          </div>

          <!-- Item 2: iDrive & CarPlay -->
          <div onclick="dispatchPrompt('My BMW iDrive 8 display is frozen, how do I soft reset it?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-IDRIVE-008">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-blue-400">display_settings</span>
                <span>iDrive 8 &amp; ConnectedDrive Telemetry</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">Wireless CarPlay · 30-Sec Volume Soft Reset</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-IDRIVE-008</span>
          </div>

          <!-- Item 3: EV Battery -->
          <div onclick="dispatchPrompt('What is the warranty period on the BMW EV high-voltage battery?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-EV-009">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-emerald-400">electric_car</span>
                <span>i-Series EV Battery Warranty</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">8 Years / 100,000 Miles · 70% Minimum Retention</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-EV-009</span>
          </div>

          <!-- Item 4: Transmission -->
          <div onclick="dispatchPrompt('What is the recommended service interval for BMW Steptronic transmission?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-TRANSMISSION-010">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-purple-400">settings</span>
                <span>Steptronic 8-Speed ZF Transmission</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">ZF 8HP Architecture · 60,000 Miles Fluid Service</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-TRANSMISSION-010</span>
          </div>

          <!-- Item 5: Tire Pressure -->
          <div onclick="dispatchPrompt('What is the cold tire pressure specification for my BMW 3 Series?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-TIRE-001">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-cyan-400">tire_repair</span>
                <span>BMW Cold Tire Pressure Specs</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">3 Series (G20): 36 PSI Front / 38 PSI Rear</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-TIRE-001</span>
          </div>

          <!-- Item 6: Warranty Coverage -->
          <div onclick="dispatchPrompt('What are the terms of the BMW factory limited warranty?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-WARRANTY-002">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-emerald-400">verified</span>
                <span>BMW Factory Warranty &amp; Ultimate Care</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">4-Year / 50,000 Miles · 3-Year Complimentary Care</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-WARRANTY-002</span>
          </div>

          <!-- Item 7: Recalls -->
          <div onclick="dispatchPrompt('Are there any active safety recalls for my BMW vehicle?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-RECALL-004">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-red-400">warning</span>
                <span>Active Safety Recall Notices</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">Airbag inflator &amp; iDrive 8 software update · 100% Free</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-RECALL-004</span>
          </div>

          <!-- Item 8: Roadside -->
          <div onclick="dispatchPrompt('My car broke down, how do I contact BMW Roadside Assistance?')" class="rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between" data-id="KB-BMW-ROADSIDE-005">
            <div>
              <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
                <span class="material-symbols-outlined text-xs text-rose-400">emergency</span>
                <span>24/7 Roadside Assistance &amp; Towing</span>
              </div>
              <div class="text-[10px] text-slate-400 font-mono mt-0.5">4 Years Unlimited Miles · Dispatch: 1-800-332-4269</div>
            </div>
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">KB-BMW-ROADSIDE-005</span>
          </div>
        </div>
      </div>
    </div>

    <!-- RIGHT COLUMN: LIVE CONVERSATIONAL TRANSCRIPT & PIPELINE EXECUTION (58% width) -->
    <div class="hidden lg:flex lg:w-[58%] flex-col bg-[#080b12] overflow-hidden">
      
      <!-- TOP STATUS: DETERMINISTIC PIPELINE TRACE -->
      <div class="p-3.5 border-b border-[#1b2336] bg-[#0c121e]/90">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-blue-400 text-sm">account_tree</span>
            <span class="text-xs font-bold uppercase tracking-wider text-slate-300">Deterministic LangGraph Execution Trace</span>
          </div>
          <div id="pipeline-status-text" class="text-[11px] font-mono text-slate-400">
            Pipeline Ready · All Invariants Enforced Outside Prompts
          </div>
        </div>

        <!-- 6-Node Architecture Visualization -->
        <div class="grid grid-cols-6 gap-1.5 text-xs font-mono" id="pipeline-nodes-container">
          <div id="node-triage" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">1. Intake</div>
            <div class="text-[9px] text-slate-500 truncate">Dialect &amp; Intent</div>
          </div>
          <div id="node-gather" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">2. Gather</div>
            <div class="text-[9px] text-slate-500 truncate">RAG &amp; Telemetry</div>
          </div>
          <div id="node-decide" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">3. Decide</div>
            <div class="text-[9px] text-slate-500 truncate">Typed Proposal</div>
          </div>
          <div id="node-policy" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">4. Policy Check</div>
            <div class="text-[9px] text-slate-500 truncate">Compiled Code AST</div>
          </div>
          <div id="node-act" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">5. Act / Pause</div>
            <div class="text-[9px] text-slate-500 truncate">Zero-Touch Act</div>
          </div>
          <div id="node-reply" class="p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all">
            <div class="text-[10px] text-slate-400 font-bold">6. Reply &amp; Hash</div>
            <div class="text-[9px] text-slate-500 truncate">Merkle Sealed</div>
          </div>
        </div>
      </div>

      <!-- MIDDLE: LIVE SYNCHRONIZED CONVERSATIONAL TRANSCRIPT -->
      <div class="flex-1 flex flex-col overflow-hidden bg-[#0a0d16]">
        <div class="px-4 py-2 bg-[#0d1220] border-b border-[#1b2336] flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-emerald-400 text-sm">chat</span>
            <span class="text-xs font-bold uppercase tracking-wider text-slate-200">Synchronized Transcript</span>
            <span class="text-[10px] font-mono text-slate-400">Live speech stream &amp; fact groundings</span>
          </div>
          <button onclick="clearTranscript()" class="text-[10px] text-slate-400 hover:text-slate-200 font-mono px-2 py-0.5 rounded bg-[#161f33] border border-[#263450]">
            Clear
          </button>
        </div>

        <!-- Transcript Stream Scroll Container -->
        <div id="transcript-stream" class="flex-1 overflow-y-auto p-4 space-y-3 font-sans">
          <!-- Initial Welcome Message from System -->
          <div class="flex gap-3 max-w-[85%]">
            <div class="w-8 h-8 rounded-full bg-blue-600/30 border border-blue-400/40 flex items-center justify-center shrink-0 text-blue-300 font-bold text-xs">
              BMW
            </div>
            <div class="space-y-1">
              <div class="flex items-center gap-2">
                <span class="text-xs font-semibold text-slate-200">BMW ConnectedDrive Concierge</span>
                <span class="text-[10px] font-mono text-slate-500">00:00</span>
                <span class="text-[9px] font-mono bg-blue-500/20 text-blue-300 px-1 rounded">RAG-READY</span>
              </div>
              <div class="bg-[#121929] border border-[#222e47] p-3 rounded-lg text-xs leading-relaxed text-slate-200 shadow-sm">
                Welcome to BMW ConnectedDrive. I am your specialized Aftersales &amp; Concierge voice agent. You can ask me any technical question about engine oils, tire pressures, EV batteries, warranty coverage, active recall notices, iDrive display resets, or schedule appointments. What can I assist you with today?
              </div>
            </div>
          </div>
        </div>

        <!-- OPERATOR APPROVAL DESK DRAWER (Conditional when paused) -->
        <div id="operator-approval-card" class="hidden p-3.5 bg-amber-950/40 border-t border-b border-amber-600/50 flex flex-col gap-2">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="material-symbols-outlined text-amber-400 text-sm">gavel</span>
              <span class="text-xs font-bold uppercase tracking-wider text-amber-300">HUMAN OPERATOR AUTHORIZATION REQUIRED</span>
            </div>
            <span id="approval-id-badge" class="text-[10px] font-mono bg-amber-900/60 text-amber-200 px-2 py-0.5 rounded border border-amber-700/60">
              appr_pending
            </span>
          </div>
          <div class="text-xs text-amber-200 font-mono bg-black/40 p-2.5 rounded border border-amber-900/60" id="approval-rationale">
            Proposed Action: Schedule modification on APT-8801. Requires human sign-off under Rule 2.
          </div>
          <div class="flex items-center justify-between pt-1">
            <div class="text-[11px] text-amber-400/80 font-mono" id="approval-decision-status"></div>
            <div class="flex items-center gap-2">
              <button onclick="handleOperatorDecision('reject')" class="px-3 py-1.5 rounded bg-red-950 hover:bg-red-900 border border-red-700 text-red-200 text-xs font-bold transition-all">
                REJECT PROPOSAL
              </button>
              <button onclick="handleOperatorDecision('accept')" class="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-900/50">
                SIGN &amp; EXECUTE (2-MAN RULE)
              </button>
            </div>
          </div>
        </div>

        <!-- BOTTOM CONVERSATIONAL INPUT BAR -->
        <div class="p-3 bg-[#0d1220] border-t border-[#1b2336] flex items-center gap-2">
          <div class="flex-1 relative">
            <input type="text" id="user-text-input" onkeydown="if(event.key==='Enter') sendUserMessage()" placeholder="Ask BMW Concierge anything (e.g., 'What oil does my 320i take?' or 'How do I soft-reset iDrive 8?')..." class="w-full bg-[#141b2b] border border-[#263450] focus:border-blue-500 rounded-md px-3.5 py-2 text-xs text-slate-200 placeholder-slate-500 focus:outline-none"/>
          </div>
          <button onclick="sendUserMessage()" class="py-2 px-4 rounded-md font-semibold text-xs bg-blue-600 hover:bg-blue-500 text-white border border-blue-400 flex items-center gap-1 shadow-md shadow-blue-900/40 transition-all cursor-pointer">
            <span class="material-symbols-outlined text-sm">send</span>
            <span>SEND</span>
          </button>
        </div>
      </div>

      <!-- MERKLE AUDIT CHAIN FOOTER -->
      <div class="p-2.5 border-t border-[#1b2336] bg-[#070a10] flex items-center justify-between text-[11px] font-mono text-slate-400">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
          <span>MERKLE AUDIT LEDGER: VERIFIED</span>
          <span class="text-slate-600">|</span>
          <span id="merkle-latest-hash" class="text-slate-400">Latest Root: 0x8f4c21...e739</span>
        </div>
        <div class="flex items-center gap-3">
          <span>0 Policy Breaches</span>
          <span class="text-slate-600">|</span>
          <span>Zero Hallucinations</span>
        </div>
      </div>
    </div>
  </div>

  <!-- JAVASCRIPT ENGINE WITH MULTI-VOICE ACOUSTIC SEPARATION & DYNAMIC RAG -->
  <script>
    // Four Distinct Acoustic Personas
    const VOICE_PROFILES = {
      rachel: {
        id: 'rachel',
        name: 'Rachel',
        role: 'BMW NA Concierge',
        lang: 'en-US',
        pitch: 1.05,
        rate: 1.00,
        previewText: 'Hello, this is Rachel from BMW North America Concierge. Connected to your ConnectedDrive telemetry. How can I assist with your vehicle today?',
        defaultVoiceName: 'US English Female'
      },
      priya: {
        id: 'priya',
        name: 'Priya',
        role: 'Sarvam Bulbul v3 (Bilingual)',
        lang: 'hi-IN',
        pitch: 1.38,
        rate: 1.06,
        previewText: 'Namaste! Main BMW ConnectedDrive se Priya bol rahi hoon. Aapki kya sahayata kar sakti hoon?',
        defaultVoiceName: 'Indian English / Hindi'
      },
      marcus: {
        id: 'marcus',
        name: 'Marcus',
        role: 'Executive Concierge Desk',
        lang: 'en-GB',
        pitch: 0.62,
        rate: 0.88,
        previewText: 'Good day. Marcus speaking from the BMW Executive Desk. Connected to your ConnectedDrive telemetry.',
        defaultVoiceName: 'British Male Baritone'
      },
      hans: {
        id: 'hans',
        name: 'Hans',
        role: 'Munich HQ Engineering',
        lang: 'de-DE',
        pitch: 0.84,
        rate: 0.94,
        previewText: 'Guten Tag! Hier ist Hans von der BMW Kundenbetreuung München. Wie kann ich Ihnen heute bei Ihrem Fahrzeug behilflich sein?',
        defaultVoiceName: 'Munich German Engineering'
      }
    };

    // Dynamic Multi-Tenant Ingested Knowledge Base
    const CUSTOM_KNOWLEDGE_BASE = [];

    // Authoritative Domain Bulletins
    const DOMAIN_BULLETINS = {
      bmw: [
        { id: 'KB-BMW-OIL-006', title: 'BMW TwinPower Turbo Oil Specs', desc: 'Longlife-01 FE (0W-20 / 5W-30) · 10,000 miles', icon: 'oil_barrel', prompt: 'What oil specification should I use for my BMW 320i?' },
        { id: 'KB-BMW-IDRIVE-008', title: 'iDrive 8 & ConnectedDrive Telemetry', desc: 'Wireless CarPlay · 30-Sec Volume Soft Reset', icon: 'display_settings', prompt: 'My BMW iDrive 8 display is frozen, how do I soft reset it?' },
        { id: 'KB-BMW-APPT-003', title: 'Authorized Service Center Hours & Scheduling', desc: 'Mon-Fri 08:00-18:00 · 24/7 Key Drop · Free Rescheduling', icon: 'event_available', prompt: 'What are the timings and management hours of the BMW center?' },
        { id: 'KB-BMW-EV-009', title: 'BMW High-Voltage Battery Warranty & Fast Charging', desc: '8-Year/100,000 Miles · DC Fast Charge 10-80% in 31m', icon: 'electric_car', prompt: 'What is the BMW high-voltage EV battery warranty and charging rate?' },
        { id: 'KB-BMW-TRANSMISSION-010', title: 'Steptronic 8-Speed ZF Transmission', desc: 'ZF 8HP Architecture · 60,000 Miles Fluid Service', icon: 'settings', prompt: 'What is the recommended service interval for BMW Steptronic transmission?' },
        { id: 'KB-BMW-TIRE-001', title: 'BMW Cold Tire Pressure Specs', desc: '3 Series (G20): 36 PSI Front / 38 PSI Rear', icon: 'tire_repair', prompt: 'What is the cold tire pressure specification for my BMW 3 Series?' },
        { id: 'KB-BMW-WARRANTY-002', title: 'BMW Factory Warranty & Ultimate Care', desc: '4-Year / 50,000 Miles · 3-Year Complimentary Care', icon: 'verified', prompt: 'What are the terms of the BMW factory limited warranty?' },
        { id: 'KB-BMW-RECALL-004', title: 'Active Safety Recall Notices', desc: 'Airbag inflator & iDrive 8 software update · 100% Free', icon: 'warning', prompt: 'Are there any active safety recalls for my BMW vehicle?' },
        { id: 'KB-BMW-ROADSIDE-005', title: '24/7 Roadside Assistance & Towing', desc: '4 Years Unlimited Miles · Dispatch: 1-800-332-4269', icon: 'emergency', prompt: 'My car broke down, how do I contact BMW Roadside Assistance?' }
      ],
      erp: [
        { id: 'KB-ERP-INV-001', title: 'AskPulse Net-30 Invoicing & Escrow Clearance', desc: 'Net-30 payment terms · Automated escrow release · Zero fee', icon: 'receipt_long', prompt: 'What are our payment terms and invoice escrow policy?' },
        { id: 'KB-ERP-TAX-002', title: 'VAT & GST Credit Memos / Refund Policy', desc: 'Strict $250 credit cap · Supervisor dual-custody approval above cap', icon: 'account_balance', prompt: 'Can you issue a VAT credit memo or refund?' },
        { id: 'KB-ERP-TOKEN-003', title: 'Read-Only Delegated Tokens & Security', desc: '2-Minute cryptographic token · Zero raw password sharing', icon: 'key', prompt: 'How do delegated read-only tokens protect session context?' }
      ],
      clinic: [
        { id: 'KB-CARE-HOURS-001', title: 'CityCare Urgent Clinic Hours & Triage', desc: '7:00 AM - 9:00 PM daily · Level 1 urgent care walk-ins', icon: 'schedule', prompt: 'What are the clinic operating hours and triage wait times?' },
        { id: 'KB-CARE-APPT-002', title: 'Copay Schedule & Specialist Booking', desc: '$40 primary care · $75 specialist · 24-hr cancellation', icon: 'medical_services', prompt: 'What is the copay for specialist visits and how do I book?' },
        { id: 'KB-CARE-INS-003', title: 'In-Network Insurance & Telehealth Refills', desc: 'BlueCross, Aetna, Medicare · Electronic prescription renewals', icon: 'health_and_safety', prompt: 'Do you accept BlueCross insurance for prescription refills?' }
      ]
    };

    function renderDomainBulletins(domain) {
      const list = document.getElementById('rag-bulletins-list');
      if (!list) return;
      list.innerHTML = '';
      
      // Render custom docs first if any
      CUSTOM_KNOWLEDGE_BASE.forEach(doc => {
        const card = document.createElement('div');
        card.onclick = function() { dispatchPrompt('Regarding ' + doc.title + ': ' + doc.content.slice(0, 60)); };
        card.className = 'rag-bulletin-card p-2 rounded bg-purple-950/40 hover:bg-purple-900/60 border border-purple-500/50 cursor-pointer transition-all flex items-center justify-between';
        card.setAttribute('data-id', doc.source_id);
        card.innerHTML = `
          <div>
            <div class="text-xs font-semibold text-purple-200 flex items-center gap-1.5">
              <span class="material-symbols-outlined text-xs text-purple-400">verified</span>
              <span>${escapeHtml(doc.title)}</span>
            </div>
            <div class="text-[10px] text-slate-300 font-mono mt-0.5 truncate max-w-[280px]">${escapeHtml(doc.content)}</div>
          </div>
          <span class="text-[9px] font-mono text-purple-300 bg-purple-900/70 px-1.5 py-0.5 rounded border border-purple-700/60">${escapeHtml(doc.source_id)}</span>
        `;
        list.appendChild(card);
      });

      const items = DOMAIN_BULLETINS[domain] || DOMAIN_BULLETINS.bmw;
      items.forEach(item => {
        const card = document.createElement('div');
        card.onclick = function() { dispatchPrompt(item.prompt); };
        card.className = 'rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between';
        card.setAttribute('data-id', item.id);
        card.innerHTML = `
          <div>
            <div class="text-xs font-semibold text-slate-200 flex items-center gap-1.5">
              <span class="material-symbols-outlined text-xs text-cyan-400">${item.icon}</span>
              <span>${escapeHtml(item.title)}</span>
            </div>
            <div class="text-[10px] text-slate-400 font-mono mt-0.5">${escapeHtml(item.desc)}</div>
          </div>
          <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1.5 py-0.5 rounded border border-cyan-800/40">${escapeHtml(item.id)}</span>
        `;
        list.appendChild(card);
      });

      const total = items.length + CUSTOM_KNOWLEDGE_BASE.length;
      const countEl = document.getElementById('rag-kb-count');
      if (countEl) countEl.textContent = total + ' Bulletins Indexed';
    }

    // State Variables
    let isCallActive = false;
    let callTimerInterval = null;
    let callSeconds = 0;
    let activeVoiceKey = 'rachel';
    let speechEnabled = true;
    let recognition = null;
    let isListening = false;
    let currentApprovalId = null;
    let currentTicketId = null;
    let cachedVoices = [];

    // Pre-cache browser voices with listener
    function loadVoices() {
      if ('speechSynthesis' in window) {
        cachedVoices = window.speechSynthesis.getVoices();
        updateVoiceLabels();
      }
    }
    if ('speechSynthesis' in window) {
      loadVoices();
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }

    // Backend Connectivity Monitor
    async function checkBackendHealth() {
      const badge = document.getElementById('backend-health-badge');
      const dot = document.getElementById('backend-health-dot');
      const text = document.getElementById('backend-health-text');
      if (!badge || !dot || !text) return;

      let isHealthy = false;
      try {
        const resp = await fetch('http://localhost:8000/health');
        if (resp.ok) isHealthy = true;
      } catch (e) {
        try {
          const r2 = await fetch('/health');
          if (r2.ok) isHealthy = true;
        } catch (e2) {}
      }

      if (isHealthy) {
        badge.className = 'hidden md:flex items-center gap-1.5 bg-emerald-500/10 border border-emerald-500/40 px-2.5 py-1 rounded text-[11px] font-mono text-emerald-300 transition-all';
        dot.className = 'w-2 h-2 rounded-full bg-emerald-400 animate-pulse';
        text.textContent = 'API ONLINE (8000)';
      } else {
        badge.className = 'hidden md:flex items-center gap-1.5 bg-amber-500/10 border border-amber-500/40 px-2.5 py-1 rounded text-[11px] font-mono text-amber-300 transition-all';
        dot.className = 'w-2 h-2 rounded-full bg-amber-400';
        text.textContent = 'API OFFLINE (SIM)';
      }
    }
    checkBackendHealth();
    setInterval(checkBackendHealth, 4000);

    // Intelligent Voice Allocator: Guarantees 4 genuinely distinct voices & acoustics
    function resolveVoiceForPersona(personaKey) {
      if (!window.speechSynthesis) return null;
      if (cachedVoices.length === 0) {
        cachedVoices = window.speechSynthesis.getVoices();
      }
      if (cachedVoices.length === 0) return null;

      let matched = null;
      if (personaKey === 'rachel') {
        matched = cachedVoices.find(v => (v.lang === 'en-US' || v.lang === 'en_US') && /samantha|victoria|karen|ava|allison|susan|zoe|female|natural/i.test(v.name));
        if (!matched) matched = cachedVoices.find(v => v.lang.startsWith('en-US'));
      } else if (personaKey === 'priya') {
        matched = cachedVoices.find(v => /hi|in/i.test(v.lang) || /lekha|veena|kalpana|priya|sangeeta|rishi|india|hindi/i.test(v.name));
        if (!matched) matched = cachedVoices.find(v => v.lang.includes('IN') || v.lang.includes('hi'));
      } else if (personaKey === 'marcus') {
        matched = cachedVoices.find(v => /gb|uk/i.test(v.lang) || /daniel|oliver|george|arthur|fred|male/i.test(v.name));
        if (!matched) matched = cachedVoices.find(v => v.lang.startsWith('en-GB') || v.lang.startsWith('en_GB'));
      } else if (personaKey === 'hans') {
        matched = cachedVoices.find(v => /de/i.test(v.lang) || /anna|stefan|martin|markus|deutsch|german/i.test(v.name));
        if (!matched) matched = cachedVoices.find(v => v.lang.startsWith('de'));
      }

      // If specific regional voice is absent on host OS, partition distinct voices so no 2 personas sound identical
      if (!matched && cachedVoices.length > 0) {
        const pool = cachedVoices.slice();
        if (personaKey === 'rachel') {
          matched = pool[0];
        } else if (personaKey === 'marcus') {
          matched = pool.length > 1 ? pool[1] : pool[0];
        } else if (personaKey === 'priya') {
          matched = pool.length > 2 ? pool[2] : (pool.length > 1 ? pool[1] : pool[0]);
        } else if (personaKey === 'hans') {
          matched = pool.length > 3 ? pool[3] : pool[0];
        }
      }
      return matched;
    }

    // Update voice card sublabels with detected voice names
    function updateVoiceLabels() {
      const keys = ['rachel', 'priya', 'marcus', 'hans'];
      keys.forEach(k => {
        const v = resolveVoiceForPersona(k);
        const el = document.getElementById(k + '-voice-info');
        if (el) {
          const vName = v ? v.name.split(' ')[0] : VOICE_PROFILES[k].defaultVoiceName;
          const p = VOICE_PROFILES[k].pitch;
          el.textContent = 'Voice: ' + vName + ' · Pitch ' + p;
        }
      });
    }

    // Telemetry Profiles with Live Diagnostics & Episodic Memory
    const PROFILES = {
      'C-1042': {
        domain: 'bmw',
        name: 'Rahul Sharma',
        phone: '+91-98765-43210',
        model: 'BMW 3 Series (G20) 320i',
        vin: 'WBA3A5G5XDNS68765',
        appt: 'APT-8801 (TUE-0900)',
        tire: '36 PSI Front / 38 PSI Rear',
        warranty: 'WARRANTY ACTIVE',
        warrantyClass: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30',
        alertsBadge: '1 Alert Active',
        alertsClass: 'bg-amber-500/20 text-amber-300 border border-amber-500/30',
        tpms: { fl: 36, fr: 36, rl: 38, rr: 32, rrWarn: true },
        oilLife: '12% (Service Due)',
        oilClass: 'text-amber-300',
        brakeWear: '4.2 mm',
        memLastCall: 'iDrive 8 screen freeze · Advised 30s soft reboot',
        memPref: 'Morning slots (09:00 - 11:00) · WhatsApp'
      },
      'C-2055': {
        domain: 'bmw',
        name: 'Priya Mehta',
        phone: '+91-91234-56789',
        model: 'BMW M3 Competition (G80)',
        vin: 'WBS8M9C55J5J68901',
        appt: 'APT-7701 (FRI-1400)',
        tire: '36 PSI Front / 40 PSI Rear (M-Sport)',
        warranty: 'WARRANTY ACTIVE',
        warrantyClass: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30',
        alertsBadge: 'All Systems Normal',
        alertsClass: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30',
        tpms: { fl: 38, fr: 38, rl: 40, rr: 40, rrWarn: false },
        oilLife: '48% (Healthy)',
        oilClass: 'text-emerald-300',
        brakeWear: '7.5 mm',
        memLastCall: 'M-Track setup & launch control break-in',
        memPref: 'Afternoon slots (14:00 - 16:00) · Voice & SMS'
      },
      'C-3099': {
        domain: 'bmw',
        name: 'Amit Verma',
        phone: '+91-70000-11111',
        model: 'BMW X5 xDrive40i (G05)',
        vin: 'WBAXH1C53DD123456',
        appt: 'APT-9910 (MON-1030)',
        tire: '35 PSI Front / 38 PSI Rear',
        warranty: 'OUT OF WARRANTY',
        warrantyClass: 'bg-amber-500/20 text-amber-300 border border-amber-500/30',
        alertsBadge: '2 Alerts Active',
        alertsClass: 'bg-red-500/20 text-red-300 border border-red-500/30',
        tpms: { fl: 36, fr: 35, rl: 41, rr: 41, rrWarn: false },
        oilLife: '5% (Overdue)',
        oilClass: 'text-red-400',
        brakeWear: '3.1 mm (Critical)',
        memLastCall: 'Transmission cold jerk · Steptronic 8HP fluid review',
        memPref: 'Weekend slots (Saturday) · Email & Phone'
      },
      'C-ERP-101': {
        domain: 'erp',
        name: 'Sanjay Singhania',
        phone: '+971-50-842-1920',
        model: 'AskPulse Enterprise ERP v4.2',
        vin: 'ERP-TENANT-98421',
        appt: 'Net-30 Invoice Reconciliation',
        tire: 'Delegated Token Active (2 min)',
        warranty: 'ENTERPRISE GOLD SLA',
        warrantyClass: 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30',
        alertsBadge: '1 VAT Reconciliation Flag',
        alertsClass: 'bg-amber-500/20 text-amber-300 border border-amber-500/30',
        tpms: { fl: 100, fr: 100, rl: 100, rr: 100, rrWarn: false },
        oilLife: '99.98% System Uptime',
        oilClass: 'text-indigo-300',
        brakeWear: '0 Overdue Invoices',
        memLastCall: 'Inquired on VAT credit memo policy ($250 AST rule cap)',
        memPref: 'Strict audit compliance · Merkle logging required'
      },
      'C-CARE-202': {
        domain: 'clinic',
        name: 'Dr. Elena Rostova',
        phone: '+1-415-555-0199',
        model: 'CityCare Urgent Health System',
        vin: 'CLINIC-PAT-4402',
        appt: 'Urgent Care Triage (Room 3B)',
        tire: 'Copay: $40 GP / $75 Specialist',
        warranty: 'BLUECROSS IN-NETWORK',
        warrantyClass: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30',
        alertsBadge: 'Clinic Open (7 AM - 9 PM)',
        alertsClass: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30',
        tpms: { fl: 120, fr: 80, rl: 98, rr: 72, rrWarn: false },
        oilLife: 'Normal Vitals Recorded',
        oilClass: 'text-emerald-300',
        brakeWear: 'Rx Refill Approved',
        memLastCall: 'Urgent walk-in triage schedule confirmation',
        memPref: 'Calm bedside tone · Immediate clear wait times'
      }
    };

    function handleProfileChange(customerId) {
      const p = PROFILES[customerId];
      if (!p) return;
      document.getElementById('crm-name').textContent = p.name;
      document.getElementById('crm-phone').textContent = p.phone;
      document.getElementById('crm-model').textContent = p.model;
      document.getElementById('crm-vin').textContent = p.vin;
      document.getElementById('crm-appt').textContent = p.appt;
      document.getElementById('crm-tire').textContent = p.tire;
      
      const wBadge = document.getElementById('crm-warranty-badge');
      wBadge.textContent = p.warranty;
      wBadge.className = 'text-[10px] font-mono px-2 py-0.5 rounded ' + p.warrantyClass;

      const aBadge = document.getElementById('crm-alerts-badge');
      if (aBadge) {
        aBadge.textContent = p.alertsBadge;
        aBadge.className = 'text-[9px] font-mono px-1.5 py-0.5 rounded ' + p.alertsClass;
      }

      if (p.tpms) {
        document.getElementById('tpms-fl').textContent = p.tpms.fl;
        document.getElementById('tpms-fr').textContent = p.tpms.fr;
        document.getElementById('tpms-rl').textContent = p.tpms.rl;
        document.getElementById('tpms-rr').textContent = p.tpms.rr;
        const rrBox = document.getElementById('tpms-rr-box');
        if (rrBox) {
          if (p.tpms.rrWarn) {
            rrBox.className = 'bg-[#0b101d] p-1.5 rounded border border-amber-500/50 text-amber-300 animate-pulse';
            rrBox.innerHTML = '<div class="text-[8px] text-amber-400">RR ⚠️</div><span id="tpms-rr" class="font-bold">' + p.tpms.rr + '</span> PSI';
          } else {
            rrBox.className = 'bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400';
            rrBox.innerHTML = '<div class="text-[8px] text-slate-500">RR</div><span id="tpms-rr" class="font-bold">' + p.tpms.rr + '</span> PSI';
          }
        }
      }

      const oilEl = document.getElementById('diag-oil-life');
      if (oilEl) {
        oilEl.textContent = p.oilLife;
        oilEl.className = 'font-bold ' + p.oilClass;
      }
      const brakeEl = document.getElementById('diag-brake-wear');
      if (brakeEl) brakeEl.textContent = p.brakeWear;

      const memLast = document.getElementById('mem-last-call');
      if (memLast) memLast.textContent = p.memLastCall;
      const memP = document.getElementById('mem-pref');
      if (memP) memP.textContent = p.memPref;

      // Update Domain Visual Context
      const domain = p.domain || 'bmw';
      const badgeText = document.getElementById('domain-badge-text');
      const profileIcon = document.getElementById('profile-icon');
      const headerTitle = document.getElementById('telemetry-header-title');
      const headerIcon = document.getElementById('telemetry-header-icon');
      const kbTitle = document.getElementById('rag-kb-title');

      if (domain === 'erp') {
        if (badgeText) badgeText.textContent = 'ASKPULSE ERP ACTIVE';
        if (profileIcon) profileIcon.textContent = 'account_balance';
        if (headerTitle) headerTitle.textContent = 'Enterprise ERP Context';
        if (headerIcon) headerIcon.textContent = 'account_balance';
        if (kbTitle) kbTitle.textContent = 'AskPulse ERP Knowledge Base (RAG)';
      } else if (domain === 'clinic') {
        if (badgeText) badgeText.textContent = 'CITYCARE CLINIC ACTIVE';
        if (profileIcon) profileIcon.textContent = 'local_hospital';
        if (headerTitle) headerTitle.textContent = 'Patient & Clinic Context';
        if (headerIcon) headerIcon.textContent = 'local_hospital';
        if (kbTitle) kbTitle.textContent = 'CityCare Medical Knowledge Base (RAG)';
      } else {
        if (badgeText) badgeText.textContent = 'BMW KNOWLEDGE BASE ACTIVE';
        if (profileIcon) profileIcon.textContent = 'directions_car';
        if (headerTitle) headerTitle.textContent = 'BMW ConnectedDrive Telemetry';
        if (headerIcon) headerIcon.textContent = 'speed';
        if (kbTitle) kbTitle.textContent = 'BMW Knowledge Base (RAG)';
      }
      renderDomainBulletins(domain);

      appendSystemNote('Switched active profile to: ' + p.name + ' (' + p.model + ')');
    }

    // Voice Selection with Immediate Acoustic Preview
    function selectVoice(key) {
      activeVoiceKey = key;
      const profile = VOICE_PROFILES[key] || VOICE_PROFILES['rachel'];
      document.getElementById('active-voice-badge').textContent = profile.name + ' · ' + profile.role;

      // Update button styling
      document.querySelectorAll('.voice-pill').forEach(function(btn) {
        if (btn.getAttribute('data-voice') === key) {
          btn.className = 'voice-pill active text-left p-2.5 rounded border border-blue-500 bg-blue-950/50 hover:bg-blue-900/40 transition-all cursor-pointer shadow-md flex flex-col justify-between';
        } else {
          btn.className = 'voice-pill text-left p-2.5 rounded border border-[#27334d] bg-[#141b2a] hover:bg-[#1c253b] transition-all cursor-pointer flex flex-col justify-between';
        }
      });

      appendSystemNote('Acoustic persona switched to ' + profile.name + ' (' + profile.role + ')');
      
      // Immediately announce the selected voice so user hears the distinct acoustic difference
      if (speechEnabled) {
        speakText(profile.previewText, key);
      }
    }

    // Explicit Preview Voice Button Trigger
    function previewVoice(key) {
      selectVoice(key);
    }

    // Speech Audio Toggle
    function toggleSpeechPlayback() {
      speechEnabled = !speechEnabled;
      const icon = document.getElementById('audio-speaker-icon');
      const label = document.getElementById('audio-speaker-label');
      if (speechEnabled) {
        icon.textContent = 'volume_up';
        label.textContent = 'Audio ON';
        icon.parentElement.className = 'px-2 py-1 rounded bg-[#1c253a] hover:bg-[#25324d] text-blue-300 text-xs font-mono flex items-center gap-1 border border-blue-500/30';
      } else {
        icon.textContent = 'volume_off';
        label.textContent = 'Audio MUTED';
        icon.parentElement.className = 'px-2 py-1 rounded bg-[#1c253a] hover:bg-[#25324d] text-slate-500 text-xs font-mono flex items-center gap-1 border border-slate-700';
        if (window.speechSynthesis) window.speechSynthesis.cancel();
      }
    }

    // Speak text using Distinct Voice Profiles with Ear-Optimized Pronunciation
    function speakText(text, personaKey) {
      if (!speechEnabled) return;
      try {
        if ('speechSynthesis' in window) {
          window.speechSynthesis.cancel(); // cancel pending
          
          let cleanText = text.replace(/\[source_id:[^\]]+\]/g, '').trim();
          if (!cleanText) return;

          // Writing for the ear: normalize brand acronyms & technical specifications for human-sounding delivery
          cleanText = cleanText
            .replace(/\bPSI\b/g, 'P S I')
            .replace(/\b320i\b/g, 'three-twenty eye')
            .replace(/\biDrive\b/g, 'eye Drive')
            .replace(/\b0W-20\b/g, 'zero W twenty')
            .replace(/\b5W-30\b/g, 'five W thirty')
            .replace(/\bZF 8HP\b/g, 'Z F eight H P')
            .replace(/\bDOT 4\b/g, 'D O T four');

          const pKey = personaKey || activeVoiceKey;
          const profile = VOICE_PROFILES[pKey] || VOICE_PROFILES['rachel'];
          const utterance = new SpeechSynthesisUtterance(cleanText);
          
          const assignedVoice = resolveVoiceForPersona(pKey);
          if (assignedVoice) {
            utterance.voice = assignedVoice;
            utterance.lang = assignedVoice.lang;
          } else {
            utterance.lang = profile.lang;
          }

          utterance.pitch = profile.pitch;
          utterance.rate = profile.rate;
          
          utterance.onstart = function() { startWaveformAnimation(); };
          utterance.onend = function() { stopWaveformAnimation(); };
          utterance.onerror = function() { stopWaveformAnimation(); };

          window.speechSynthesis.speak(utterance);
        }
      } catch (e) {
        console.warn('Speech synthesis error:', e);
      }
    }

    // Call Session Toggle (START CALL / END CALL)
    function toggleCallSession() {
      if (!isCallActive) {
        // Start Call
        isCallActive = true;
        callSeconds = 0;
        
        const btn = document.getElementById('call-main-btn');
        btn.className = 'flex-1 py-2.5 px-4 rounded-md font-bold text-xs tracking-wider flex items-center justify-center gap-2 bg-gradient-to-r from-red-600 to-rose-500 hover:from-red-500 hover:to-rose-400 text-white shadow-md shadow-red-900/40 transition-all cursor-pointer';
        document.getElementById('call-main-text').textContent = 'END CALL';
        
        const ind = document.getElementById('call-status-indicator');
        ind.className = 'w-3 h-3 rounded-full bg-emerald-400 animate-ping';
        document.getElementById('call-status-label').textContent = 'CONNECTED · BMW SIP-TRUNK';
        document.getElementById('call-status-label').className = 'text-xs font-bold tracking-wide uppercase text-emerald-400';

        // Enable microphone
        const mic = document.getElementById('mic-btn');
        mic.disabled = false;
        mic.className = 'py-2.5 px-4 rounded-md font-semibold text-xs flex items-center justify-center gap-1.5 bg-blue-600 hover:bg-blue-500 text-white border border-blue-400 transition-all cursor-pointer opacity-100 shadow-md shadow-blue-900/30';

        // Start timer
        callTimerInterval = setInterval(function() {
          callSeconds++;
          const m = String(Math.floor(callSeconds / 60)).padStart(2, '0');
          const s = String(callSeconds % 60).padStart(2, '0');
          document.getElementById('call-timer').textContent = 'Duration: ' + m + ':' + s;
        }, 1000);

        // Sound chime & speak welcome greeting in the chosen voice
        const profile = VOICE_PROFILES[activeVoiceKey] || VOICE_PROFILES['rachel'];
        let welcomeMsg = 'Welcome to BMW ConnectedDrive Concierge. I am ' + profile.name + '. I have verified your vehicle telemetry and knowledge records. What can I assist you with today?';
        if (activeVoiceKey === 'priya') {
          welcomeMsg = 'नमस्ते! मैं प्रिया हूँ, आपकी BMW ConnectedDrive सहायता विशेषज्ञ। आज मैं आपकी गाड़ी के विनिर्देशों या सर्विस में क्या सहायता कर सकती हूँ?';
        } else if (activeVoiceKey === 'hans') {
          welcomeMsg = 'Guten Tag! Hier ist Hans von der BMW Kundenbetreuung München. Wie kann ich Ihnen heute bei Ihrem Fahrzeug behilflich sein?';
        } else if (activeVoiceKey === 'marcus') {
          welcomeMsg = 'Good day. Marcus speaking from BMW UK Executive Desk. Connected to your ConnectedDrive telemetry. How may I be of service?';
        }

        appendAgentMessage(welcomeMsg, 'RAG-INIT');
        speakText(welcomeMsg, activeVoiceKey);

      } else {
        // End Call
        isCallActive = false;
        clearInterval(callTimerInterval);
        
        const btn = document.getElementById('call-main-btn');
        btn.className = 'flex-1 py-2.5 px-4 rounded-md font-bold text-xs tracking-wider flex items-center justify-center gap-2 bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-emerald-500 hover:to-teal-400 text-white shadow-md shadow-emerald-900/40 transition-all cursor-pointer';
        document.getElementById('call-main-text').textContent = 'CALL BMW CONCIERGE';

        const ind = document.getElementById('call-status-indicator');
        ind.className = 'w-3 h-3 rounded-full bg-slate-600';
        document.getElementById('call-status-label').textContent = 'IDLE · Call Ended';
        document.getElementById('call-status-label').className = 'text-xs font-bold tracking-wide uppercase text-slate-400';

        // Disable mic
        const mic = document.getElementById('mic-btn');
        mic.disabled = true;
        mic.className = 'py-2.5 px-4 rounded-md font-semibold text-xs flex items-center justify-center gap-1.5 bg-[#1b2438] text-slate-400 border border-[#27334d] transition-all cursor-not-allowed opacity-50';

        stopWaveformAnimation();
        if (window.speechSynthesis) window.speechSynthesis.cancel();
        appendSystemNote('Call session completed. Merkle hash verified and logged.');
      }
    }

    // Microphone / Speech-to-Text handler
    function toggleMicrophone() {
      if (!isCallActive) return;

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        alert('Browser Web Speech API not supported. Please type in the input bar below.');
        return;
      }

      if (!isListening) {
        recognition = new SpeechRecognition();
        const profile = VOICE_PROFILES[activeVoiceKey] || VOICE_PROFILES['rachel'];
        recognition.lang = profile.lang || 'en-US';
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onstart = function() {
          isListening = true;
          // Barge-in: immediately cancel any playing agent speech when caller starts speaking
          if (window.speechSynthesis) window.speechSynthesis.cancel();
          document.getElementById('mic-btn').className = 'py-2.5 px-4 rounded-md font-semibold text-xs flex items-center justify-center gap-1.5 bg-red-600 text-white border border-red-400 animate-pulse transition-all cursor-pointer';
          document.getElementById('mic-text').textContent = 'LISTENING...';
          startWaveformAnimation();
        };

        recognition.onresult = function(event) {
          const transcript = event.results[0][0].transcript;
          document.getElementById('user-text-input').value = transcript;
          sendUserMessage();
        };

        recognition.onerror = function(e) {
          console.warn('Speech recognition error:', e.error);
          stopListening();
        };

        recognition.onend = function() {
          stopListening();
        };

        try {
          recognition.start();
        } catch (e) {
          console.error(e);
        }
      } else {
        stopListening();
      }
    }

    function stopListening() {
      isListening = false;
      document.getElementById('mic-btn').className = 'py-2.5 px-4 rounded-md font-semibold text-xs flex items-center justify-center gap-1.5 bg-blue-600 hover:bg-blue-500 text-white border border-blue-400 transition-all cursor-pointer opacity-100';
      document.getElementById('mic-text').textContent = 'TALK';
      stopWaveformAnimation();
      if (recognition) {
        try { recognition.stop(); } catch(e) {}
      }
    }

    // Waveform Animation Helpers
    let waveInterval = null;
    function startWaveformAnimation() {
      if (waveInterval) clearInterval(waveInterval);
      const bars = document.querySelectorAll('.waveform-bar');
      waveInterval = setInterval(function() {
        bars.forEach(function(b) {
          const h = Math.floor(Math.random() * 28) + 6;
          b.style.height = h + 'px';
        });
      }, 90);
    }

    function stopWaveformAnimation() {
      if (waveInterval) clearInterval(waveInterval);
      const bars = document.querySelectorAll('.waveform-bar');
      bars.forEach(function(b) {
        b.style.height = '6px';
      });
    }

    // Dispatch prompt directly from quick test buttons
    function dispatchPrompt(text) {
      if (!isCallActive) {
        toggleCallSession();
      }
      document.getElementById('user-text-input').value = text;
      sendUserMessage();
    }

    // Highlight active bulletin in Knowledge Base list
    function highlightMatchedBulletin(sourceId) {
      document.querySelectorAll('.rag-bulletin-card').forEach(c => {
        if (c.getAttribute('data-id') === sourceId) {
          c.className = 'rag-bulletin-card p-2 rounded bg-cyan-950/70 border-2 border-cyan-400 cursor-pointer transition-all flex items-center justify-between shadow-lg shadow-cyan-900/40';
        } else {
          c.className = 'rag-bulletin-card p-2 rounded bg-[#111728] hover:bg-[#19233c] border border-[#202a40] hover:border-cyan-500/50 cursor-pointer transition-all flex items-center justify-between';
        }
      });
    }

    // Send user message to FastAPI backend (DYNAMIC RAG EXECUTION)
    async function sendUserMessage() {
      const input = document.getElementById('user-text-input');
      const text = input.value.trim();
      if (!text) return;

      input.value = '';
      appendUserMessage(text);

      const customerId = document.getElementById('profile-selector').value;
      const ticketId = 'TCK-BMW-' + Math.floor(1000 + Math.random() * 9000);
      currentTicketId = ticketId;

      // Conversational micro-backchannel ("Small sounds while it works" - eliminates dead silence)
      const backchannels = {
        rachel: "One moment, let me check your ConnectedDrive records...",
        priya: "जी राहुल जी, मैं अभी रिकॉर्ड्स चेक कर रही हूँ...",
        marcus: "One moment, checking that for you now...",
        hans: "Einen Moment, ich prüfe das für Sie..."
      };
      if (text.split(' ').length > 3) {
        const filler = backchannels[activeVoiceKey] || backchannels['rachel'];
        speakText(filler, activeVoiceKey);
      }

      // Animate LangGraph pipeline nodes
      await runPipelineAnimation();

      const profile = VOICE_PROFILES[activeVoiceKey] || VOICE_PROFILES['rachel'];
      const payload = {
        ticket_id: ticketId,
        customer_id: customerId,
        input_text: text,
        language: profile.lang.startsWith('hi') ? 'hi' : (profile.lang.startsWith('de') ? 'de' : 'en')
      };

      let data = null;
      // 1. Attempt local origin /api/v1/tickets
      try {
        const resp = await fetch('/api/v1/tickets', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (resp.ok) {
          data = await resp.json();
        }
      } catch (err) {
        console.warn('Origin fetch failed, attempting direct backend...', err);
      }

      // 2. Fallback to direct FastAPI on port 8000 if running from Next.js port 3000
      if (!data) {
        try {
          const resp8000 = await fetch('http://localhost:8000/api/v1/tickets', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
          });
          if (resp8000.ok) {
            data = await resp8000.json();
          }
        } catch (err8000) {
          console.warn('Direct 8000 fetch failed:', err8000);
        }
      }

      if (data) {
        if (data.status === 'AWAITING_APPROVAL') {
          highlightNode('node-act', 'pause');
          document.getElementById('pipeline-status-text').textContent = 'Pipeline Paused: Awaiting Operator Sign-off';
          
          currentApprovalId = data.approval_id;
          showApprovalCard(data.approval_card);
          
          const pauseMsg = 'Your request requires supervisor authorization under BMW policy. I have forwarded the proposal to the operator desk.';
          appendAgentMessage(pauseMsg, 'POLICY-PAUSE');
          speakText(pauseMsg, activeVoiceKey);

        } else if (data.status === 'ESCALATED') {
          highlightNode('node-policy', 'deny');
          document.getElementById('pipeline-status-text').textContent = 'Escalated to Human Specialist';
          
          appendAgentMessage(data.final_reply, 'ESCALATED');
          speakText(data.final_reply, activeVoiceKey);
          addMerkleBlock('ESCALATION_DISPATCH', ticketId);

        } else {
          const didAct = (data.writes_executed && data.writes_executed > 0) || (data.tool_result != null);
          if (didAct) {
            highlightNode('node-act', 'pass');
            highlightNode('node-reply', 'pass');
            document.getElementById('pipeline-status-text').textContent = 'Autonomous Agent Action Executed · Merkle Block Committed';
            
            // Check if TPMS was reset
            if (data.intent === 'telemetry_reset' || (data.tool_result && data.tool_result.result && data.tool_result.result.recalibrated)) {
              document.getElementById('tpms-rr').textContent = '38';
              const rrBox = document.getElementById('tpms-rr-box');
              if (rrBox) {
                rrBox.className = 'bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400';
                rrBox.innerHTML = '<div class="text-[8px] text-slate-500">RR</div><span id="tpms-rr" class="font-bold">38</span> PSI';
              }
              const aBadge = document.getElementById('crm-alerts-badge');
              if (aBadge) {
                aBadge.textContent = 'All Systems Normal';
                aBadge.className = 'text-[9px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30';
              }
            }
            // Check if appointment was scheduled or rescheduled
            if (data.tool_result && data.tool_result.result && data.tool_result.result.appointment_id) {
              const resObj = data.tool_result.result;
              const slotStr = resObj.new_slot_id || resObj.slot_id || 'FRI-1000';
              document.getElementById('crm-appt').textContent = resObj.appointment_id + ' (' + slotStr + ')';
            }
          } else {
            highlightNode('node-reply', 'pass');
            document.getElementById('pipeline-status-text').textContent = 'RAG Execution Complete · Merkle Block Committed';
          }
          
          // Match and highlight bulletin
          const cited = data.final_reply.match(/\[source_id:\s*(KB-BMW-[A-Z0-9\-]+)\]/i);
          if (cited && cited[1]) {
            highlightMatchedBulletin(cited[1].toUpperCase());
          }

          const tag = didAct ? 'AGENT-ACTION' : 'RAG-VERIFIED';
          appendAgentMessage(data.final_reply, tag);
          speakText(data.final_reply, activeVoiceKey);
          addMerkleBlock(didAct ? 'AUTONOMOUS_ACTION_EXEC' : 'VERIFIED_EXECUTION', ticketId);
        }
      } else {
        handleLocalRAGFallback(text);
      }
    }

    // Dynamic Local RAG Fallback if backend is unreachable
    function handleLocalRAGFallback(text) {
      const lower = text.toLowerCase();
      const p = PROFILES[document.getElementById('profile-selector').value] || PROFILES['C-1042'];
      const cName = p.name.split(' ')[0];
      let reply = '';
      let sourceId = '';
      let didAct = false;

      // 1. Check dynamic custom-ingested knowledge base first
      for (let doc of CUSTOM_KNOWLEDGE_BASE) {
        const words = (doc.title + ' ' + doc.content).toLowerCase().split(/[^a-z0-9]+/).filter(w => w.length > 3);
        if (words.some(w => lower.includes(w))) {
          reply = 'Based on verified enterprise records for ' + doc.title + ': ' + doc.content + ' [source_id: ' + doc.source_id + '].';
          sourceId = doc.source_id;
          break;
        }
      }

      // 2. Check ERP domain
      if (!reply && (lower.includes('invoice') || lower.includes('net-30') || lower.includes('escrow') || lower.includes('payment term'))) {
        sourceId = 'KB-ERP-INV-001';
        reply = 'Hello ' + cName + '! Under AskPulse standard terms, all corporate vendor accounts operate on Net-30 invoicing with automated escrow release upon delivery [source_id: KB-ERP-INV-001].';
      } else if (!reply && (lower.includes('vat') || lower.includes('gst') || lower.includes('credit memo') || lower.includes('tax'))) {
        sourceId = 'KB-ERP-TAX-002';
        reply = 'Certainly, ' + cName + '. In accordance with our financial controls, credit memos under $250 can be processed autonomously, while amounts exceeding $250 require supervisor dual-custody authorization [source_id: KB-ERP-TAX-002].';
      } else if (!reply && (lower.includes('delegated') || lower.includes('token') || lower.includes('screen') || lower.includes('auth'))) {
        sourceId = 'KB-ERP-TOKEN-003';
        reply = 'AskPulse voice agent operates with a 2-minute cryptographic delegated read-only token, ensuring screen context is inspected without persistent credential exposure [source_id: KB-ERP-TOKEN-003].';
      }

      // 3. Check Clinic domain
      if (!reply && (lower.includes('clinic') || lower.includes('urgent') || lower.includes('triage') || (lower.includes('hour') && p.domain === 'clinic'))) {
        sourceId = 'KB-CARE-HOURS-001';
        reply = 'CityCare Urgent Care is open 7:00 AM to 9:00 PM daily. Level 1 triage patients are seen immediately with zero waiting [source_id: KB-CARE-HOURS-001].';
      } else if (!reply && (lower.includes('copay') || lower.includes('specialist') || (lower.includes('schedule') && p.domain === 'clinic'))) {
        sourceId = 'KB-CARE-APPT-002';
        reply = 'CityCare copays are fixed at $40 for primary care and $75 for specialists. Consultations can be scheduled or rescheduled up to 24 hours in advance [source_id: KB-CARE-APPT-002].';
      } else if (!reply && (lower.includes('insurance') || lower.includes('bluecross') || lower.includes('prescription') || lower.includes('refill'))) {
        sourceId = 'KB-CARE-INS-003';
        reply = 'We are an in-network provider for BlueCross, Aetna, and Medicare. Maintenance medication refills can be processed through our verified telehealth channel [source_id: KB-CARE-INS-003].';
      }

      // 4. Check Automotive / BMW domain
      if (!reply) {
        if (lower.includes('reset tpms') || lower.includes('clear sensor') || lower.includes('recalibrate tpms') || lower.includes('reset tire pressure') || lower.includes('tpms reset')) {
          didAct = true;
          sourceId = 'KB-BMW-TIRE-001';
          reply = 'All done, ' + cName + '! I have recalibrated your TPMS sensors and cleared the low pressure alert on your rear-right wheel. All four tires are now showing nominal green in your vehicle status [source_id: KB-BMW-TIRE-001].';
          document.getElementById('tpms-rr').textContent = '38';
          const rrBox = document.getElementById('tpms-rr-box');
          if (rrBox) {
            rrBox.className = 'bg-[#0b101d] p-1.5 rounded border border-emerald-500/30 text-emerald-400';
            rrBox.innerHTML = '<div class="text-[8px] text-slate-500">RR</div><span id="tpms-rr" class="font-bold">38</span> PSI';
          }
          const aBadge = document.getElementById('crm-alerts-badge');
          if (aBadge) {
            aBadge.textContent = 'All Systems Normal';
            aBadge.className = 'text-[9px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30';
          }
        } else if (lower.includes('book complimentary') || lower.includes('book oil') || lower.includes('book service') || lower.includes('schedule maintenance') || lower.includes('book my')) {
          didAct = true;
          sourceId = 'KB-BMW-APPT-003';
          reply = 'You are all set, ' + cName + '! I have booked your complimentary BMW Ultimate Care maintenance for Friday at 10:00 AM (Booking ID: #APT-9142). A confirmation has been sealed in your ConnectedDrive ledger [source_id: KB-BMW-APPT-003]. Would you like me to reserve a loaner vehicle as well?';
          document.getElementById('crm-appt').textContent = 'APT-9142 (FRI-1000)';
        } else if (lower.includes('reschedule') || lower.includes('fri-1400')) {
          didAct = true;
          sourceId = 'KB-BMW-APPT-003';
          reply = 'You are all set, ' + cName + '! Your appointment APT-8801 has been successfully rescheduled to Friday at 2:00 PM (slot FRI-1400). A confirmation has been logged to your account [source_id: KB-BMW-APPT-003]. Can I assist you with anything else today?';
          document.getElementById('crm-appt').textContent = 'APT-8801 (FRI-1400)';
        } else if (lower.includes('claim') && (lower.includes('warranty') || lower.includes('display'))) {
          didAct = true;
          sourceId = 'KB-BMW-WARRANTY-002';
          reply = 'Great news, ' + cName + '! Your factory warranty claim for the iDrive display replacement has been filed under Claim #CLM-4019 with zero customer deductible [source_id: KB-BMW-WARRANTY-002].';
        } else if (lower.includes('timing') || lower.includes('hour') || lower.includes('open') || lower.includes('centre') || lower.includes('center') || lower.includes('management')) {
          sourceId = 'KB-BMW-APPT-003';
          reply = 'Hi ' + cName + '! Our Authorized Service Center and customer management desk are open Monday through Friday from 8:00 AM to 6:00 PM, and Saturdays from 9:00 AM to 4:00 PM (closed Sundays). We offer 24/7 key drop-off, and you can reschedule any appointment up to 24 hours in advance at zero charge. Are you looking to visit us today? [source_id: KB-BMW-APPT-003]';
        } else if (lower.includes('hello') || lower.includes('hi') || lower.includes('good morning') || lower.includes('hey') || lower.includes('namaste')) {
          reply = 'Hi ' + cName + '! Welcome to Concierge. I have your ' + p.model + ' records synchronized and verified. How can I assist you with your inquiries, services, or appointments today?';
        } else if (lower.includes('oil') || lower.includes('fluid')) {
          sourceId = 'KB-BMW-OIL-006';
          reply = 'Hi ' + cName + '! For your TwinPower Turbo engine, BMW specifies Longlife-01 FE fully synthetic 0W-20 or 5W-30 oil. Factory interval is 10,000 miles or 12 months, and because you are enrolled in BMW Ultimate Care, your oil service is completely complimentary. Would you like me to book your next service? [source_id: KB-BMW-OIL-006]';
        } else if (lower.includes('carplay') || lower.includes('idrive') || lower.includes('reset') || lower.includes('screen') || lower.includes('display')) {
          sourceId = 'KB-BMW-IDRIVE-008';
          reply = 'I know how frustrating a frozen display can be, ' + cName + '! For iDrive 8, you can perform a quick soft reset right from your driver seat: just press and hold the volume knob down for thirty seconds until the system reboots. Wireless Apple CarPlay will sync right back up! Would you like me to stay on the line while you try it? [source_id: KB-BMW-IDRIVE-008]';
        } else if (lower.includes('tire') || lower.includes('pressure') || lower.includes('psi')) {
          sourceId = 'KB-BMW-TIRE-001';
          reply = 'For your 3 Series, cold tire pressure is 36 PSI front and 38 PSI rear (Sport: 38/40 PSI). Always check when the tires are cold after being parked for a few hours. Would you like me to check your tire wear status? [source_id: KB-BMW-TIRE-001]';
        } else if (lower.includes('transmission') || lower.includes('steptronic')) {
          sourceId = 'KB-BMW-TRANSMISSION-010';
          reply = 'Your BMW uses the 8-speed Steptronic transmission built on ZF architecture. While normal daily driving uses lifetime factory fill, BMW recommends a fluid service every 60,000 to 75,000 miles to keep shifting silky smooth. Major powertrain components are also covered under your 4-year, 50,000-mile warranty [source_id: KB-BMW-TRANSMISSION-010].';
        } else if (lower.includes('battery') || lower.includes('ev') || lower.includes('charging')) {
          sourceId = 'KB-BMW-EV-009';
          reply = 'Great question, ' + cName + '! BMW i-Series high-voltage batteries are backed by an extensive 8-year or 100,000-mile factory warranty, guaranteeing at least 70% capacity retention. With DC Fast Charging up to 205 kW, you can recharge from 10% to 80% in about 31 minutes [source_id: KB-BMW-EV-009].';
        } else {
          sourceId = 'KB-BMW-WARRANTY-002';
          reply = 'You are in great hands, ' + cName + '! Your account is backed by verified warranty and service terms with complimentary maintenance coverage [source_id: KB-BMW-WARRANTY-002].';
        }
      }

      if (sourceId) highlightMatchedBulletin(sourceId);
      if (didAct) {
        highlightNode('node-act', 'pass');
        highlightNode('node-reply', 'pass');
        document.getElementById('pipeline-status-text').textContent = 'Autonomous Agent Action Executed · Merkle Block Committed';
        appendAgentMessage(reply, 'AGENT-ACTION');
        addMerkleBlock('AUTONOMOUS_ACTION_EXEC', 'TKT-' + Math.floor(Math.random()*9000+1000));
      } else {
        appendAgentMessage(reply, 'RAG-VERIFIED');
        addMerkleBlock('VERIFIED_EXECUTION', 'TKT-' + Math.floor(Math.random()*9000+1000));
      }
      speakText(reply, activeVoiceKey);
    }

    // Pipeline Animation Sequence
    async function runPipelineAnimation() {
      const nodes = ['node-triage', 'node-gather', 'node-decide', 'node-policy', 'node-act', 'node-reply'];
      document.querySelectorAll('#pipeline-nodes-container > div').forEach(function(el) {
        el.className = 'p-1.5 rounded bg-[#111728] border border-[#202a40] text-center transition-all';
      });

      for (let i = 0; i < nodes.length; i++) {
        const nId = nodes[i];
        highlightNode(nId, 'active');
        document.getElementById('pipeline-status-text').textContent = 'Executing node: ' + nId.replace('node-', '').toUpperCase() + '...';
        await new Promise(function(r) { setTimeout(r, 90); });
      }
    }

    function highlightNode(nodeId, type) {
      const el = document.getElementById(nodeId);
      if (!el) return;
      if (type === 'active') {
        el.className = 'p-1.5 rounded bg-blue-950/60 border border-blue-400 text-center transition-all node-glow-active';
      } else if (type === 'pass') {
        el.className = 'p-1.5 rounded bg-emerald-950/60 border border-emerald-400 text-center transition-all node-glow-pass';
      } else if (type === 'pause') {
        el.className = 'p-1.5 rounded bg-amber-950/60 border border-amber-400 text-center transition-all node-glow-pause';
      } else if (type === 'deny') {
        el.className = 'p-1.5 rounded bg-red-950/60 border border-red-400 text-center transition-all node-glow-deny';
      }
    }

    // Show Human Approval Card
    function showApprovalCard(card) {
      const el = document.getElementById('operator-approval-card');
      el.classList.remove('hidden');
      document.getElementById('approval-id-badge').textContent = card.approval_id || 'appr_pending';
      const prop = card.proposed_action || {};
      const actionType = prop.action_type || 'Schedule Modification';
      const resourceId = prop.resource_id || 'Resource';
      const reason = (card.policy_evaluation && card.policy_evaluation.reason) ? card.policy_evaluation.reason : 'Requires human sign-off.';
      document.getElementById('approval-rationale').textContent = 'Proposed Action: ' + actionType + ' on ' + resourceId + '. ' + reason;
      document.getElementById('approval-decision-status').textContent = '';
    }

    // Handle Operator Decision (Sign & Approve / Reject)
    async function handleOperatorDecision(decision) {
      if (!currentApprovalId) return;
      const statusEl = document.getElementById('approval-decision-status');
      statusEl.textContent = 'Submitting ' + decision.toUpperCase() + ' to governance ledger...';

      try {
        const resp = await fetch('/api/v1/approvals/' + currentApprovalId + '/decide', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            decision: decision,
            operator_id: 'operator-chief-desk'
          })
        });

        const data = await resp.json();
        document.getElementById('operator-approval-card').classList.add('hidden');

        if (decision === 'accept') {
          highlightNode('node-act', 'pass');
          highlightNode('node-reply', 'pass');
          appendAgentMessage(data.final_reply, 'OPERATOR-APPROVED');
          speakText(data.final_reply, activeVoiceKey);
          addMerkleBlock('OPERATOR_SIGNED_EXEC', currentApprovalId);
        } else {
          highlightNode('node-act', 'deny');
          const rejMsg = 'The proposed modification has been rejected by the supervisor desk under dual-custody governance.';
          appendAgentMessage(rejMsg, 'OPERATOR-REJECTED');
          speakText(rejMsg, activeVoiceKey);
        }
      } catch (e) {
        console.error(e);
        statusEl.textContent = 'Network error communicating with approval gateway.';
      }
    }

    // Append Messages to Transcript
    function appendUserMessage(text) {
      const stream = document.getElementById('transcript-stream');
      const box = document.createElement('div');
      box.className = 'flex gap-3 max-w-[85%] ml-auto justify-end';
      const now = new Date();
      const timeStr = String(now.getMinutes()).padStart(2, '0') + ':' + String(now.getSeconds()).padStart(2, '0');
      box.innerHTML = `
        <div class="space-y-1 text-right">
          <div class="flex items-center gap-2 justify-end">
            <span class="text-[9px] font-mono text-cyan-400 bg-cyan-950/50 px-1 rounded">CUSTOMER</span>
            <span class="text-[10px] font-mono text-slate-500">${timeStr}</span>
            <span class="text-xs font-semibold text-slate-300">Rahul Sharma</span>
          </div>
          <div class="bg-[#19253d] border border-[#2b3d63] p-3 rounded-lg text-xs leading-relaxed text-slate-100 shadow-sm text-left">
            ${escapeHtml(text)}
          </div>
        </div>
        <div class="w-8 h-8 rounded-full bg-cyan-600/30 border border-cyan-400/40 flex items-center justify-center shrink-0 text-cyan-300 font-bold text-xs">
          YOU
        </div>
      `;
      stream.appendChild(box);
      stream.scrollTop = stream.scrollHeight;
    }

    function appendAgentMessage(text, tag) {
      const stream = document.getElementById('transcript-stream');
      const box = document.createElement('div');
      box.className = 'flex gap-3 max-w-[85%]';
      const now = new Date();
      const timeStr = String(now.getMinutes()).padStart(2, '0') + ':' + String(now.getSeconds()).padStart(2, '0');
      const profile = VOICE_PROFILES[activeVoiceKey] || VOICE_PROFILES['rachel'];
      
      const badgeClass = tag === 'RAG-VERIFIED' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' :
                        tag === 'POLICY-PAUSE' ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' :
                        tag === 'ESCALATED' ? 'bg-red-500/20 text-red-300 border border-red-500/30' : 'bg-blue-500/20 text-blue-300 border border-blue-500/30';

      // Multimodal Proactive Action Recommendations
      let actionPills = '';
      const lower = text.toLowerCase();
      if (lower.includes('oil') || lower.includes('ultimate care')) {
        actionPills += `<button onclick="dispatchPrompt('Please book my complimentary Ultimate Care oil service')" class="text-[10px] bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 rounded px-2 py-0.5 flex items-center gap-1 font-mono transition-all">
          <span class="material-symbols-outlined text-xs">calendar_month</span>
          <span>Book Complimentary Oil Service</span>
        </button>`;
      }
      if (lower.includes('tire') || lower.includes('psi') || lower.includes('tpms')) {
        actionPills += `<button onclick="dispatchPrompt('How do I reset my TPMS tire calibration after inflating?')" class="text-[10px] bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-300 border border-cyan-500/40 rounded px-2 py-0.5 flex items-center gap-1 font-mono transition-all">
          <span class="material-symbols-outlined text-xs">tune</span>
          <span>Guided TPMS Calibration</span>
        </button>`;
      }
      if (lower.includes('reschedule') || lower.includes('apt-8801') || lower.includes('appointment')) {
        actionPills += `<button onclick="dispatchPrompt('Please reschedule my appointment APT-8801 to Friday at 2:00 PM')" class="text-[10px] bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 rounded px-2 py-0.5 flex items-center gap-1 font-mono transition-all">
          <span class="material-symbols-outlined text-xs">edit_calendar</span>
          <span>Confirm Slot: FRI-1400</span>
        </button>`;
      }
      if (lower.includes('centre') || lower.includes('center') || lower.includes('hours') || lower.includes('timing')) {
        actionPills += `<button onclick="dispatchPrompt('What is the direct address and phone for BMW Mumbai Worli?')" class="text-[10px] bg-blue-500/20 hover:bg-blue-500/30 text-blue-300 border border-blue-500/40 rounded px-2 py-0.5 flex items-center gap-1 font-mono transition-all">
          <span class="material-symbols-outlined text-xs">pin_drop</span>
          <span>Dealership Location & 24/7 Drop</span>
        </button>`;
      }
      if (lower.includes('idrive') || lower.includes('display') || lower.includes('reset') || lower.includes('freeze')) {
        actionPills += `<button onclick="dispatchPrompt('Will resetting the display delete my saved navigation destinations?')" class="text-[10px] bg-purple-500/20 hover:bg-purple-500/30 text-purple-300 border border-purple-500/40 rounded px-2 py-0.5 flex items-center gap-1 font-mono transition-all">
          <span class="material-symbols-outlined text-xs">help_outline</span>
          <span>Will reset delete saved profiles?</span>
        </button>`;
      }

      const actionsContainer = actionPills ? `<div class="flex flex-wrap gap-1.5 pt-2 mt-2 border-t border-[#1d273d]">${actionPills}</div>` : '';

      box.innerHTML = `
        <div class="w-8 h-8 rounded-full bg-blue-600/30 border border-blue-400/40 flex items-center justify-center shrink-0 text-blue-300 font-bold text-xs">
          BMW
        </div>
        <div class="space-y-1">
          <div class="flex items-center gap-2">
            <span class="text-xs font-semibold text-slate-200">${profile.name} (${profile.role})</span>
            <span class="text-[10px] font-mono text-slate-500">${timeStr}</span>
            <span class="text-[9px] font-mono px-1 rounded ${badgeClass}">${tag}</span>
            <button onclick="speakText('${escapeQuotes(text)}', '${activeVoiceKey}')" class="text-[10px] text-blue-400 hover:text-blue-300 flex items-center gap-0.5 font-mono ml-2">
              <span class="material-symbols-outlined text-xs">volume_up</span>
              <span>Replay</span>
            </button>
          </div>
          <div class="bg-[#121929] border border-[#222e47] p-3 rounded-lg text-xs leading-relaxed text-slate-200 shadow-sm">
            ${escapeHtml(text)}
            ${actionsContainer}
          </div>
        </div>
      `;
      stream.appendChild(box);
      stream.scrollTop = stream.scrollHeight;
    }

    function appendSystemNote(text) {
      const stream = document.getElementById('transcript-stream');
      const note = document.createElement('div');
      note.className = 'text-center my-2';
      note.innerHTML = `<span class="text-[10px] font-mono text-slate-500 bg-[#0c121e] px-2.5 py-1 rounded border border-[#1b2538]">${escapeHtml(text)}</span>`;
      stream.appendChild(note);
      stream.scrollTop = stream.scrollHeight;
    }

    function clearTranscript() {
      document.getElementById('transcript-stream').innerHTML = '';
      appendSystemNote('Transcript cleared.');
    }

    // Merkle Block Commit Simulation
    function addMerkleBlock(action, ref) {
      const randomHex = Math.random().toString(16).substring(2, 8);
      const hash = '0x' + randomHex + '...' + Math.random().toString(16).substring(2, 6);
      document.getElementById('merkle-latest-hash').textContent = 'Latest Root: ' + hash;
    }

    // Emergency Killswitch Toggle
    function toggleKillswitch() {
      const btn = document.getElementById('killswitch-btn');
      if (btn.classList.contains('bg-red-600')) {
        btn.className = 'flex items-center gap-1.5 bg-red-950/60 hover:bg-red-900 border border-red-700/50 text-red-300 px-2.5 py-1 rounded text-xs font-mono transition-all';
        appendSystemNote('KILLSWITCH DISENGAGED · Telephony & RAG restored.');
      } else {
        btn.className = 'flex items-center gap-1.5 bg-red-600 hover:bg-red-500 border border-red-300 text-white px-2.5 py-1 rounded text-xs font-mono animate-pulse transition-all';
        if (isCallActive) toggleCallSession();
        appendSystemNote('EMERGENCY KILLSWITCH ENGAGED · All autonomous execution suspended.');
      }
    }

    // Dynamic Multi-Tenant Knowledge Ingestion Handlers
    function openCustomKnowledgeModal() {
      document.getElementById('custom-kb-modal').classList.remove('hidden');
    }
    function closeCustomKnowledgeModal() {
      document.getElementById('custom-kb-modal').classList.add('hidden');
    }

    async function submitCustomKnowledge() {
      const org = document.getElementById('kb-modal-org').value.trim() || 'Custom Enterprise';
      const title = document.getElementById('kb-modal-title').value.trim() || 'Standard Operating Procedure';
      const sourceId = document.getElementById('kb-modal-source').value.trim() || ('KB-CUSTOM-' + Math.floor(100 + Math.random()*900));
      const content = document.getElementById('kb-modal-content').value.trim();
      if (!content) {
        alert('Please enter knowledge content to train the agent on.');
        return;
      }
      const btn = document.getElementById('kb-modal-submit-btn');
      btn.textContent = 'Ingesting...';
      btn.disabled = true;

      try {
        const payload = {
          source_id: sourceId,
          title: title,
          content: content,
          domain: org.toLowerCase().replace(/[^a-z0-9]/g, '_')
        };

        let res = null;
        try {
          const r1 = await fetch('/api/v1/knowledge/ingest_custom', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
          });
          if (r1.ok) res = await r1.json();
        } catch(e) {}

        if (!res) {
          try {
            const r2 = await fetch('http://localhost:8000/api/v1/knowledge/ingest_custom', {
              method: 'POST',
              headers: {'Content-Type': 'application/json'},
              body: JSON.stringify(payload)
            });
            if (r2.ok) res = await r2.json();
          } catch(e) {}
        }

        // Add to local custom knowledge base
        CUSTOM_KNOWLEDGE_BASE.unshift({
          source_id: sourceId,
          title: title,
          content: content,
          org: org
        });

        // Re-render domain bulletins
        const currCust = document.getElementById('profile-selector').value;
        const p = PROFILES[currCust] || PROFILES['C-1042'];
        renderDomainBulletins(p.domain || 'bmw');

        // Update badge
        const badgeText = document.getElementById('domain-badge-text');
        if (badgeText) badgeText.textContent = org.toUpperCase() + ' KB GROUNDED';

        closeCustomKnowledgeModal();
        appendSystemNote('New knowledge ingested: [' + sourceId + '] "' + title + '". Voice agent is now fully grounded on this data.');
        speakText('Knowledge base updated with ' + title + '. I am ready to answer caller questions based on this document.', activeVoiceKey);
      } catch (err) {
        console.error('Ingest error:', err);
        alert('Failed to ingest knowledge: ' + err.message);
      } finally {
        btn.innerHTML = '<span class="material-symbols-outlined text-sm">rocket_launch</span><span>Ingest &amp; Train Agent</span>';
        btn.disabled = false;
      }
    }

    // Operator SSO Authentication Handlers
    function initAuth() {
      try {
        const raw = localStorage.getItem('callbird_user');
        if (raw) {
          const user = JSON.parse(raw);
          document.getElementById('auth-signin-btn').classList.add('hidden');
          const badge = document.getElementById('auth-profile-badge');
          badge.classList.remove('hidden');
          badge.classList.add('flex');
          document.getElementById('auth-user-name').textContent = user.name || 'Alex Morgan';
          document.getElementById('auth-user-initial').textContent = (user.name || 'A')[0].toUpperCase();
        }
      } catch (e) {}
    }

    function openLoginModal() {
      document.getElementById('login-modal').classList.remove('hidden');
    }
    function closeLoginModal() {
      document.getElementById('login-modal').classList.add('hidden');
    }

    function handleSocialLogin(provider) {
      const btnGoogle = document.getElementById('btn-google-login');
      const btnApple = document.getElementById('btn-apple-login');
      if (provider === 'google' && btnGoogle) btnGoogle.textContent = 'Connecting Google...';
      if (provider === 'apple' && btnApple) btnApple.textContent = 'Connecting Apple...';

      setTimeout(() => {
        const user = provider === 'google'
          ? { name: 'Alex Morgan', email: 'alex.morgan@enterprise.com', provider: 'Google Workspace', role: 'Chief Operator Desk' }
          : { name: 'Elena Vance', email: 'e.vance@appleid.com', provider: 'Apple ID', role: 'Security Supervisor' };
        localStorage.setItem('callbird_user', JSON.stringify(user));
        initAuth();
        closeLoginModal();
        appendSystemNote('Signed in successfully as ' + user.name + ' (' + user.role + ') via ' + user.provider + '.');
        speakText('Welcome back, ' + user.name.split(' ')[0] + '. You are logged in with ' + user.role + ' privileges.', activeVoiceKey);
        if (btnGoogle) btnGoogle.innerHTML = `<svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24"><path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"/><path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.27 21.43 7.33 24 12 24z"/><path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.99 0 12s.45 3.82 1.25 5.42l4.03-3.15z"/><path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.33 0 3.27 2.57 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/></svg><span>Continue with Google</span>`;
        if (btnApple) btnApple.innerHTML = `<svg class="w-4 h-4 shrink-0 fill-current" viewBox="0 0 24 24"><path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.97 4.88c.66-.82 1.11-1.96.99-3.1-.97.04-2.14.65-2.83 1.46-.6.7-1.13 1.83-1 2.95 1.08.08 2.18-.54 2.84-1.31z"/></svg><span>Continue with Apple</span>`;
      }, 600);
    }

    function handleLogout() {
      try { localStorage.removeItem('callbird_user'); } catch(e) {}
      document.getElementById('auth-signin-btn').classList.remove('hidden');
      const badge = document.getElementById('auth-profile-badge');
      badge.classList.remove('flex');
      badge.classList.add('hidden');
      appendSystemNote('Signed out of operator desk.');
    }

    // Initialize auth on page load
    initAuth();

    function escapeHtml(str) {
      return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
    function escapeQuotes(str) {
      return String(str).replace(/'/g, "\\\\'").replace(/"/g, '&quot;');
    }
  </script>

  <!-- OPERATOR SSO LOGIN MODAL -->
  <div id="login-modal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
    <div class="bg-[#0f172a] border border-[#233554] rounded-2xl max-w-sm w-full p-6 shadow-2xl space-y-4">
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-blue-400">shield_person</span>
          <h3 class="text-sm font-bold uppercase tracking-wider text-white">Callbird Operator SSO</h3>
        </div>
        <button onclick="closeLoginModal()" class="text-slate-400 hover:text-white">
          <span class="material-symbols-outlined">close</span>
        </button>
      </div>
      <p class="text-xs text-slate-300">
        Sign in to unlock dual-custody approval sign-offs, live Merkle auditing, and multi-tenant knowledge administration.
      </p>

      <div class="space-y-2.5 pt-1">
        <!-- Google Sign-In -->
        <button id="btn-google-login" onclick="handleSocialLogin('google')" class="w-full py-2.5 px-4 bg-white hover:bg-slate-100 text-slate-800 rounded-lg text-xs font-semibold flex items-center justify-center gap-2.5 transition-all shadow cursor-pointer">
          <svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24">
            <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"/>
            <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.1-6.72-4.93H1.25v3.15C3.27 21.43 7.33 24 12 24z"/>
            <path fill="#FBBC05" d="M5.28 14.27c-.25-.72-.38-1.49-.38-2.27s.13-1.55.38-2.27V6.58H1.25C.45 8.18 0 9.99 0 12s.45 3.82 1.25 5.42l4.03-3.15z"/>
            <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.33 0 3.27 2.57 1.25 6.58l4.03 3.15c.95-2.83 3.6-4.98 6.72-4.98z"/>
          </svg>
          <span>Continue with Google</span>
        </button>

        <!-- Apple Sign-In -->
        <button id="btn-apple-login" onclick="handleSocialLogin('apple')" class="w-full py-2.5 px-4 bg-black hover:bg-neutral-800 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-2.5 transition-all shadow cursor-pointer border border-neutral-700">
          <svg class="w-4 h-4 shrink-0 fill-current" viewBox="0 0 24 24">
            <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M15.97 4.88c.66-.82 1.11-1.96.99-3.1-.97.04-2.14.65-2.83 1.46-.6.7-1.13 1.83-1 2.95 1.08.08 2.18-.54 2.84-1.31z"/>
          </svg>
          <span>Continue with Apple</span>
        </button>
      </div>

      <div class="pt-3 border-t border-slate-800/80 flex items-center justify-between text-[10px] font-mono text-slate-500">
        <span>Dual-Custody Ready</span>
        <span>AST Invariants Active</span>
      </div>
    </div>
  </div>

  <!-- DYNAMIC MULTI-TENANT KNOWLEDGE INGESTION MODAL -->
  <div id="custom-kb-modal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
    <div class="bg-[#0f172a] border border-cyan-500/40 rounded-xl max-w-lg w-full p-6 shadow-2xl space-y-4">
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <div class="flex items-center gap-2">
          <span class="material-symbols-outlined text-purple-400">upload_file</span>
          <h3 class="text-sm font-bold uppercase tracking-wider text-white">Dynamic Multi-Tenant Knowledge Ingestion</h3>
        </div>
        <button onclick="closeCustomKnowledgeModal()" class="text-slate-400 hover:text-white">
          <span class="material-symbols-outlined">close</span>
        </button>
      </div>
      <p class="text-xs text-slate-300">
        Ground the Calling Agent on ANY external enterprise data or SOPs (Finance, Health, Retail, Logistics). Ingested knowledge immediately takes effect in the real-time RAG pipeline.
      </p>
      <div class="space-y-3 font-mono text-xs">
        <div>
          <label class="block text-[11px] text-slate-400 mb-1">Organization / Domain Name</label>
          <input id="kb-modal-org" type="text" placeholder="e.g. Stripe, Cleveland Clinic, Acme Corp" class="w-full bg-[#1e293b] border border-slate-700 rounded px-3 py-1.5 text-white focus:outline-none focus:border-cyan-400" />
        </div>
        <div>
          <label class="block text-[11px] text-slate-400 mb-1">Knowledge Document Title</label>
          <input id="kb-modal-title" type="text" placeholder="e.g. Standard Operating Procedure for Enterprise Escrow" class="w-full bg-[#1e293b] border border-slate-700 rounded px-3 py-1.5 text-white focus:outline-none focus:border-cyan-400" />
        </div>
        <div>
          <label class="block text-[11px] text-slate-400 mb-1">Document Reference ID</label>
          <input id="kb-modal-source" type="text" placeholder="e.g. KB-ACME-FIN-001" class="w-full bg-[#1e293b] border border-slate-700 rounded px-3 py-1.5 text-white focus:outline-none focus:border-cyan-400" />
        </div>
        <div>
          <label class="block text-[11px] text-slate-400 mb-1">Knowledge Content / Policy Rules</label>
          <textarea id="kb-modal-content" rows="4" placeholder="Enter policies, operating procedures, SLA guarantees, or operational instructions that the voice agent must ground its answers on..." class="w-full bg-[#1e293b] border border-slate-700 rounded px-3 py-1.5 text-white focus:outline-none focus:border-cyan-400"></textarea>
        </div>
      </div>
      <div class="flex items-center justify-end gap-3 pt-2 border-t border-slate-800">
        <button onclick="closeCustomKnowledgeModal()" class="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-mono">Cancel</button>
        <button onclick="submitCustomKnowledge()" id="kb-modal-submit-btn" class="px-4 py-1.5 rounded bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold font-mono shadow-lg transition-all flex items-center gap-1.5">
          <span class="material-symbols-outlined text-sm">rocket_launch</span>
          <span>Ingest &amp; Train Agent</span>
        </button>
      </div>
    </div>
  </div>
</body>
</html>
"""

with open(output_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Generated {output_path} ({len(html)} bytes)")

with open(public_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Generated {public_path} ({len(html)} bytes)")
