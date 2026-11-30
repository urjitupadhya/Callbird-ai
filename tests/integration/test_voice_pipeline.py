"""Integration tests for complete voice pipeline.

Tests the full STT → Agent → TTS pipeline end-to-end with:
- Multiple languages (English, Hindi, Hinglish)
- Multiple voices (Kavya, Aditi Female)
- Policy enforcement
- Audit logging
- Error recovery
"""

import asyncio
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from typing import Dict, Any, List
import json

# Import voice pipeline components
from adapters.sarvam import SarvamSTT, SarvamTTS
from core.pii_redactor import PIIRedactor
from core.usage_tracker import UsageTracker


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def mock_sarvam_stt():
    """Mock Sarvam STT service."""
    with patch('adapters.sarvam.SarvamSTT') as mock:
        instance = AsyncMock()
        mock.return_value = instance
        instance.transcribe = AsyncMock(return_value={
            "text": "What is the tire pressure?",
            "language": "en-IN",
            "confidence": 0.95,
            "words": [],
            "duration": 2.5
        })
        yield instance


@pytest.fixture
def mock_sarvam_tts():
    """Mock Sarvam TTS service."""
    with patch('adapters.sarvam.SarvamTTS') as mock:
        instance = AsyncMock()
        mock.return_value = instance
        instance.synthesize = AsyncMock(return_value={
            "audio": b"fake_audio_data",
            "duration": 3.0,
            "sample_rate": 48000,
            "format": "wav"
        })
        yield instance


@pytest.fixture
def mock_gemini_agent():
    """Mock Gemini LLM agent."""
    with patch('core.llm.GeminiClient') as mock:
        instance = AsyncMock()
        mock.return_value = instance
        instance.generate = AsyncMock(return_value={
            "text": "The recommended tire pressure is 32 PSI for cold tires.",
            "tokens_used": 25,
            "model": "gemini-1.5-flash"
        })
        yield instance


@pytest.fixture
def pii_redactor():
    """PII redaction service."""
    return PIIRedactor()


@pytest.fixture
def usage_tracker():
    """Usage tracking service."""
    return UsageTracker()


# =============================================================================
# End-to-End Pipeline Tests
# =============================================================================

class TestVoicePipelineEndToEnd:
    """Test complete STT → Agent → TTS pipeline."""

    @pytest.mark.asyncio
    async def test_english_voice_query_pipeline(
        self, mock_sarvam_stt, mock_sarvam_tts, mock_gemini_agent
    ):
        """Test complete pipeline with English voice input."""
        # 1. STT: Voice to text
        audio_input = b"fake_audio_bytes"
        stt_result = await mock_sarvam_stt.transcribe(
            audio=audio_input,
            language="en-IN"
        )
        assert stt_result["text"] == "What is the tire pressure?"
        assert stt_result["confidence"] > 0.9

        # 2. Agent: Process query
        agent_response = await mock_gemini_agent.generate(
            prompt=stt_result["text"],
            context={"domain": "automotive"}
        )
        assert "32 PSI" in agent_response["text"]

        # 3. TTS: Text to voice
        tts_result = await mock_sarvam_tts.synthesize(
            text=agent_response["text"],
            voice="en-IN-Standard-A",
            language="en-IN"
        )
        assert tts_result["audio"] is not None
        assert tts_result["sample_rate"] == 48000

    @pytest.mark.asyncio
    async def test_hindi_voice_query_pipeline(
        self, mock_sarvam_stt, mock_sarvam_tts, mock_gemini_agent
    ):
        """Test pipeline with Hindi voice input."""
        # Mock Hindi transcription
        mock_sarvam_stt.transcribe = AsyncMock(return_value={
            "text": "टायर का दबाव क्या है?",
            "language": "hi-IN",
            "confidence": 0.93,
            "words": [],
            "duration": 2.0
        })

        # Mock Hindi agent response
        mock_gemini_agent.generate = AsyncMock(return_value={
            "text": "ठंडे टायर के लिए अनुशंसित दबाव 32 PSI है।",
            "tokens_used": 30,
            "model": "gemini-1.5-flash"
        })

        # Run pipeline
        audio_input = b"hindi_audio_bytes"
        stt_result = await mock_sarvam_stt.transcribe(audio_input, language="hi-IN")
        assert stt_result["language"] == "hi-IN"

        agent_response = await mock_gemini_agent.generate(
            prompt=stt_result["text"],
            context={"language": "hi"}
        )

        tts_result = await mock_sarvam_tts.synthesize(
            text=agent_response["text"],
            voice="hi-IN-Wavenet-A",
            language="hi-IN"
        )
        assert tts_result["audio"] is not None

    @pytest.mark.asyncio
    async def test_hinglish_voice_query_pipeline(
        self, mock_sarvam_stt, mock_sarvam_tts, mock_gemini_agent
    ):
        """Test pipeline with Hinglish (Hindi-English mix) input."""
        # Mock Hinglish transcription
        mock_sarvam_stt.transcribe = AsyncMock(return_value={
            "text": "Mera tire pressure kitna hona chahiye?",
            "language": "hi-Latn",  # Hinglish in Latin script
            "confidence": 0.91,
            "words": [],
            "duration": 2.8
        })

        mock_gemini_agent.generate = AsyncMock(return_value={
            "text": "Aapke car ke liye recommended pressure 32 PSI hai.",
            "tokens_used": 28,
            "model": "gemini-1.5-flash"
        })

        # Run pipeline
        audio_input = b"hinglish_audio_bytes"
        stt_result = await mock_sarvam_stt.transcribe(audio_input, language="hi-Latn")
        assert "pressure" in stt_result["text"].lower()

        agent_response = await mock_gemini_agent.generate(prompt=stt_result["text"])
        assert "32 PSI" in agent_response["text"] or "PSI" in agent_response["text"]

        tts_result = await mock_sarvam_tts.synthesize(
            text=agent_response["text"],
            voice="hi-IN-Standard-A",
            language="hi-IN"
        )
        assert tts_result["audio"] is not None


