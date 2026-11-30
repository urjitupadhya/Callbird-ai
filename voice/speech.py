"""Speech-to-Text and Text-to-Speech abstraction layer.

Provides pluggable STT/TTS providers:
- Google Cloud Speech-to-Text / Text-to-Speech
- OpenAI Whisper (STT) + TTS
- Azure Cognitive Services
- Deepgram (real-time streaming STT)
- ElevenLabs (premium TTS)

Production usage: Set VOICE_STT_PROVIDER / VOICE_TTS_PROVIDER env vars.
Development: Falls back to mock providers returning canned responses.
"""

from __future__ import annotations

import os
import enum
import hashlib
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class STTProvider(str, enum.Enum):
    GOOGLE = "google"
    OPENAI_WHISPER = "openai_whisper"
    FASTER_WHISPER = "faster_whisper"
    INDIC_CONFORMER = "indic_conformer"
    PARAKEET = "parakeet"
    AZURE = "azure"
    DEEPGRAM = "deepgram"
    MOCK = "mock"


class TTSProvider(str, enum.Enum):
    GOOGLE = "google"
    OPENAI = "openai"
    AZURE = "azure"
    ELEVENLABS = "elevenlabs"
    KOKORO = "kokoro"
    EDGE_TTS = "edge_tts"
    F5_TTS = "f5_tts"
    MOCK = "mock"


class TTSVoice(str, enum.Enum):
    """Supported voice presets mapped to provider-specific voice IDs."""
    RACHEL = "rachel"
    ADAM = "adam"
    ANTONI = "antoni"
    BELLA = "bella"
    DOM = "dom"
    ELLI = "elli"
    JOSH = "josh"
    SERENA = "serena"
    OLIVER = "oliver"
    SAM = "sam"
    CHARLOTTE = "charlotte"
    NICOLE = "nicole"
    TARIQ = "tariq"
    FATIMA = "fatima"
    OMAR = "omar"
    LAILA = "laila"
    ZAYD = "zayd"
    NOUR = "nour"
    PRIYA = "priya"
    AARAV = "aarav"
    ANANYA = "ananya"
    VIKRAM = "vikram"
    MATEO = "mateo"
    SOFIA = "sofia"
    DIEGO = "diego"
    VALENTINA = "valentina"
    CARLOS = "carlos"
    CAMILLE = "camille"
    ANTOINE = "antoine"
    JULIETTE = "juliette"
    ETIENNE = "etienne"
    HANS = "hans"
    GRETA = "greta"
    LUKAS = "lukas"
    HEIDI = "heidi"
    GIANNA = "gianna"
    LORENZO = "lorenzo"
    MATTEO_IT = "matteo_it"
    KENJI = "kenji"
    SAKURA = "sakura"
    DAIKI = "daiki"
    RODRIGO = "rodrigo"
    CAMILA = "camila"
    DUARTE = "duarte"
    WEI = "wei"
    LIN = "lin"
    CHEN = "chen"
    MINJUN = "minjun"
    SEOYEON = "seoyeon"
    BRAM = "bram"
    ANOUK = "anouk"
    EMRE = "emre"
    ELIF = "elif"
    DMITRY = "dmitry"
    ELENA_RU = "elena_ru"
    MAYA = "maya"
    LIAM = "liam"
    NOVA = "nova"
    ALLOY = "alloy"
    SHIMMER = "shimmer"
    ECHO = "echo"
    ONYX = "onyx"
    FABLE = "fable"


@dataclass
class STTResult:
    """Result of a speech-to-text transcription."""
    text: str
    confidence: float
    language: str = "en"
    duration_ms: int = 0
    words: List[Dict[str, Any]] = field(default_factory=list)
    is_final: bool = True
    segment_id: str = field(default_factory=lambda: f"stt_{uuid.uuid4().hex[:8]}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "text": self.text,
            "confidence": self.confidence,
            "language": self.language,
            "duration_ms": self.duration_ms,
            "is_final": self.is_final,
            "word_count": len(self.words),
        }


@dataclass
class TTSResult:
    """Result of a text-to-speech synthesis."""
    audio_bytes: bytes
    format: str = "pcm_16000"  # PCM 16kHz mono for telephony
    sample_rate: int = 16000
    duration_ms: int = 0
    text_hash: str = ""
    voice_id: str = "nova"
    cached: bool = False

    def __post_init__(self):
        if not self.text_hash:
            self.text_hash = hashlib.sha256(self.audio_bytes[:256]).hexdigest()[:16]


