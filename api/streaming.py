"""Real-time voice streaming with WebSocket support.

Implements speech windowing, voice activity detection, and real-time
audio processing pipeline for the Voive Agent voice AI system.
"""

import asyncio
import json
import time
import logging
import os
from typing import AsyncIterator, Dict, Any, Optional
from collections import deque
from dataclasses import dataclass
from datetime import datetime

from fastapi import WebSocket, WebSocketDisconnect
from fastapi.routing import APIRouter

# Speech windowing configuration (optimized for low latency)
SPEECH_CONFIG = {
    "min_speech_duration_ms": 100,     # From 1000 → 100ms (faster response)
    "min_silence_duration_ms": 300,    # From 1000 → 300ms (reduced wait time)
    "max_speech_duration_ms": 15000,   # Force process after 15s
    "sample_rate": 16000,              # 16kHz audio
    "vad_threshold": 0.5,              # Voice activity detection threshold
    "chunk_size_ms": 100,              # Process in 100ms chunks
    "speech_pad_ms": 300,              # Padding for speech capture
}

router = APIRouter()
logger = logging.getLogger(__name__)


@dataclass
class AudioChunk:
    """Represents a chunk of audio data."""
    data: bytes
    timestamp: float
    is_speech: bool
    duration_ms: float


class SpeechWindower:
    """Implements speech windowing logic for voice activity detection.
    
    Optimized for low latency:
    - Minimum 100ms of speech before processing (reduced from 1000ms)
    - Minimum 300ms of silence before triggering (reduced from 1000ms)
    - Maximum 15000ms before forced processing
    """
    
    def __init__(self, config: Dict[str, Any] = SPEECH_CONFIG):
        self.config = config
        self.buffer: deque = deque(maxlen=int(
            config["max_speech_duration_ms"] * config["sample_rate"] / 1000
        ))
        self.speech_start_time: Optional[float] = None
        self.last_speech_time: Optional[float] = None
        self.total_speech_ms: float = 0.0
        self.total_silence_ms: float = 0.0
        
    def add_audio(self, audio_chunk: AudioChunk) -> bool:
        """Add audio chunk and return True if should process.
        
        Args:
            audio_chunk: Audio data with VAD information
            
        Returns:
            True if accumulated audio should be processed now
        """
        current_time = time.time()
        
        # Add to buffer
        self.buffer.append(audio_chunk)
        
        if audio_chunk.is_speech:
            # Track speech timing
            if self.speech_start_time is None:
                self.speech_start_time = current_time
                logger.debug("Speech started")
            
            self.last_speech_time = current_time
            self.total_speech_ms += audio_chunk.duration_ms
            self.total_silence_ms = 0  # Reset silence counter
            
            # Force process if max duration reached
            if self.total_speech_ms >= self.config["max_speech_duration_ms"]:
                logger.info(f"Max speech duration reached: {self.total_speech_ms}ms")
                return True
        else:
            # Track silence
            if self.speech_start_time is not None:
                self.total_silence_ms += audio_chunk.duration_ms
                
                # Check if we have enough speech and silence
                if (self.total_speech_ms >= self.config["min_speech_duration_ms"] and
                    self.total_silence_ms >= self.config["min_silence_duration_ms"]):
                    logger.info(
                        f"Speech complete: {self.total_speech_ms}ms speech + "
                        f"{self.total_silence_ms}ms silence"
                    )
                    return True
        
        return False
    
    def get_audio(self) -> bytes:
        """Return buffered audio and reset state.
        
        Returns:
            Complete audio buffer as bytes
        """
        audio_data = b''.join([chunk.data for chunk in self.buffer])
        
        # Log statistics
        logger.info(
            f"Extracted audio: {len(audio_data)} bytes, "
            f"{self.total_speech_ms:.0f}ms speech"
        )
        
        # Reset state
        self.buffer.clear()
        self.speech_start_time = None
        self.last_speech_time = None
        self.total_speech_ms = 0.0
        self.total_silence_ms = 0.0
        
        return audio_data
    
    def reset(self):
        """Reset windower state."""
        self.buffer.clear()
        self.speech_start_time = None
        self.last_speech_time = None
        self.total_speech_ms = 0.0
        self.total_silence_ms = 0.0


