"""Base Protocol and data structures for Callbird Multi-TTS Provider Layer."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, Optional, Protocol, runtime_checkable
from voice.registry import VoiceRecord


class AudioFormat(str, enum.Enum):
    MULAW_8000 = "mulaw_8000"  # 8kHz telephony μ-law (G.711u)
    ALAW_8000 = "alaw_8000"    # 8kHz telephony A-law (G.711a)
    PCM_16000 = "pcm_16000"    # 16kHz linear PCM
    PCM_24000 = "pcm_24000"    # 24kHz HD linear PCM
    MP3_44100 = "mp3_44100"    # 44.1kHz stereo MP3


@dataclass
class AudioChunk:
    data: bytes
    format: AudioFormat
    sample_rate: int
    duration_ms: int
    is_final: bool = False


@dataclass
class SynthesisResult:
    audio_bytes: bytes
    format: AudioFormat
    sample_rate: int
    duration_ms: int
    voice_id: str
    provider: str
    latency_ms: int = 0
    cached: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class TTSProvider(Protocol):
    """Protocol for all concrete TTS provider adapters."""

    provider_name: str

    async def synthesize(
        self,
        text: str,
        voice: VoiceRecord,
        settings: Optional[Dict[str, Any]] = None,
        telephony_native: bool = True,
    ) -> SynthesisResult:
        """Synthesize full audio buffer."""
        ...

    async def stream(
        self,
        text: str,
        voice: VoiceRecord,
        settings: Optional[Dict[str, Any]] = None,
        telephony_native: bool = True,
    ) -> AsyncIterator[AudioChunk]:
        """Stream audio chunks for sub-second first-byte latency."""
        ...