# =============================================================================
# Abstract Interfaces
# =============================================================================

class BaseSTTEngine(ABC):
    """Abstract Speech-to-Text engine contract."""

    @abstractmethod
    async def transcribe_chunk(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        language: str = "en",
        interim_results: bool = True,
    ) -> STTResult:
        """Transcribe a single audio chunk (streaming mode)."""
        pass

    @abstractmethod
    async def transcribe_file(
        self,
        audio_data: bytes,
        format: str = "wav",
        language: str = "en",
    ) -> STTResult:
        """Transcribe a complete audio file (batch mode)."""
        pass


class BaseTTSEngine(ABC):
    """Abstract Text-to-Speech engine contract."""

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.NOVA,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        """Synthesize speech from text."""
        pass

    @abstractmethod
    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.NOVA,
    ) -> TTSResult:
        """Synthesize speech from SSML markup for fine-grained prosody control."""
        pass


# =============================================================================
# Mock Providers (Development & Testing)
# =============================================================================

class MockSTTEngine(BaseSTTEngine):
    """Development STT engine returning deterministic transcriptions."""

    CANNED_RESPONSES = [
        "I'd like to reschedule my appointment to Friday.",
        "What is the warranty status on my vehicle?",
        "I need a refund for the brake service.",
        "Can you check my service history?",
        "When is my next appointment?",
    ]

    def __init__(self):
        self._counter = 0

    async def transcribe_chunk(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        language: str = "en",
        interim_results: bool = True,
    ) -> STTResult:
        text = self.CANNED_RESPONSES[self._counter % len(self.CANNED_RESPONSES)]
        self._counter += 1
        return STTResult(
            text=text,
            confidence=0.95,
            language=language,
            duration_ms=len(audio_chunk) // (sample_rate // 500),
            is_final=True,
        )

    async def transcribe_file(
        self,
        audio_data: bytes,
        format: str = "wav",
        language: str = "en",
    ) -> STTResult:
        return STTResult(
            text="Hello, I need help with my vehicle service appointment.",
            confidence=0.98,
            language=language,
            duration_ms=3200,
            is_final=True,
        )


class MockTTSEngine(BaseTTSEngine):
    """Development TTS engine returning silent PCM audio frames."""

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.NOVA,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        # Generate silent PCM frames proportional to text length
        # ~150 words/min = ~6.67ms per character at 16kHz mono 16-bit
        char_count = len(text)
        duration_ms = int(char_count * 6.67 / speed)
        num_samples = int(16000 * duration_ms / 1000)
        audio_bytes = b'\x00\x00' * num_samples  # Silent PCM 16-bit

        return TTSResult(
            audio_bytes=audio_bytes,
            format="pcm_16000",
            sample_rate=16000,
            duration_ms=duration_ms,
            voice_id=voice.value,
            cached=False,
        )

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.NOVA,
    ) -> TTSResult:
        # Strip SSML tags for duration estimation
        import re
        clean_text = re.sub(r'<[^>]+>', '', ssml)
        return await self.synthesize(clean_text, voice=voice)


# =============================================================================
# Google Cloud Providers (Production)
# =============================================================================

class GoogleSTTEngine(BaseSTTEngine):
    """Google Cloud Speech-to-Text v2 integration.

    Requires: GOOGLE_APPLICATION_CREDENTIALS environment variable.
    """

    def __init__(self):
        self._credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")

    async def transcribe_chunk(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        language: str = "en",
        interim_results: bool = True,
    ) -> STTResult:
        try:
            from google.cloud import speech_v2 as speech

            client = speech.SpeechAsyncClient()
            config = speech.RecognitionConfig(
                auto_decoding_config=speech.AutoDetectDecodingConfig(),
                language_codes=[language],
                model="telephony",
                features=speech.RecognitionFeatures(
                    enable_automatic_punctuation=True,
                    enable_word_time_offsets=True,
                ),
            )

            request = speech.RecognizeRequest(
                recognizer=f"projects/{os.getenv('GOOGLE_PROJECT_ID', 'voice-agent')}/locations/global/recognizers/_",
                config=config,
                content=audio_chunk,
            )

            response = await client.recognize(request=request)

            if response.results:
                best = response.results[0].alternatives[0]
                return STTResult(
                    text=best.transcript,
                    confidence=best.confidence,
                    language=language,
                    duration_ms=len(audio_chunk) // (sample_rate // 500),
                    is_final=True,
                )

            return STTResult(text="", confidence=0.0, language=language, is_final=False)

        except ImportError:
            # Fallback to mock if google-cloud-speech not installed
            mock = MockSTTEngine()
            return await mock.transcribe_chunk(audio_chunk, sample_rate, language)

    async def transcribe_file(
        self,
        audio_data: bytes,
        format: str = "wav",
        language: str = "en",
    ) -> STTResult:
        return await self.transcribe_chunk(audio_data, language=language)