class VoiceSession:
    """Manages a voice call session with WebSocket connection."""
    
    def __init__(
        self,
        session_id: str,
        websocket: WebSocket,
        tenant_id: Optional[str] = None
    ):
        self.session_id = session_id
        self.websocket = websocket
        self.tenant_id = tenant_id or "demo_tenant_001"  # Default to demo tenant
        self.windower = SpeechWindower()
        self.created_at = datetime.now()
        self.total_chunks = 0
        self.total_utterances = 0
        
    async def process_audio_chunk(self, data: bytes, is_speech: bool) -> Optional[bytes]:
        """Process incoming audio chunk.
        
        Args:
            data: Raw audio bytes
            is_speech: Whether VAD detected speech
            
        Returns:
            Complete audio if ready to process, None otherwise
        """
        chunk = AudioChunk(
            data=data,
            timestamp=time.time(),
            is_speech=is_speech,
            duration_ms=len(data) / (SPEECH_CONFIG["sample_rate"] * 2) * 1000  # 16-bit audio
        )
        
        self.total_chunks += 1
        
        if self.windower.add_audio(chunk):
            self.total_utterances += 1
            return self.windower.get_audio()
        
        return None


@router.websocket("/ws/voice")
async def voice_streaming_endpoint(websocket: WebSocket):
    """Real-time voice streaming WebSocket endpoint.
    
    Protocol:
        Client → Server: JSON message + audio data
        {
            "type": "audio",
            "is_speech": bool,
            "timestamp": float,
            "session_id": str (optional),
            "tenant_id": str (optional),
            "api_key": str (optional)
        }<audio_bytes>
        
        Server → Client: JSON responses
        {
            "type": "transcript" | "response" | "audio" | "metrics",
            "data": {...}
        }
    """
    # Authenticate before accepting audio. Credentials in query strings leak
    # into common proxy/access logs; require the X-API-Key header.
    tenant_id = None
    from core.tenant import get_tenant_manager
    tenant_manager = get_tenant_manager()
    api_key = websocket.headers.get("x-api-key")
    tenant = tenant_manager.get_tenant_by_api_key(api_key) if api_key else None
    production = os.getenv("ENVIRONMENT", "development").lower() == "production"
    if (api_key and not tenant) or (production and not tenant):
        await websocket.close(code=1008, reason="Valid tenant API key required")
        return
    if tenant:
        if not tenant.is_active:
            await websocket.close(code=1008, reason="Tenant is inactive")
            return
        tenant_id = tenant.tenant_id
        can_call, reason = tenant.can_make_call()
        if not can_call:
            await websocket.close(code=1013, reason=reason or "Tenant quota exceeded")
            return
        tenant.start_call()

    await websocket.accept()
    logger.info("WebSocket connection established")
    
    session_id = f"session_{int(time.time() * 1000)}"
    session = VoiceSession(session_id, websocket, tenant_id)
    
    try:
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "tenant_id": tenant_id,
            "config": SPEECH_CONFIG,
            "message": "Voice session established. Start speaking!"
        })
        
        while True:
            # Receive audio chunk from client
            data = await websocket.receive_bytes()
            
            # Parse message (format: JSON header + audio)
            try:
                # Find JSON/audio boundary
                boundary = data.find(b'>')
                if boundary == -1:
                    logger.warning("Invalid message format: no boundary found")
                    continue
                
                # Parse header
                header_bytes = data[:boundary]
                audio_bytes = data[boundary + 1:]
                
                header = json.loads(header_bytes.decode('utf-8'))
                
                # Validate header
                if header.get("type") != "audio":
                    logger.warning(f"Unknown message type: {header.get('type')}")
                    continue
                
                is_speech = header.get("is_speech", False)
                
                # Process audio chunk
                complete_audio = await session.process_audio_chunk(audio_bytes, is_speech)
                
                if complete_audio:
                    # Audio is ready - process through pipeline
                    logger.info(f"Processing utterance #{session.total_utterances}")
                    
                    # Process through voice pipeline
                    async for response in process_voice_pipeline(
                        complete_audio,
                        session_id,
                        session
                    ):
                        await websocket.send_json(response)
                        
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in header: {e}")
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid message format"
                })
            except Exception as e:
                logger.error(f"Error processing audio chunk: {e}")
                await websocket.send_json({
                    "type": "error",
                    "message": str(e)
                })
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
        logger.info(
            f"Session stats: {session.total_chunks} chunks, "
            f"{session.total_utterances} utterances processed"
        )
        
        # End call for tenant
        if tenant_id:
            from core.tenant import get_tenant_manager
            tenant_manager = get_tenant_manager()
            tenant = tenant_manager.get_tenant(tenant_id)
            if tenant:
                tenant.end_call()
                # Calculate duration
                duration_minutes = (datetime.now() - session.created_at).total_seconds() / 60
                tenant.record_call(duration_minutes)
                logger.info(f"Call ended for tenant {tenant_id}: {duration_minutes:.2f} minutes")
                
    except Exception as e:
        logger.error(f"Error in WebSocket handler: {e}")
        try:
            await websocket.close()
        except:
            pass
        finally:
            # Always end call on error
            if tenant_id:
                from core.tenant import get_tenant_manager
                tenant_manager = get_tenant_manager()
                tenant = tenant_manager.get_tenant(tenant_id)
                if tenant:
                    tenant.end_call()