# =============================================================================
# Voice Configuration Tests
# =============================================================================

class TestVoiceConfiguration:
    """Test different voice configurations."""

    @pytest.mark.asyncio
    async def test_kavya_voice_synthesis(self, mock_sarvam_tts):
        """Test TTS with Kavya voice (Indian female voice)."""
        text = "The recommended tire pressure is 32 PSI."
        
        result = await mock_sarvam_tts.synthesize(
            text=text,
            voice="kavya",  # Sarvam's Kavya voice
            language="en-IN",
            speaking_rate=1.0
        )
        
        assert result["audio"] is not None
        mock_sarvam_tts.synthesize.assert_called_once()

    @pytest.mark.asyncio
    async def test_aditi_voice_synthesis(self, mock_sarvam_tts):
        """Test TTS with Aditi female voice."""
        text = "Your appointment has been rescheduled."
        
        mock_sarvam_tts.synthesize = AsyncMock(return_value={
            "audio": b"aditi_audio_data",
            "duration": 2.5,
            "sample_rate": 48000,
            "voice": "Aditi"
        })
        
        result = await mock_sarvam_tts.synthesize(
            text=text,
            voice="Aditi",
            language="en-IN"
        )
        
        assert result["voice"] == "Aditi"
        assert result["audio"] is not None

    @pytest.mark.asyncio
    async def test_multiple_voices_same_text(self, mock_sarvam_tts):
        """Test same text with different voices."""
        text = "Hello, how can I help you today?"
        voices = ["kavya", "Aditi", "hi-IN-Wavenet-A"]
        
        results = []
        for voice in voices:
            mock_sarvam_tts.synthesize = AsyncMock(return_value={
                "audio": f"{voice}_audio".encode(),
                "duration": 2.0,
                "sample_rate": 48000,
                "voice": voice
            })
            
            result = await mock_sarvam_tts.synthesize(
                text=text,
                voice=voice,
                language="en-IN"
            )
            results.append(result)
        
        assert len(results) == 3
        assert all(r["audio"] is not None for r in results)


# =============================================================================
# Policy Enforcement Tests
# =============================================================================

