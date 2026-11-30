"""Real-time WebSocket voice handler for bidirectional audio streaming.

Architecture:
┌─────────┐     WebSocket (PCM 16kHz)     ┌──────────────┐
│  ZIWO   │ ◄──────────────────────────── │   Voice WS   │
│ Channel │ ────────────────────────────► │   Handler    │
└─────────┘                               └──────┬───────┘
                                                  │
                            ┌─────────────────────┼───────────────────────┐
                            │                     │                       │
                       ┌────▼────┐          ┌─────▼─────┐          ┌─────▼─────┐
                       │   STT   │          │ LangGraph │          │    TTS    │
                       │ Engine  │ ───────► │ 7-Node    │ ───────► │  Engine   │
                       └─────────┘          │ Workflow  │          └───────────┘
                                            └───────────┘

Flow:
1. Caller audio arrives via WebSocket as PCM chunks
2. STT engine transcribes in real-time (interim + final results)
3. Final transcript feeds into LangGraph workflow
4. Agent reply text goes through TTS
5. Synthesized audio streams back via WebSocket to caller
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
import logging
from typing import Any, Dict, Optional
import os

from voice.session import CallSession, CallSessionManager, CallState, TranscriptRole
from voice.speech import (
    BaseSTTEngine,
    BaseTTSEngine,
    TTSVoice,
    create_stt_engine,
    create_tts_engine,
)

# Optional Agora integration
AGORA_ENABLED = os.getenv("AGORA_ENABLED", "false").lower() in ["true", "1", "yes"]
if AGORA_ENABLED:
    try:
        from adapters.agora_voice import get_agora_manager, create_voice_agent_channel
        logger.info("Agora voice integration enabled")
    except ImportError as e:
        logger.warning(f"AGORA_ENABLED=true but Agora SDK not available: {e}")
        AGORA_ENABLED = False

logger = logging.getLogger("voice.websocket")


class SileroVADDetector:
    """Neural Voice Activity Detection using open-source Silero VAD (snakers4/silero-vad)."""

    def __init__(self, threshold: float = 0.5, sample_rate: int = 16000):
        self.threshold = threshold
        self.sample_rate = sample_rate
        self._model = None
        self._available = False
        self._load()

    def _load(self):
        try:
            from silero_vad import load_silero_vad
            self._model = load_silero_vad()
            self._available = True
            logger.info("Silero VAD initialized successfully")
        except Exception as e:
            logger.warning(f"Silero VAD unavailable, fallback to energy silence: {e}")
            self._model = None
            self._available = False

    def is_speech(self, chunk: bytes) -> bool:
        """Evaluate if 16kHz 16-bit PCM bytes contain human speech."""
        if not self._available or not self._model:
            return True

        try:
            import numpy as np
            import torch
            audio_np = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
            if len(audio_np) < 512:
                return True
            tensor = torch.from_numpy(audio_np)
            prob = self._model(tensor[:512], self.sample_rate).item()
            return prob >= self.threshold
        except Exception:
            return True


class VoiceStreamHandler:
    """Handles a single bidirectional voice WebSocket connection.

    One instance per active call. Manages the STT → Agent → TTS pipeline.
    """

    # Audio buffer settings
    STT_CHUNK_SIZE_BYTES: int = 3200  # 100ms of 16kHz 16-bit PCM
    SILENCE_THRESHOLD_MS: int = 1500  # Pause detection for end-of-utterance
    MAX_UTTERANCE_MS: int = 30000     # Maximum single utterance duration

    def __init__(
        self,
        session: CallSession,
        session_manager: CallSessionManager,
        stt_engine: Optional[BaseSTTEngine] = None,
        tts_engine: Optional[BaseTTSEngine] = None,
        agent_callback: Optional[Any] = None,
        use_agora: bool = False,
    ):
        self.session = session
        self.session_manager = session_manager
        self.stt = stt_engine or create_stt_engine()
        self.tts = tts_engine or create_tts_engine()
        self.vad = SileroVADDetector()
        self.agent_callback = agent_callback
        self.use_agora = use_agora and AGORA_ENABLED

        # Agora channel (if enabled)
        self.agora_channel = None
        self.agora_token = None

        # Audio buffering
        self._audio_buffer = bytearray()
        self._last_audio_ts: float = 0.0
        self._utterance_start_ts: float = 0.0
        self._is_speaking: bool = False

        # Response queue
        self._response_queue: asyncio.Queue = asyncio.Queue()
        self._active: bool = True

        # Metrics
        self._stt_latency_ms: list = []
        self._tts_latency_ms: list = []
        self._turn_count: int = 0

    async def handle_connection(self, websocket: Any) -> None:
        """Main WebSocket connection handler — runs until call ends.

        Args:
            websocket: FastAPI/Starlette WebSocket instance
        """
        logger.info(f"Voice stream connected: call_id={self.session.call_id}, agora_enabled={self.use_agora}")

        try:
            # Initialize Agora channel if enabled
            if self.use_agora:
                await self._initialize_agora()
                # Send Agora connection details to client
                await websocket.send_text(json.dumps({
                    "event": "agora_ready",
                    "channel": self.agora_channel.channel_name if self.agora_channel else None,
                    "token": self.agora_token,
                    "app_id": os.getenv("AGORA_APP_ID", ""),
                    "uid": 0,  # Dynamic assignment
                }))
            
            # Send greeting as first TTS message
            await self._send_greeting(websocket)

            # Run receive and send loops concurrently
            await asyncio.gather(
                self._receive_loop(websocket),
                self._send_loop(websocket),
                return_exceptions=True,
            )

        except Exception as e:
            logger.error(f"Voice stream error: {e}", exc_info=True)
            self.session_manager.end_session(
                self.session.call_id,
                success=False,
                failure_reason=str(e),
            )
        finally:
            # Cleanup Agora channel
            if self.use_agora and self.agora_channel:
                await self._cleanup_agora()
            
            self._active = False
            logger.info(
                f"Voice stream ended: call_id={self.session.call_id} "
                f"turns={self._turn_count} duration={self.session.duration_seconds}s"
            )

    async def _receive_loop(self, websocket: Any) -> None:
        """Continuously receive audio chunks or speech messages from caller."""
        while self._active:
            try:
                msg = await asyncio.wait_for(
                    websocket.receive(),
                    timeout=60.0,  # 60s inactivity timeout
                )
                if "bytes" in msg and msg["bytes"]:
                    await self._process_audio_chunk(msg["bytes"])
                elif "text" in msg and msg["text"]:
                    try:
                        payload = json.loads(msg["text"])
                        if payload.get("event") == "user_speech" and "text" in payload:
                            await self._process_agent_turn(payload["text"])
                        elif payload.get("event") == "end_call":
                            await self._end_call(websocket, reason="client_hangup")
                            break
                    except json.JSONDecodeError:
                        await self._process_agent_turn(msg["text"])

            except asyncio.TimeoutError:
                logger.info(f"Voice stream timeout: call_id={self.session.call_id}")
                await self._end_call(websocket, reason="inactivity_timeout")
                break

            except Exception as e:
                if "disconnect" in str(e).lower() or "closed" in str(e).lower():
                    logger.info(f"Caller disconnected: call_id={self.session.call_id}")
                    break
                raise

    async def _send_loop(self, websocket: Any) -> None:
        """Continuously send TTS audio back to the caller."""
        while self._active:
            try:
                response = await asyncio.wait_for(
                    self._response_queue.get(),
                    timeout=120.0,
                )

                if response["type"] == "audio":
                    # Send transcript text event for UI rendering
                    await websocket.send_text(json.dumps({
                        "event": "agent_speech",
                        "text": response.get("text", ""),
                        "duration_ms": response.get("duration_ms", 0),
                    }))

                    # Stream audio in 20ms frames for real-time playback
                    audio = response["audio_bytes"]
                    frame_size = 640  # 20ms at 16kHz 16-bit
                    for i in range(0, len(audio), frame_size):
                        if not self._active:
                            break
                        frame = audio[i:i + frame_size]
                        await websocket.send_bytes(frame)
                        await asyncio.sleep(0.018)  # ~20ms pacing

                elif response["type"] == "control":
                    control_msg = json.dumps(response["payload"])
                    await websocket.send_text(control_msg)

                elif response["type"] == "end_call":
                    await self._end_call(websocket, reason=response.get("reason", "normal"))
                    break

            except asyncio.TimeoutError:
                continue

    async def _process_audio_chunk(self, chunk: bytes) -> None:
        """Buffer incoming audio, detect speech boundaries via Silero VAD, run STT."""
        # Neural Voice Activity Detection
        is_speech = self.vad.is_speech(chunk)
        if is_speech:
            self._last_audio_ts = time.time()
            self._audio_buffer.extend(chunk)

            # Barge-in: if caller interrupts while audio queue is active, cancel remaining audio
            if not self._response_queue.empty():
                purged = 0
                while not self._response_queue.empty():
                    try:
                        self._response_queue.get_nowait()
                        purged += 1
                    except asyncio.QueueEmpty:
                        break
                if purged > 0:
                    logger.info(f"Barge-in detected via Silero VAD: call_id={self.session.call_id}")
        else:
            if self._is_speaking:
                self._audio_buffer.extend(chunk)

        # Check if we have enough audio for STT
        if len(self._audio_buffer) >= self.STT_CHUNK_SIZE_BYTES:
            if not self._is_speaking:
                self._is_speaking = True
                self._utterance_start_ts = time.time()

            # Run STT on buffered audio
            stt_start = time.time()
            result = await self.stt.transcribe_chunk(
                bytes(self._audio_buffer),
                language=self.session.transcript[-1].language if self.session.transcript else "en",
            )
            stt_latency = int((time.time() - stt_start) * 1000)
            self._stt_latency_ms.append(stt_latency)

            if result.is_final and result.text.strip():
                # Final transcription — process through agent
                self._is_speaking = False
                self._audio_buffer.clear()

                # Record in transcript
                self.session.add_transcript_segment(
                    role=TranscriptRole.CALLER,
                    text=result.text,
                    duration_ms=result.duration_ms,
                    confidence=result.confidence,
                    language=result.language,
                )

                # Route to agent
                await self._process_agent_turn(result.text)

            elif not result.is_final:
                # Interim result — send to UI for live display
                await self._response_queue.put({
                    "type": "control",
                    "payload": {
                        "event": "interim_transcript",
                        "text": result.text,
                        "confidence": result.confidence,
                    }
                })

        # Check for silence (end of utterance)
        if self._is_speaking:
            silence_duration = (time.time() - self._last_audio_ts) * 1000
            utterance_duration = (time.time() - self._utterance_start_ts) * 1000

            if silence_duration > self.SILENCE_THRESHOLD_MS:
                # Silence detected — flush buffer
                if self._audio_buffer:
                    result = await self.stt.transcribe_chunk(bytes(self._audio_buffer))
                    if result.text.strip():
                        self.session.add_transcript_segment(
                            role=TranscriptRole.CALLER,
                            text=result.text,
                            duration_ms=result.duration_ms,
                            confidence=result.confidence,
                        )
                        await self._process_agent_turn(result.text)
                    self._audio_buffer.clear()
                self._is_speaking = False

            elif utterance_duration > self.MAX_UTTERANCE_MS:
                # Max utterance exceeded — force flush
                self._audio_buffer.clear()
                self._is_speaking = False

    async def _process_agent_turn(self, caller_text: str) -> None:
        """Run the LangGraph workflow for a single conversational turn.

        This is the bridge between voice and the 7-node governed agent.
        """
        self._turn_count += 1
        logger.info(
            f"Agent turn #{self._turn_count}: "
            f"call_id={self.session.call_id} input='{caller_text[:80]}'"
        )

        try:
            if self.agent_callback:
                # Production: call into the actual LangGraph pipeline
                agent_reply = await self.agent_callback(
                    call_id=self.session.call_id,
                    input_text=caller_text,
                    turn_number=self._turn_count,
                    session=self.session,
                )
            else:
                # Development: echo-based response
                agent_reply = await self._mock_agent_response(caller_text)

            # Record agent reply in transcript
            self.session.add_transcript_segment(
                role=TranscriptRole.AGENT,
                text=agent_reply,
            )

            # Synthesize TTS and queue for sending
            tts_start = time.time()
            voice = TTSVoice(self.session.voice_id) if self.session.voice_id in [v.value for v in TTSVoice] else TTSVoice.NOVA
            tts_result = await self.tts.synthesize(
                text=agent_reply,
                voice=voice,
            )
            tts_latency = int((time.time() - tts_start) * 1000)
            self._tts_latency_ms.append(tts_latency)

            await self._response_queue.put({
                "type": "audio",
                "audio_bytes": tts_result.audio_bytes,
                "text": agent_reply,
                "duration_ms": tts_result.duration_ms,
            })

            # Check if agent wants to end the call
            if any(kw in agent_reply.lower() for kw in ["goodbye", "thank you for calling", "end_call"]):
                await self._response_queue.put({
                    "type": "end_call",
                    "reason": "agent_ended",
                })

        except Exception as e:
            logger.error(f"Agent turn error: {e}", exc_info=True)
            error_reply = "I apologize, I'm experiencing a brief technical issue. One moment please."
            self.session.add_transcript_segment(
                role=TranscriptRole.AGENT,
                text=error_reply,
            )
            tts_result = await self.tts.synthesize(error_reply)
            await self._response_queue.put({
                "type": "audio",
                "audio_bytes": tts_result.audio_bytes,
                "text": error_reply,
            })

    async def _send_greeting(self, websocket: Any) -> None:
        """Send the configured greeting as the first TTS message."""
        voice_id = getattr(self.session, "voice_id", "rachel") or "rachel"
        if voice_id == "priya":
            greeting = "नमस्ते! मैं प्रिया हूँ, आपकी कॉल बर्ड सर्विस सलाहकार। मैं आपकी गाड़ी के अपॉइंटमेंट या सर्विस में कैसे मदद करूँ?"
            voice = TTSVoice.PRIYA
        elif voice_id == "hans":
            greeting = "Guten Tag! Ich bin Hans von Callbird Auto Support. Wie kann ich Ihnen heute bei Ihrem Termin oder Ihrer Reparatur helfen?"
            voice = TTSVoice.HANS
        elif voice_id == "tariq":
            greeting = "مرحباً! أنا طارق من دعم كول بيرد للسيارات. كيف يمكنني مساعدتك في صيانة سيارتك اليوم؟"
            voice = TTSVoice.TARIQ
        else:
            greeting = "Hello! I am your Callbird AI service advisor. How can I help you today?"
            voice = TTSVoice.RACHEL if "rachel" in [v.value for v in TTSVoice] else TTSVoice.NOVA

        self.session.add_transcript_segment(
            role=TranscriptRole.AGENT,
            text=greeting,
        )

        tts_result = await self.tts.synthesize(
            text=greeting,
            voice=voice,
        )

        await self._response_queue.put({
            "type": "audio",
            "audio_bytes": tts_result.audio_bytes,
            "text": greeting,
            "duration_ms": tts_result.duration_ms,
        })

    async def _end_call(self, websocket: Any, reason: str = "normal") -> None:
        """Gracefully end the call."""
        self._active = False

        # Send end notification
        try:
            await websocket.send_text(json.dumps({
                "event": "call_ending",
                "reason": reason,
                "call_id": self.session.call_id,
                "duration_seconds": self.session.duration_seconds,
                "transcript_segments": len(self.session.transcript),
            }))
        except Exception:
            pass

        # Finalize session
        self.session_manager.end_session(
            self.session.call_id,
            success=True,
            post_call_data={
                "ended_reason": reason,
                "total_turns": self._turn_count,
                "avg_stt_latency_ms": (
                    sum(self._stt_latency_ms) / len(self._stt_latency_ms)
                    if self._stt_latency_ms else 0
                ),
                "avg_tts_latency_ms": (
                    sum(self._tts_latency_ms) / len(self._tts_latency_ms)
                    if self._tts_latency_ms else 0
                ),
                "transcript_hash": self.session.transcript_hash,
            },
        )

    async def _mock_agent_response(self, input_text: str) -> str:
        """Development mock: deterministic agent responses for testing with multilingual support."""
        text = input_text.lower()
        voice_id = getattr(self.session, "voice_id", "rachel") or "rachel"
        is_hindi = voice_id == "priya" or any("\u0900" <= ch <= "\u097f" for ch in input_text) or any(w in text for w in ["namaste", "madad", "gaadi", "karna", "hai", "karo", "apna", "badalna", "shukriya"])
        is_german = voice_id == "hans" or any(w in text for w in ["termin", "verschieben", "garantie", "reifendruck", "hallo", "danke", "guten"])
        is_arabic = voice_id == "tariq" or any("\u0600" <= ch <= "\u06ff" for ch in input_text)

        if is_hindi:
            if any(k in text for k in ["reschedule", "appointment", "तारीख", "अपॉइंटमेंट", "बदलना", "शिफ्ट", "शुक्रवार", "समय"]):
                return (
                    "मैं आपका अपॉइंटमेंट रीशेड्यूल करने में मदद कर सकती हूँ। आपकी बुकिंग "
                    "APT-8801 शुक्रवार 14:00 के लिए अपडेट की जा सकती है [source_id: KB-POLICY-003]। "
                    "क्या आप इसे कन्फर्म करना चाहते हैं?"
                )
            elif any(k in text for k in ["refund", "पैसे", "रिफंड", "मुआवजा"]):
                return (
                    "रिफंड अनुरोध की समीक्षा की जा रही है। हमारी वित्तीय नीति के तहत "
                    "$50 से अधिक के रिफंड के लिए सुपरवाइजर की स्वीकृति आवश्यक है।"
                )
            elif any(k in text for k in ["warranty", "वारंटी", "गारंटी"]):
                return (
                    "आपकी गाड़ी का वारंटी स्टेटस एक्टिव है। 36-महीने/36,000-मील गोल्ड वारंटी के तहत "
                    "ब्रेक वियर घटक कवर हैं [source_id: KB-WARRANTY-002]। क्या आपको कोई स्पेसिफिक क्लेम करना है?"
                )
            elif any(k in text for k in ["tire", "pressure", "टायर", "प्रेशर", "हवा"]):
                return "सभी Apollo-99 पैसेंजर मॉडल्स के लिए कोल्ड टायर प्रेशर 32 PSI (2.2 bar) फ्रंट और रियर निर्धारित है [source_id: KB-TIRE-001]।"
            elif any(k in text for k in ["नमस्ते", "हेलो", "hi", "hello", "kaise"]):
                return "नमस्ते! मैं प्रिया हूँ, आपकी कॉल बर्ड सर्विस सलाहकार। मैं अपॉइंटमेंट, वारंटी, या सर्विस में आपकी कैसे मदद करूँ?"
            elif any(k in text for k in ["धन्यवाद", "शुक्रिया", "bye", "alvida", "बाय"]):
                return "कॉल बर्ड ऑटो सपोर्ट पर कॉल करने के लिए धन्यवाद! आपका दिन शुभ हो। अलविदा!"
            else:
                return f"नमस्ते, मैंने आपकी बात नोट कर ली है: '{input_text[:80]}'। मैं आपकी तुरंत सहायता कर रही हूँ।"

        elif is_german:
            if any(k in text for k in ["termin", "verschieben", "reschedule", "zeit"]):
                return (
                    "Ich helfe Ihnen gerne bei der Terminverschiebung. Ihr Termin APT-8801 "
                    "kann auf Freitag 14:00 Uhr verschoben werden [source_id: KB-POLICY-003]. "
                    "Möchten Sie diesen Termin bestätigen?"
                )
            elif any(k in text for k in ["garantie", "warranty"]):
                return "Ihre Fahrzeuggarantie ist aktiv. Bremsenkomponenten sind im Rahmen der 36-Monate/36.000-Meilen Gold-Garantie abgedeckt [source_id: KB-WARRANTY-002]."
            elif any(k in text for k in ["rückerstattung", "refund", "erstattung"]):
                return "Für Erstattungen über 50 $ ist gemäß unseren Richtlinien eine Genehmigung durch den Kundendienstleiter erforderlich."
            elif any(k in text for k in ["reifendruck", "luftdruck", "psi"]):
                return "Der empfohlene Reifendruck für alle Apollo-99 Modelle beträgt 32 PSI (2,2 bar) [source_id: KB-TIRE-001]."
            elif any(k in text for k in ["hallo", "guten tag", "hi"]):
                return "Guten Tag! Ich bin Hans von Callbird Auto Support. Wie kann ich Ihnen heute helfen?"
            elif any(k in text for k in ["danke", "tschüss", "auf wiedersehen"]):
                return "Vielen Dank für Ihren Anruf bei Callbird Auto Support. Auf Wiedersehen und gute Fahrt!"
            else:
                return f"Ich habe Ihre Anfrage verstanden: '{input_text[:80]}'. Gerne kümmere ich mich darum."

        elif is_arabic:
            if any(k in text for k in ["موعد", "تغيير", "تأجيل", "reschedule"]):
                return (
                    "يسعدني مساعدتك في إعادة جدولة موعدك. موعدك APT-8801 "
                    "يمكن نقله إلى يوم الجمعة 14:00 [source_id: KB-POLICY-003]. هل ترغب في تأكيد هذا الموعد؟"
                )
            elif any(k in text for k in ["ضمان", "warranty"]):
                return "ضمان مركبتك ساري المفعول. يغطي الضمان الذهبي لمدة 36 شهرًا / 36,000 ميل مكونات الفرامل ضد عيوب التصنيع [source_id: KB-WARRANTY-002]."
            elif any(k in text for k in ["استرداد", "تعويض", "refund"]):
                return "وفقًا لسياسة الضمان، فإن طلبات الاسترداد التي تزيد عن 50 دولارًا تتطلب موافقة المشرف."
            elif any(k in text for k in ["ضغط", "إطارات", "اطار", "كفر"]):
                return "ضغط الإطارات البارد الموصى به لجميع طرازات أبولو-99 هو 32 رطل/بوصة مربعة (2.2 بار) [source_id: KB-TIRE-001]."
            elif any(k in text for k in ["مرحبا", "أهلا", "السلام"]):
                return "مرحباً بك! أنا طارق من دعم كول بيرد للسيارات. كيف يمكنني خدمتك اليوم؟"
            elif any(k in text for k in ["شكرا", "مع السلامة"]):
                return "شكراً لاتصالك بدعم كول بيرد للسيارات. نتمنى لك يوماً سعيداً وقيادة آمنة. مع السلامة!"
            else:
                return f"لقد استلمت طلبك: '{input_text[:80]}'. سأقوم بالتحقق منه ومساعدتك فوراً."

        # Default English
        if "reschedule" in text or "appointment" in text:
            return (
                "I can help you with rescheduling your appointment. "
                "Let me look up your current booking. I see your appointment "
                "APT-8801 is currently scheduled for Monday at 10 AM. "
                "Would you like to move it to a different time?"
            )
        elif "refund" in text:
            return (
                "I understand you'd like a refund. Let me check your warranty status. "
                "I can see your vehicle is covered under an active warranty. "
                "I'll need to verify a few details before processing. "
                "Can you confirm the service you're requesting the refund for?"
            )
        elif "warranty" in text:
            return (
                "I've pulled up your warranty information. Your vehicle has an active "
                "comprehensive warranty valid until December 2026, covering powertrain, "
                "electrical, and brake components [source_id: KB-WARRANTY-002]. Is there a specific warranty claim "
                "you'd like to discuss?"
            )
        elif "service" in text or "history" in text:
            return (
                "I can see your service history. Your last service was on September 15th "
                "for a routine oil change and brake inspection. Everything was in good condition. "
                "Would you like to schedule your next service appointment?"
            )
        elif "hello" in text or "hi" in text:
            return (
                "Welcome! I'm your Callbird AI service advisor. I can help you with "
                "appointment scheduling, warranty inquiries, service history, and refunds. "
                "What can I assist you with today?"
            )
        elif "bye" in text or "thank" in text:
            return (
                "Thank you for calling Callbird Auto Support! "
                "If you need anything else, don't hesitate to reach out. "
                "Have a wonderful day. Goodbye!"
            )
        else:
            return (
                f"I understand you're asking about: {input_text[:100]}. "
                "Let me look into that for you. Could you provide a bit more detail "
                "so I can give you the most accurate assistance?"
            )

    @property
    def metrics(self) -> Dict[str, Any]:
        """Real-time performance metrics for this call."""
        return {
            "call_id": self.session.call_id,
            "turn_count": self._turn_count,
            "avg_stt_latency_ms": (
                round(sum(self._stt_latency_ms) / len(self._stt_latency_ms), 1)
                if self._stt_latency_ms else 0
            ),
            "avg_tts_latency_ms": (
                round(sum(self._tts_latency_ms) / len(self._tts_latency_ms), 1)
                if self._tts_latency_ms else 0
            ),
            "duration_seconds": self.session.duration_seconds,
            "is_active": self._active,
            "buffer_size": len(self._audio_buffer),
            "agora_enabled": self.use_agora,
            "agora_channel": self.agora_channel.channel_name if self.agora_channel else None,
        }
    
    async def _initialize_agora(self):
        """Initialize Agora channel for this voice session."""
        if not AGORA_ENABLED:
            logger.warning("Agora requested but not available")
            return
        
        try:
            self.agora_channel, self.agora_token = await create_voice_agent_channel(
                session_id=self.session.call_id
            )
            logger.info(
                f"Agora channel created: {self.agora_channel.channel_name}, "
                f"token generated for session {self.session.call_id}"
            )
            
            # Set up callbacks for Agora events
            self.agora_channel.on_audio_frame = self._on_agora_audio
            self.agora_channel.on_user_joined = self._on_agora_user_joined
            self.agora_channel.on_user_left = self._on_agora_user_left
            
        except Exception as e:
            logger.error(f"Failed to initialize Agora: {e}", exc_info=True)
            self.use_agora = False
    
    async def _cleanup_agora(self):
        """Cleanup Agora channel resources."""
        if self.agora_channel:
            try:
                await self.agora_channel.close()
                logger.info(f"Agora channel closed: {self.agora_channel.channel_name}")
            except Exception as e:
                logger.error(f"Error closing Agora channel: {e}")
    
    async def _on_agora_audio(self, uid: int, audio_data: bytes, sample_rate: int):
        """Handle audio frames from Agora channel."""
        logger.debug(f"Received Agora audio from uid {uid}: {len(audio_data)} bytes at {sample_rate}Hz")
        # Process audio through STT pipeline
        await self._process_audio_chunk(audio_data)
    
    async def _on_agora_user_joined(self, uid: int, user_info: Dict[str, Any]):
        """Handle user joining Agora channel."""
        logger.info(f"User {uid} joined Agora channel: {user_info}")
    
    async def _on_agora_user_left(self, uid: int, user_info: Dict[str, Any]):
        """Handle user leaving Agora channel."""
        logger.info(f"User {uid} left Agora channel: {user_info}")