async def process_voice_pipeline(
    audio: bytes,
    session_id: str,
    session: VoiceSession
) -> AsyncIterator[Dict[str, Any]]:
    """Process audio through the complete voice AI pipeline.
    
    Pipeline:
        1. Speech-to-Text (STT)
        2. Agent Workflow (LangGraph)
        3. Text-to-Speech (TTS)
        4. Metrics Collection
    
    Args:
        audio: Raw audio bytes to process
        session_id: Unique session identifier
        session: Voice session object
        
    Yields:
        JSON responses for each pipeline stage
    """
    from core.benchmarks_antimetal import AntimetalPerformanceTracker
    
    # Initialize performance tracking
    tracker = AntimetalPerformanceTracker(ticket_id=session_id)
    
    try:
        # Stage 1: Speech-to-Text
        yield {
            "type": "status",
            "stage": "stt",
            "message": "Transcribing audio..."
        }
        
        with tracker.track("speech_to_text"):
            transcript_result = await transcribe_audio(audio)
            tracker.record_stt_usage(
                audio_seconds=len(audio) / (SPEECH_CONFIG["sample_rate"] * 2),
                provider="sarvam"
            )
        
        yield {
            "type": "transcript",
            "text": transcript_result["text"],
            "language": transcript_result.get("language", "en"),
            "confidence": transcript_result.get("confidence", 1.0)
        }
        
        # Stage 2: Agent Workflow
        yield {
            "type": "status",
            "stage": "agent",
            "message": "Processing your request..."
        }
        
        agent_result = await run_agent_workflow(
            transcript_result["text"],
            language=transcript_result.get("language", "en"),
            session_id=session_id,
            tracker=tracker,
            tenant_id=session.tenant_id,
        )
        
        yield {
            "type": "agent_response",
            "text": agent_result["reply"],
            "actions": agent_result.get("actions_taken", []),
            "intent": agent_result.get("intent", "unknown")
        }
        
        # Stage 3: Text-to-Speech
        yield {
            "type": "status",
            "stage": "tts",
            "message": "Generating voice response..."
        }
        
        with tracker.track("text_to_speech"):
            # Generate TTS audio in chunks for streaming
            async for audio_chunk in synthesize_speech_streaming(
                agent_result["reply"],
                language=transcript_result.get("language", "en"),
                tracker=tracker
            ):
                yield {
                    "type": "audio",
                    "data": audio_chunk.hex(),  # Send as hex string
                    "format": "pcm16",
                    "sample_rate": 16000
                }
        
        # Stage 4: Send metrics
        yield {
            "type": "metrics",
            "data": tracker.summary()
        }
        
    except Exception as e:
        logger.error(f"Error in voice pipeline: {e}")
        yield {
            "type": "error",
            "message": f"Pipeline error: {str(e)}"
        }


