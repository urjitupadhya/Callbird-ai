"""TTS Provider Manager with Outage Fallback and Telephony Output Optimization."""

from __future__ import annotations

import logging
from typing import Any, AsyncIterator, Dict, Optional

from voice.registry import VoiceRecord, default_voice_registry
from voice.speech_sanitizer import speech_sanitizer
from voice.tts.base import AudioChunk, AudioFormat, SynthesisResult, TTSProvider
from voice.tts.cartesia import CartesiaTTSProvider
from voice.tts.elevenlabs import ElevenLabsTTSProvider
from voice.tts.sarvam import SarvamTTSProvider

logger = logging.getLogger(__name__)


class TTSManager:
    """Orchestrates multi-provider TTS delivery with automatic outage failover."""

    def __init__(self) -> None:
        self.providers: Dict[str, TTSProvider] = {
            "sarvam": SarvamTTSProvider(),
            "elevenlabs": ElevenLabsTTSProvider(),
            "cartesia": CartesiaTTSProvider(),
        }
        self.registry = default_voice_registry
        self._provider_health: Dict[str, bool] = {
            "sarvam": True,
            "elevenlabs": True,
            "cartesia": True,
        }

    def get_provider(self, name: str) -> Optional[TTSProvider]:
        return self.providers.get(name.lower())

    async def synthesize(
        self,
        voice_id: str,
        text: str,
        settings: Optional[Dict[str, Any]] = None,
        telephony_native: bool = True,
    ) -> SynthesisResult:
        """Synthesize text using the assigned provider with automatic fallback on failure."""
        voice = self.registry.get_voice(voice_id) or self.registry.get_default_voice_for_language("en")
        provider = self.get_provider(voice.provider)

        # 1. Primary Attempt
        if provider and self._provider_health.get(voice.provider, True):
            try:
                return await provider.synthesize(
                    text=text,
                    voice=voice,
                    settings=settings,
                    telephony_native=telephony_native,
                )
            except Exception as e:
                logger.warning(
                    "Primary TTS provider '%s' failed for voice '%s': %s. Activating fallback.",
                    voice.provider,
                    voice.id,
                    e,
                )

        # 2. Provider Outage Fallback
        fallback_voice = self.registry.get_fallback_voice(voice.id)
        fallback_provider = self.get_provider(fallback_voice.provider) or self.providers["elevenlabs"]

        logger.info(
            "Rerouting voice synthesis to fallback: '%s' (%s)",
            fallback_voice.id,
            fallback_voice.provider,
        )
        return await fallback_provider.synthesize(
            text=text,
            voice=fallback_voice,
            settings=settings,
            telephony_native=telephony_native,
        )

    async def stream(
        self,
        voice_id: str,
        text: str,
        settings: Optional[Dict[str, Any]] = None,
        telephony_native: bool = True,
    ) -> AsyncIterator[AudioChunk]:
        """Stream chunks from active provider."""
        voice = self.registry.get_voice(voice_id) or self.registry.get_default_voice_for_language("en")
        provider = self.get_provider(voice.provider) or self.providers["elevenlabs"]

        try:
            async for chunk in provider.stream(
                text=text,
                voice=voice,
                settings=settings,
                telephony_native=telephony_native,
            ):
                yield chunk
        except Exception as e:
            logger.warning("Streaming failed on provider %s: %s. Using fallback.", voice.provider, e)
            fallback_voice = self.registry.get_fallback_voice(voice.id)
            fallback_provider = self.get_provider(fallback_voice.provider) or self.providers["elevenlabs"]
            async for chunk in fallback_provider.stream(
                text=text,
                voice=fallback_voice,
                settings=settings,
                telephony_native=telephony_native,
            ):
                yield chunk


# Global singleton instance
default_tts_manager = TTSManager()