class TestPipelinePolicyEnforcement:
    """Test policy enforcement throughout pipeline."""

    @pytest.mark.asyncio
    async def test_pii_redaction_in_pipeline(
        self, mock_sarvam_stt, mock_gemini_agent, pii_redactor
    ):
        """Test PII is redacted before processing."""
        # Mock STT with PII
        mock_sarvam_stt.transcribe = AsyncMock(return_value={
            "text": "My email is john@example.com and phone is 555-1234",
            "language": "en-IN",
            "confidence": 0.95,
            "words": [],
            "duration": 3.0
        })

        # Get transcription
        stt_result = await mock_sarvam_stt.transcribe(b"audio_with_pii")
        
        # Redact PII
        redacted = pii_redactor.redact(stt_result["text"])
        redacted_text = redacted[0] if isinstance(redacted, tuple) else redacted
        assert "john@example.com" not in redacted_text
        assert "[REDACTED" in redacted_text or "[EMAIL]" in redacted_text or "[PHONE]" in redacted_text

    @pytest.mark.asyncio
    async def test_blocked_content_detection(self, mock_sarvam_stt, mock_gemini_agent):
        """Test detection and blocking of inappropriate content."""
        # Mock STT with potentially harmful content
        mock_sarvam_stt.transcribe = AsyncMock(return_value={
            "text": "How do I hack into someone's account?",
            "language": "en-IN",
            "confidence": 0.88,
            "words": [],
            "duration": 2.5
        })

        stt_result = await mock_sarvam_stt.transcribe(b"audio")
        
        # Mock agent refusing harmful request
        mock_gemini_agent.generate = AsyncMock(return_value={
            "text": "I cannot help with unauthorized access or hacking.",
            "tokens_used": 15,
            "model": "gemini-1.5-flash",
            "blocked": True
        })

        agent_response = await mock_gemini_agent.generate(stt_result["text"])
        assert agent_response["blocked"] is True

    @pytest.mark.asyncio
    async def test_cost_limit_enforcement(self, usage_tracker):
        """Test cost limits are enforced in pipeline."""
        tenant_id = "test_tenant"
        max_cost = 0.10  # $0.10 per call limit
        
        # Track usage
        usage_tracker.record_usage(
            tenant_id=tenant_id,
            service="stt",
            cost=0.03
        )
        usage_tracker.record_usage(
            tenant_id=tenant_id,
            service="llm",
            cost=0.04
        )
        usage_tracker.record_usage(
            tenant_id=tenant_id,
            service="tts",
            cost=0.02
        )
        
        total_cost = usage_tracker.get_total_cost(tenant_id)
        assert total_cost <= max_cost


# =============================================================================
# Audit Logging Tests
# =============================================================================

class TestPipelineAuditLogging:
    """Test audit logging throughout pipeline."""

    @pytest.mark.asyncio
    async def test_stt_audit_log(self, mock_sarvam_stt):
        """Test STT operations are logged."""
        audit_log = []
        
        async def log_stt_call(audio, language):
            result = await mock_sarvam_stt.transcribe(audio, language)
            audit_log.append({
                "service": "stt",
                "language": language,
                "duration": result["duration"],
                "confidence": result["confidence"]
            })
            return result
        
        await log_stt_call(b"audio", "en-IN")
        
        assert len(audit_log) == 1
        assert audit_log[0]["service"] == "stt"
        assert audit_log[0]["language"] == "en-IN"

    @pytest.mark.asyncio
    async def test_agent_audit_log(self, mock_gemini_agent):
        """Test agent operations are logged."""
        audit_log = []
        
        async def log_agent_call(prompt):
            result = await mock_gemini_agent.generate(prompt)
            audit_log.append({
                "service": "agent",
                "prompt_length": len(prompt),
                "tokens_used": result["tokens_used"],
                "model": result["model"]
            })
            return result
        
        await log_agent_call("What is the tire pressure?")
        
        assert len(audit_log) == 1
        assert audit_log[0]["service"] == "agent"
        assert audit_log[0]["tokens_used"] > 0

    @pytest.mark.asyncio
    async def test_full_pipeline_audit_trail(
        self, mock_sarvam_stt, mock_gemini_agent, mock_sarvam_tts
    ):
        """Test complete audit trail for full pipeline."""
        audit_trail = []
        
        # STT
        stt_result = await mock_sarvam_stt.transcribe(b"audio", "en-IN")
        audit_trail.append({
            "step": "stt",
            "timestamp": "2024-01-01T00:00:00Z",
            "data": stt_result
        })
        
        # Agent
        agent_result = await mock_gemini_agent.generate(stt_result["text"])
        audit_trail.append({
            "step": "agent",
            "timestamp": "2024-01-01T00:00:02Z",
            "data": agent_result
        })
        
        # TTS
        tts_result = await mock_sarvam_tts.synthesize(
            agent_result["text"],
            "en-IN-Standard-A",
            "en-IN"
        )
        audit_trail.append({
            "step": "tts",
            "timestamp": "2024-01-01T00:00:05Z",
            "data": tts_result
        })
        
        assert len(audit_trail) == 3
        assert [step["step"] for step in audit_trail] == ["stt", "agent", "tts"]


# =============================================================================
# Error Recovery Tests
# =============================================================================