async def transcribe_audio(audio: bytes) -> Dict[str, Any]:
    """Transcribe audio to text using STT service.
    
    Args:
        audio: Raw audio bytes (PCM 16-bit, 16kHz)
        
    Returns:
        Transcript with language and confidence
    """
    # TODO: Integrate real Sarvam AI STT
    # For now, return mock response
    logger.info(f"Transcribing {len(audio)} bytes of audio")
    
    # Simulate STT delay
    await asyncio.sleep(0.3)
    
    return {
        "text": "मेरा अपॉइंटमेंट reschedule करना है",  # Mock Hindi text
        "language": "hi",
        "confidence": 0.95
    }


async def run_agent_workflow(
    transcript: str,
    language: str,
    session_id: str,
    tracker: 'AntimetalPerformanceTracker',
    tenant_id: str = "demo_tenant_001",
) -> Dict[str, Any]:
    """Run agent workflow on transcript.
    
    Args:
        transcript: Transcribed text
        language: Detected language code
        session_id: Session identifier
        tracker: Performance tracker
        
    Returns:
        Agent response with actions
    """
    from agent.graph import create_helpdesk_graph
    from agent.state import WorkflowState
    from domain.synthetic_world import SyntheticWorld
    from domain.audit_ledger import AuditLedger
    
    logger.info(f"Running agent workflow for: {transcript}")
    
    # Initialize workflow components
    world = SyntheticWorld()
    audit_ledger = AuditLedger()
    
    # Create workflow graph
    workflow = create_helpdesk_graph(world, audit_ledger, enable_benchmarks=False)
    
    # Create initial state
    state = WorkflowState(
        input_text=transcript,
        tenant_id=tenant_id,
        run_id=session_id,
        ticket_id=session_id,
        trace_id=session_id,
        language=language,
        authoritative_crm={"customer_id": "VOICE-CUSTOMER"},
        writes_executed=0,
        policy_violations=0,
        audit_refs=[],
    )
    
    # Run workflow with tracking
    with tracker.track("triage"):
        pass  # Will be tracked by workflow
    
    # Execute workflow
    result = await asyncio.to_thread(workflow.invoke, state)
    
    return {
        "reply": result.get("final_reply", "I'm here to help!"),
        "actions_taken": result.get("actions_taken", []),
        "intent": result.get("intent", "unknown"),
        "escalated": result.get("escalated", False)
    }


async def synthesize_speech_streaming(
    text: str,
    language: str,
    tracker: 'AntimetalPerformanceTracker',
    voice_id: Optional[str] = None  # NEW: Optional voice selection
) -> AsyncIterator[bytes]:
    """Synthesize speech with streaming audio output.
    
    Args:
        text: Text to synthesize
        language: Language code
        tracker: Performance tracker
        voice_id: Optional voice identifier (e.g., 'kavya', 'meera', 'priya')
        
    Yields:
        Audio chunks as bytes
    """
    # Default polite female voices if not specified
    if not voice_id:
        voice_id = "kavya" if language == "hi" else "aditi_female"
    
    logger.info(f"Synthesizing speech with voice '{voice_id}' for: {text[:50]}...")
    
    tracker.record_tts_usage(characters=len(text), provider="sarvam")
    
    # Simulate TTS with chunked output
    await asyncio.sleep(0.4)
    
    # Mock audio chunks (in production, these would be real PCM audio)
    chunk_size = 4096
    total_chunks = 10
    
    for i in range(total_chunks):
        # Generate mock audio chunk
        mock_audio = bytes([0] * chunk_size)  # Silence
        yield mock_audio
        await asyncio.sleep(0.05)  # Simulate streaming delay


# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check endpoint for voice streaming service."""
    return {
        "status": "healthy",
        "service": "voice_streaming",
        "version": "1.0.0",
        "config": SPEECH_CONFIG
    }