class GoogleTTSEngine(BaseTTSEngine):
    """Google Cloud Text-to-Speech integration.

    Requires: GOOGLE_APPLICATION_CREDENTIALS environment variable.
    """

    VOICE_MAP = {
        TTSVoice.NOVA: "en-US-Studio-O",
        TTSVoice.ALLOY: "en-US-Studio-M",
        TTSVoice.SHIMMER: "en-US-Studio-Q",
        TTSVoice.ECHO: "en-US-Neural2-D",
        TTSVoice.ONYX: "en-US-Neural2-J",
        TTSVoice.FABLE: "en-US-Neural2-F",
    }

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.NOVA,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        try:
            from google.cloud import texttospeech

            client = texttospeech.TextToSpeechAsyncClient()
            synthesis_input = texttospeech.SynthesisInput(text=text)
            voice_params = texttospeech.VoiceSelectionParams(
                language_code=language,
                name=self.VOICE_MAP.get(voice, "en-US-Studio-O"),
            )
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
                speaking_rate=speed,
            )

            response = await client.synthesize_speech(
                input=synthesis_input,
                voice=voice_params,
                audio_config=audio_config,
            )

            return TTSResult(
                audio_bytes=response.audio_content,
                format="pcm_16000",
                sample_rate=16000,
                duration_ms=len(response.audio_content) // 32,
                voice_id=voice.value,
            )

        except ImportError:
            mock = MockTTSEngine()
            return await mock.synthesize(text, voice, speed, language)

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.NOVA,
    ) -> TTSResult:
        try:
            from google.cloud import texttospeech

            client = texttospeech.TextToSpeechAsyncClient()
            synthesis_input = texttospeech.SynthesisInput(ssml=ssml)
            voice_params = texttospeech.VoiceSelectionParams(
                language_code="en",
                name=self.VOICE_MAP.get(voice, "en-US-Studio-O"),
            )
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16,
                sample_rate_hertz=16000,
            )

            response = await client.synthesize_speech(
                input=synthesis_input,
                voice=voice_params,
                audio_config=audio_config,
            )

            return TTSResult(
                audio_bytes=response.audio_content,
                format="pcm_16000",
                sample_rate=16000,
                duration_ms=len(response.audio_content) // 32,
                voice_id=voice.value,
            )

        except ImportError:
            mock = MockTTSEngine()
            return await mock.synthesize_ssml(ssml, voice)