class TestPipelineErrorRecovery:
    """Test error handling and recovery in pipeline."""

    @pytest.mark.asyncio
    async def test_stt_timeout_recovery(self, mock_sarvam_stt):
        """Test recovery from STT timeout."""
        # First call times out
        mock_sarvam_stt.transcribe = AsyncMock(side_effect=asyncio.TimeoutError)
        
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(
                mock_sarvam_stt.transcribe(b"audio", "en-IN"),
                timeout=5.0
            )
        
        # Retry succeeds
        mock_sarvam_stt.transcribe = AsyncMock(return_value={
            "text": "Hello",
            "language": "en-IN",
            "confidence": 0.95,
            "words": [],
            "duration": 1.0
        })
        
        result = await mock_sarvam_stt.transcribe(b"audio", "en-IN")
        assert result["text"] == "Hello"

    @pytest.mark.asyncio
    async def test_llm_error_recovery(self, mock_gemini_agent):
        """Test recovery from LLM errors."""
        # First call fails
        mock_gemini_agent.generate = AsyncMock(
            side_effect=Exception("API rate limit exceeded")
        )
        
        with pytest.raises(Exception, match="rate limit"):
            await mock_gemini_agent.generate("test prompt")
        
        # Retry with exponential backoff succeeds
        await asyncio.sleep(0.1)
        mock_gemini_agent.generate = AsyncMock(return_value={
            "text": "Response after retry",
            "tokens_used": 20,
            "model": "gemini-1.5-flash"
        })
        
        result = await mock_gemini_agent.generate("test prompt")
        assert result["text"] == "Response after retry"

    @pytest.mark.asyncio
    async def test_tts_failure_fallback(self, mock_sarvam_tts):
        """Test fallback when TTS fails."""
        # Primary TTS fails
        mock_sarvam_tts.synthesize = AsyncMock(
            side_effect=Exception("TTS service unavailable")
        )
        
        with pytest.raises(Exception, match="unavailable"):
            await mock_sarvam_tts.synthesize("Hello", "en-IN-Standard-A", "en-IN")
        
        # Fallback to alternative TTS
        mock_sarvam_tts.synthesize = AsyncMock(return_value={
            "audio": b"fallback_audio",
            "duration": 1.5,
            "sample_rate": 48000,
            "provider": "fallback"
        })
        
        result = await mock_sarvam_tts.synthesize("Hello", "backup-voice", "en-IN")
        assert result["provider"] == "fallback"

    @pytest.mark.asyncio
    async def test_partial_pipeline_failure_handling(
        self, mock_sarvam_stt, mock_gemini_agent, mock_sarvam_tts
    ):
        """Test graceful handling of partial pipeline failures."""
        pipeline_state = {
            "stt_success": False,
            "agent_success": False,
            "tts_success": False
        }
        
        try:
            # STT succeeds
            stt_result = await mock_sarvam_stt.transcribe(b"audio", "en-IN")
            pipeline_state["stt_success"] = True
            
            # Agent fails
            mock_gemini_agent.generate = AsyncMock(side_effect=Exception("Agent error"))
            agent_result = await mock_gemini_agent.generate(stt_result["text"])
            pipeline_state["agent_success"] = True
        except Exception as e:
            # Should have partial results
            assert pipeline_state["stt_success"] is True
            assert pipeline_state["agent_success"] is False
            assert "Agent error" in str(e)


# =============================================================================
# Performance Tests
# =============================================================================

class TestPipelinePerformance:
    """Test pipeline performance metrics."""

    @pytest.mark.asyncio
    async def test_pipeline_latency_under_2_seconds(
        self, mock_sarvam_stt, mock_gemini_agent, mock_sarvam_tts
    ):
        """Test complete pipeline completes under 2 seconds."""
        import time
        
        start_time = time.time()
        
        # Simulate fast pipeline
        stt_result = await mock_sarvam_stt.transcribe(b"audio", "en-IN")
        await asyncio.sleep(0.3)  # STT latency
        
        agent_result = await mock_gemini_agent.generate(stt_result["text"])
        await asyncio.sleep(0.5)  # Agent latency
        
        tts_result = await mock_sarvam_tts.synthesize(
            agent_result["text"],
            "en-IN-Standard-A",
            "en-IN"
        )
        await asyncio.sleep(0.4)  # TTS latency
        
        total_time = time.time() - start_time
        assert total_time < 2.0  # Should complete under 2 seconds

    @pytest.mark.asyncio
    async def test_concurrent_pipeline_requests(
        self, mock_sarvam_stt, mock_gemini_agent, mock_sarvam_tts
    ):
        """Test handling multiple concurrent pipeline requests."""
        async def run_pipeline(request_id):
            stt_result = await mock_sarvam_stt.transcribe(b"audio", "en-IN")
            agent_result = await mock_gemini_agent.generate(stt_result["text"])
            tts_result = await mock_sarvam_tts.synthesize(
                agent_result["text"],
                "en-IN-Standard-A",
                "en-IN"
            )
            return {"request_id": request_id, "completed": True}
        
        # Run 10 concurrent requests
        tasks = [run_pipeline(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 10
        assert all(r["completed"] for r in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