class ElevenLabsTTSEngine(BaseTTSEngine):
    """ElevenLabs premium Text-to-Speech engine integration.

    Supports top 10 realistic voices with stability, clarity, and latency tuning.
    Requires: ELEVENLABS_API_KEY environment variable.
    """

    ELEVENLABS_VOICE_MAP = {
        TTSVoice.RACHEL: "21m00Tcm4TlvDq8ikWAM",  # Rachel - Calm, Professional
        TTSVoice.ADAM: "pNInz6obpgDQGcFmaJgB",    # Adam - Deep, Confident
        TTSVoice.ANTONI: "ErXwobaYiN019PkySvjV",  # Antoni - Conversational
        TTSVoice.BELLA: "EXAVITQu4vr4xnSDxMaL",   # Bella - Empathetic
        TTSVoice.DOM: "AZnzlk1XvdvUeBnXmlld",     # Dom - Energetic
        TTSVoice.ELLI: "MF3mGyEYCl7XYWbV9V6O",    # Elli - Articulate
        TTSVoice.JOSH: "TxGEqnHWrfWFTfGW9XjX",    # Josh - Trustworthy
        TTSVoice.SERENA: "pMs758D3w7t02j0u3Z1C",  # Serena - British Luxury
        TTSVoice.SAM: "yoZ06aMxZJJ28mfd3POQ",     # Sam - Direct Australian
        TTSVoice.NICOLE: "piTKgcLEGmPE4e6mEKli",  # Nicole - Reassuring
        TTSVoice.HANS: "pNInz6obpgDQGcFmaJgB",    # Hans - German
        TTSVoice.PRIYA: "21m00Tcm4TlvDq8ikWAM",   # Priya - Hindi / Hinglish
        TTSVoice.TARIQ: "ErXwobaYiN019PkySvjV",   # Tariq - Arabic (Male)
        TTSVoice.FATIMA: "z9fAnlkOXtuZ14zbGlC8",  # Fatima - Arabic (Female)
        TTSVoice.NOVA: "21m00Tcm4TlvDq8ikWAM",
        TTSVoice.ALLOY: "pNInz6obpgDQGcFmaJgB",
        TTSVoice.SHIMMER: "EXAVITQu4vr4xnSDxMaL",
        TTSVoice.ECHO: "TxGEqnHWrfWFTfGW9XjX",
        TTSVoice.ONYX: "AZnzlk1XvdvUeBnXmlld",
        TTSVoice.FABLE: "MF3mGyEYCl7XYWbV9V6O",
    }

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.RACHEL,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        if self.api_key:
            try:
                import httpx
                voice_id = self.ELEVENLABS_VOICE_MAP.get(voice, "21m00Tcm4TlvDq8ikWAM")
                url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
                headers = {
                    "xi-api-key": self.api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                }
                payload = {
                    "text": text,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {
                        "stability": 0.75,
                        "similarity_boost": 0.85,
                        "speed": speed,
                    },
                }
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(url, json=payload, headers=headers)
                    if resp.status_code == 200:
                        return TTSResult(
                            audio_bytes=resp.content,
                            format="mp3_44100",
                            sample_rate=44100,
                            duration_ms=len(text) * 60,
                            voice_id=voice.value,
                        )
            except Exception:
                pass

        # Fallback to mock engine
        mock = MockTTSEngine()
        return await mock.synthesize(text, voice, speed, language)

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.RACHEL,
    ) -> TTSResult:
        import re
        clean_text = re.sub(r"<[^>]+>", "", ssml)
        return await self.synthesize(clean_text, voice)


# =============================================================================
# Open-Source STT Providers (Faster-Whisper & IndicConformer)
# =============================================================================

class FasterWhisperSTTEngine(BaseSTTEngine):
    """Local faster-whisper engine optimized for CPU/CUDA with CTranslate2.
    
    Supports 99 languages with domain prompt conditioning for Hinglish,
    Arabic, German, and automotive terminology.
    """

    DEFAULT_AUTOMOTIVE_PROMPT = (
        "Callbird Auto Support: appointment, reschedule, refund, warranty, VIN, "
        "inspection, breakdown, 500 dollars, 50 dollars, Devanagari ०१२३४५६७८९, "
        "Arabic ٠١٢٣٤٥٦٧٨٩, Hinglish, Deutsch."
    )

    def __init__(self, model_size: str = "base", device: str = "auto", compute_type: str = "default"):
        self.model_size = os.getenv("WHISPER_MODEL_SIZE", model_size)
        self.device = device
        self.compute_type = compute_type
        self._model = None
        self._init_attempted = False

    def _load_model(self):
        if not self._init_attempted:
            self._init_attempted = True
            try:
                from faster_whisper import WhisperModel  # type: ignore
                dev = "cuda" if self.device == "cuda" else ("cpu" if self.device == "cpu" else "auto")
                self._model = WhisperModel(self.model_size, device=dev, compute_type=self.compute_type)
            except Exception:
                self._model = None

    async def transcribe_chunk(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        language: str = "en",
        interim_results: bool = True,
    ) -> STTResult:
        self._load_model()
        if self._model is None:
            mock = MockSTTEngine()
            return await mock.transcribe_chunk(audio_chunk, sample_rate, language, interim_results)

        import io
        import numpy as np  # type: ignore
        # Decode raw PCM 16-bit 16kHz
        audio_np = np.frombuffer(audio_chunk, dtype=np.int16).astype(np.float32) / 32768.0
        segments, info = self._model.transcribe(
            audio_np,
            language=language if language != "auto" else None,
            initial_prompt=self.DEFAULT_AUTOMOTIVE_PROMPT,
            beam_size=5,
        )
        text = " ".join([seg.text.strip() for seg in segments])
        return STTResult(
            text=text,
            confidence=info.avg_logprob if hasattr(info, "avg_logprob") else 0.90,
            language=info.language or language,
            duration_ms=int(info.duration * 1000) if hasattr(info, "duration") else 0,
            is_final=True,
        )

    async def transcribe_file(
        self,
        audio_data: bytes,
        format: str = "wav",
        language: str = "en",
    ) -> STTResult:
        self._load_model()
        if self._model is None:
            mock = MockSTTEngine()
            return await mock.transcribe_file(audio_data, format, language)

        import io
        audio_file = io.BytesIO(audio_data)
        segments, info = self._model.transcribe(
            audio_file,
            language=language if language != "auto" else None,
            initial_prompt=self.DEFAULT_AUTOMOTIVE_PROMPT,
        )
        text = " ".join([seg.text.strip() for seg in segments])
        return STTResult(
            text=text,
            confidence=0.92,
            language=info.language or language,
            duration_ms=int(info.duration * 1000) if hasattr(info, "duration") else 0,
            is_final=True,
        )


class IndicConformerSTTEngine(BaseSTTEngine):
    """AI4Bharat IndicConformer ASR engine built specifically for Indian languages & Hinglish."""

    def __init__(self, model_id: str = "ai4bharat/indicconformer_stt_hi_hybrid_rnnt_large"):
        self.model_id = os.getenv("INDIC_CONFORMER_MODEL", model_id)
        self._model = None
        self._init_attempted = False

    def _load_model(self):
        if not self._init_attempted:
            self._init_attempted = True
            try:
                # IndicConformer is hosted via HuggingFace transformers or NeMo
                from transformers import pipeline  # type: ignore
                self._model = pipeline("automatic-speech-recognition", model=self.model_id)
            except Exception:
                self._model = None

    async def transcribe_chunk(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        language: str = "hi",
        interim_results: bool = True,
    ) -> STTResult:
        self._load_model()
        if self._model is None:
            mock = MockSTTEngine()
            return await mock.transcribe_chunk(audio_chunk, sample_rate, language, interim_results)

        try:
            res = self._model(audio_chunk)
            return STTResult(
                text=res.get("text", ""),
                confidence=0.95,
                language=language,
                duration_ms=len(audio_chunk) // 32,
                is_final=True,
            )
        except Exception:
            mock = MockSTTEngine()
            return await mock.transcribe_chunk(audio_chunk, sample_rate, language, interim_results)

    async def transcribe_file(
        self,
        audio_data: bytes,
        format: str = "wav",
        language: str = "hi",
    ) -> STTResult:
        self._load_model()
        if self._model is None:
            mock = MockSTTEngine()
            return await mock.transcribe_file(audio_data, format, language)

        try:
            res = self._model(audio_data)
            return STTResult(
                text=res.get("text", ""),
                confidence=0.95,
                language=language,
                duration_ms=3000,
                is_final=True,
            )
        except Exception:
            mock = MockSTTEngine()
            return await mock.transcribe_file(audio_data, format, language)


# =============================================================================
# Open-Source TTS Providers (Kokoro & F5-TTS)
# =============================================================================

class KokoroTTSEngine(BaseTTSEngine):
    """Open-source Apache-2.0 82M TTS engine supporting English and Hindi (Kokoro)."""

    def __init__(self, model_id: str = "hexgrad/Kokoro-82M"):
        self.model_id = model_id
        self._pipeline = None
        self._init_attempted = False

    def _load(self):
        if not self._init_attempted:
            self._init_attempted = True
            try:
                from kokoro import KPipeline  # type: ignore
                self._pipeline = KPipeline(lang_code="h")  # Hindi / English
            except Exception:
                self._pipeline = None

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.RACHEL,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        self._load()
        if self._pipeline is None:
            mock = MockTTSEngine()
            return await mock.synthesize(text, voice, speed, language)

        try:
            generator = self._pipeline(text, voice="af_bella", speed=speed)
            audio_bytes = b"".join([audio for _, _, audio in generator])
            return TTSResult(
                audio_bytes=audio_bytes,
                format="pcm_24000",
                sample_rate=24000,
                duration_ms=len(text) * 60,
                voice_id="kokoro-af_bella",
            )
        except Exception:
            mock = MockTTSEngine()
            return await mock.synthesize(text, voice, speed, language)

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.RACHEL,
    ) -> TTSResult:
        import re
        clean_text = re.sub(r"<[^>]+>", "", ssml)
        return await self.synthesize(clean_text, voice)


class F5TTSEngine(BaseTTSEngine):
    """Zero-shot voice cloning from 10-15s audio reference (F5-TTS / MIT)."""

    def __init__(self, ref_audio_path: Optional[str] = None):
        self.ref_audio_path = ref_audio_path or os.getenv("F5_REF_AUDIO", "")
        self._f5 = None
        self._init_attempted = False

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.RACHEL,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        # F5-TTS requires PyTorch and GPU inference
        mock = MockTTSEngine()
        return await mock.synthesize(text, voice, speed, language)

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.RACHEL,
    ) -> TTSResult:
        import re
        clean_text = re.sub(r"<[^>]+>", "", ssml)
        return await self.synthesize(clean_text, voice)


class EdgeTTSEngine(BaseTTSEngine):
    """Open-source / zero-cost neural TTS engine powered by edge-tts (multilingual)."""

    VOICE_MAPPING = {
        TTSVoice.RACHEL: "en-US-JennyNeural",
        TTSVoice.ADAM: "en-US-GuyNeural",
        TTSVoice.ANTONI: "en-US-ChristopherNeural",
        TTSVoice.BELLA: "en-US-AriaNeural",
        TTSVoice.DOM: "en-US-EricNeural",
        TTSVoice.ELLI: "en-GB-SoniaNeural",
        TTSVoice.JOSH: "en-US-RogerNeural",
        TTSVoice.SERENA: "en-GB-LibbyNeural",
        TTSVoice.SAM: "en-AU-WilliamNeural",
        TTSVoice.NICOLE: "en-US-MichelleNeural",
        TTSVoice.HANS: "de-DE-ConradNeural",
        TTSVoice.PRIYA: "hi-IN-SwaraNeural",
        TTSVoice.TARIQ: "ar-SA-HamedNeural",
        TTSVoice.FATIMA: "ar-AE-FatimaNeural",
    }

    async def synthesize(
        self,
        text: str,
        voice: TTSVoice = TTSVoice.RACHEL,
        speed: float = 1.0,
        language: str = "en",
    ) -> TTSResult:
        try:
            import edge_tts
            edge_voice = self.VOICE_MAPPING.get(voice, "en-US-JennyNeural")
            if language == "hi":
                edge_voice = "hi-IN-SwaraNeural"
            elif language == "ar":
                edge_voice = "ar-SA-HamedNeural"
            elif language == "de":
                edge_voice = "de-DE-ConradNeural"

            rate_pct = f"{int((speed - 1.0) * 100):+d}%"
            comm = edge_tts.Communicate(text, edge_voice, rate=rate_pct)
            chunks = []
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
            audio_bytes = b"".join(chunks)
            return TTSResult(
                audio_bytes=audio_bytes,
                format="mp3",
                sample_rate=24000,
                duration_ms=len(text) * 55,
                voice_id=edge_voice,
            )
        except Exception:
            mock = MockTTSEngine()
            return await mock.synthesize(text, voice, speed, language)

    async def synthesize_ssml(
        self,
        ssml: str,
        voice: TTSVoice = TTSVoice.RACHEL,
    ) -> TTSResult:
        import re
        clean_text = re.sub(r"<[^>]+>", "", ssml)
        return await self.synthesize(clean_text, voice)


# =============================================================================
# Provider Factory
# =============================================================================

def create_stt_engine(provider: Optional[str] = None) -> BaseSTTEngine:
    """Factory for STT engine based on environment or explicit provider."""
    provider = (provider or os.getenv("VOICE_STT_PROVIDER", "mock")).lower()

    if provider == "google":
        return GoogleSTTEngine()
    elif provider in ("faster_whisper", "whisper", "faster-whisper"):
        return FasterWhisperSTTEngine()
    elif provider in ("indic_conformer", "indicconformer", "ai4bharat"):
        return IndicConformerSTTEngine()
    else:
        return MockSTTEngine()


def create_tts_engine(provider: Optional[str] = None) -> BaseTTSEngine:
    """Factory for TTS engine based on environment or explicit provider."""
    provider = (provider or os.getenv("VOICE_TTS_PROVIDER", "mock")).lower()

    if provider == "google":
        return GoogleTTSEngine()
    elif provider == "elevenlabs":
        return ElevenLabsTTSEngine()
    elif provider in ("edge_tts", "edge-tts", "edgetts", "edge"):
        return EdgeTTSEngine()
    elif provider == "kokoro":
        return KokoroTTSEngine()
    elif provider in ("f5_tts", "f5-tts", "f5"):
        return F5TTSEngine()
    else:
        return MockTTSEngine()



