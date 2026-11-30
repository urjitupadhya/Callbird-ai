"""Tests for Agora Voice SDK Integration.

Tests cover:
- Token generation with official Agora SDK
- Channel creation and lifecycle management
- Participant join/leave events
- Token expiration handling
- Error cases (missing credentials, invalid inputs)
- Integration with voice workflow
"""

from __future__ import annotations

import asyncio
import os
import time
import pytest
from unittest.mock import Mock, patch, AsyncMock

# Import Agora modules
from adapters.agora_voice import (
    AgoraConfig,
    AgoraTokenGenerator,
    AgoraVoiceChannel,
    AgoraVoiceManager,
    get_agora_manager,
    create_voice_agent_channel,
    AGORA_SDK_AVAILABLE,
)


# =============================================================================
# Token Generation Tests
# =============================================================================

class TestAgoraTokenGenerator:
    """Tests for Agora RTC token generation."""

    def test_generate_token_with_valid_credentials(self):
        """Token generation should succeed with valid APP_ID and CERTIFICATE."""
        token = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id_12345",
            app_certificate="test_certificate_67890",
            channel_name="test_channel",
            uid=12345,
            role=1,
            expire_time=3600
        )
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
        
        if AGORA_SDK_AVAILABLE:
            # Official SDK tokens start with specific prefixes
            assert len(token) > 50  # Real tokens are long
        else:
            # Fallback tokens contain colon separator
            assert ":" in token

    def test_generate_token_without_certificate_fallback(self):
        """Token generation without certificate should log warning and return app_id."""
        token = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="",
            channel_name="test_channel",
            uid=0,
            role=1,
            expire_time=3600
        )
        
        assert token == "test_app_id"

    def test_generate_token_missing_app_id_raises_error(self):
        """Token generation without app_id should raise ValueError."""
        with pytest.raises(ValueError, match="AGORA_APP_ID is required"):
            AgoraTokenGenerator.generate_rtc_token(
                app_id="",
                app_certificate="test_cert",
                channel_name="test_channel",
                uid=0,
                role=1,
                expire_time=3600
            )

    def test_generate_token_with_different_roles(self):
        """Token generation should support publisher and subscriber roles."""
        # Publisher role (1)
        token_pub = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="test_cert",
            channel_name="test_channel",
            uid=100,
            role=1,
            expire_time=3600
        )
        
        # Subscriber role (2)
        token_sub = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="test_cert",
            channel_name="test_channel",
            uid=200,
            role=2,
            expire_time=3600
        )
        
        assert token_pub is not None
        assert token_sub is not None
        # Tokens should be different for different roles
        if AGORA_SDK_AVAILABLE:
            assert token_pub != token_sub

    def test_generate_token_with_dynamic_uid(self):
        """Token generation should support dynamic UID (uid=0)."""
        token = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="test_cert",
            channel_name="test_channel",
            uid=0,  # Dynamic assignment
            role=1,
            expire_time=3600
        )
        
        assert token is not None
        assert isinstance(token, str)

    def test_generate_token_with_custom_expiry(self):
        """Token generation should support custom expiration times."""
        # Short expiry (10 minutes)
        token_short = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="test_cert",
            channel_name="test_channel",
            uid=123,
            role=1,
            expire_time=600
        )
        
        # Long expiry (24 hours)
        token_long = AgoraTokenGenerator.generate_rtc_token(
            app_id="test_app_id",
            app_certificate="test_cert",
            channel_name="test_channel",
            uid=123,
            role=1,
            expire_time=86400
        )
        
        assert token_short is not None
        assert token_long is not None


# =============================================================================
# Channel Management Tests
# =============================================================================

class TestAgoraVoiceChannel:
    """Tests for Agora voice channel lifecycle."""

    @pytest.fixture
    def config(self):
        """Create test Agora configuration."""
        return AgoraConfig(
            app_id="test_app_id",
            app_certificate="test_cert",
            region="GLOBAL",
            enable_noise_suppression=True,
            enable_3d_audio=False
        )

    @pytest.fixture
    def channel(self, config):
        """Create test channel."""
        return AgoraVoiceChannel(config, "test_channel_001")

    @pytest.mark.asyncio
    async def test_channel_initialization(self, channel):
        """Channel initialization should set is_active to True."""
        assert channel.is_active is False
        
        await channel.initialize()
        
        assert channel.is_active is True
        assert channel.channel_name == "test_channel_001"

    @pytest.mark.asyncio
    async def test_user_join_channel(self, channel):
        """User joining should add to participants and trigger callback."""
        await channel.initialize()
        
        # Set up callback mock
        callback_called = False
        callback_uid = None
        
        async def on_join(uid, info):
            nonlocal callback_called, callback_uid
            callback_called = True
            callback_uid = uid
        
        channel.on_user_joined = on_join
        
        # User joins
        result = await channel.join_channel(
            uid=12345,
            token="test_token",
            user_info={"name": "TestUser"}
        )
        
        assert result["channel"] == "test_channel_001"
        assert result["uid"] == 12345
        assert result["participants"] == 1
        assert 12345 in channel.participants
        assert callback_called
        assert callback_uid == 12345

    @pytest.mark.asyncio
    async def test_user_leave_channel(self, channel):
        """User leaving should remove from participants and trigger callback."""
        await channel.initialize()
        
        # User joins first
        await channel.join_channel(uid=12345, token="test_token")
        assert 12345 in channel.participants
        
        # Set up leave callback
        callback_called = False
        callback_uid = None
        
        async def on_leave(uid, info):
            nonlocal callback_called, callback_uid
            callback_called = True
            callback_uid = uid
        
        channel.on_user_left = on_leave
        
        # User leaves
        await channel.leave_channel(12345)
        
        assert 12345 not in channel.participants
        assert callback_called
        assert callback_uid == 12345

    @pytest.mark.asyncio
    async def test_multiple_participants(self, channel):
        """Channel should support multiple participants."""
        await channel.initialize()
        
        # Multiple users join
        await channel.join_channel(uid=100, token="token1")
        await channel.join_channel(uid=200, token="token2")
        await channel.join_channel(uid=300, token="token3")
        
        participants = channel.get_participants()
        assert len(participants) == 3
        assert 100 in participants
        assert 200 in participants
        assert 300 in participants

    @pytest.mark.asyncio
    async def test_process_audio_frame(self, channel):
        """Audio frame processing should update participant state and trigger callback."""
        await channel.initialize()
        await channel.join_channel(uid=555, token="test_token")
        
        # Set up audio callback
        audio_received = False
        received_data = None
        
        async def on_audio(uid, audio_data, sample_rate):
            nonlocal audio_received, received_data
            audio_received = True
            received_data = audio_data
        
        channel.on_audio_frame = on_audio
        
        # Process audio
        test_audio = b'\x00\x01\x02\x03' * 100
        await channel.process_audio_frame(uid=555, audio_data=test_audio, sample_rate=48000)
        
        assert audio_received
        assert received_data == test_audio
        assert channel.participants[555]["is_speaking"] is True

    @pytest.mark.asyncio
    async def test_audio_from_unknown_user_logged(self, channel):
        """Audio from non-participant should be logged as warning."""
        await channel.initialize()
        
        # Process audio from user not in channel
        await channel.process_audio_frame(
            uid=999,
            audio_data=b'\x00' * 100,
            sample_rate=48000
        )
        
        # Should not crash, just log warning

    @pytest.mark.asyncio
    async def test_set_audio_profile(self, channel):
        """Audio profile configuration should update channel settings."""
        await channel.initialize()
        
        await channel.set_audio_profile(
            profile="music_standard",
            scenario="education"
        )
        
        assert channel.config.audio_profile == "music_standard"
        assert channel.config.audio_scenario == "education"

    @pytest.mark.asyncio
    async def test_enable_ai_features(self, channel):
        """AI features should be configurable."""
        await channel.initialize()
        
        # Enable noise suppression
        await channel.enable_ai_noise_suppression(True)
        assert channel.config.enable_noise_suppression is True
        
        # Disable noise suppression
        await channel.enable_ai_noise_suppression(False)
        assert channel.config.enable_noise_suppression is False
        
        # Enable 3D audio
        await channel.enable_3d_spatial_audio(True)
        assert channel.config.enable_3d_audio is True

    @pytest.mark.asyncio
    async def test_channel_close(self, channel):
        """Closing channel should deactivate and clear participants."""
        await channel.initialize()
        await channel.join_channel(uid=100, token="token1")
        await channel.join_channel(uid=200, token="token2")
        
        assert channel.is_active is True
        assert len(channel.participants) == 2
        
        await channel.close()
        
        assert channel.is_active is False
        assert len(channel.participants) == 0


# =============================================================================
# Voice Manager Tests
# =============================================================================

class TestAgoraVoiceManager:
    """Tests for Agora voice manager."""

    @pytest.fixture
    def manager(self):
        """Create test manager."""
        return AgoraVoiceManager(
            app_id="test_app_id",
            app_certificate="test_cert",
            region="NORTH_AMERICA"
        )

    @pytest.mark.asyncio
    async def test_create_channel(self, manager):
        """Channel creation should return initialized channel."""
        channel = await manager.create_channel(
            channel_name="session_001",
            enable_noise_suppression=True,
            enable_3d_audio=False
        )
        
        assert channel is not None
        assert channel.channel_name == "session_001"
        assert channel.is_active is True
        assert "session_001" in manager.channels

    @pytest.mark.asyncio
    async def test_create_duplicate_channel_returns_existing(self, manager):
        """Creating duplicate channel should return existing instance."""
        channel1 = await manager.create_channel("dup_channel")
        channel2 = await manager.create_channel("dup_channel")
        
        assert channel1 is channel2
        assert len(manager.channels) == 1

    def test_generate_token_via_manager(self, manager):
        """Manager should provide token generation interface."""
        token = manager.generate_token(
            channel_name="test_channel",
            uid=12345,
            role=1,
            expire_time=7200
        )
        
        assert token is not None
        assert isinstance(token, str)

    def test_get_channel(self, manager):
        """Getting channel by name should return correct instance."""
        loop = asyncio.get_event_loop()
        channel = loop.run_until_complete(manager.create_channel("fetch_test"))
        
        fetched = manager.get_channel("fetch_test")
        assert fetched is channel
        
        not_found = manager.get_channel("nonexistent")
        assert not_found is None

    @pytest.mark.asyncio
    async def test_close_channel(self, manager):
        """Closing channel should remove from manager."""
        channel = await manager.create_channel("close_test")
        assert "close_test" in manager.channels
        
        await manager.close_channel("close_test")
        
        assert "close_test" not in manager.channels
        assert channel.is_active is False

    @pytest.mark.asyncio
    async def test_close_all_channels(self, manager):
        """Closing all channels should clear manager state."""
        await manager.create_channel("ch1")
        await manager.create_channel("ch2")
        await manager.create_channel("ch3")
        
        assert len(manager.channels) == 3
        
        await manager.close_all()
        
        assert len(manager.channels) == 0

    def test_get_usage_stats(self, manager):
        """Usage stats should reflect current state."""
        loop = asyncio.get_event_loop()
        
        ch1 = loop.run_until_complete(manager.create_channel("stats_ch1"))
        ch2 = loop.run_until_complete(manager.create_channel("stats_ch2"))
        
        # Add participants
        loop.run_until_complete(ch1.join_channel(uid=100, token="t1"))
        loop.run_until_complete(ch1.join_channel(uid=200, token="t2"))
        loop.run_until_complete(ch2.join_channel(uid=300, token="t3"))
        
        stats = manager.get_usage_stats()
        
        assert stats["active_channels"] == 2
        assert stats["total_participants"] == 3
        assert "stats_ch1" in stats["channels"]
        assert stats["channels"]["stats_ch1"]["participants"] == 2


# =============================================================================
# Integration Tests
# =============================================================================

class TestAgoraVoiceIntegration:
    """Tests for voice agent integration with Agora."""

    @pytest.mark.asyncio
    async def test_create_voice_agent_channel(self):
        """Creating voice agent channel should return channel and token."""
        # Clear global instance
        import adapters.agora_voice
        adapters.agora_voice._agora_manager = None
        
        # Patch module-level variables
        with patch.object(adapters.agora_voice, 'AGORA_APP_ID', 'test_app'), \
             patch.object(adapters.agora_voice, 'AGORA_APP_CERTIFICATE', 'test_cert'):
            channel, token = await create_voice_agent_channel("session_abc123")
            
            assert channel is not None
            assert channel.channel_name == "voive_agent_session_abc123"
            assert channel.is_active is True
            assert token is not None
            assert isinstance(token, str)
        
        # Cleanup
        adapters.agora_voice._agora_manager = None

    def test_get_agora_manager_singleton(self):
        """get_agora_manager should return singleton instance."""
        # Clear global instance
        import adapters.agora_voice
        adapters.agora_voice._agora_manager = None
        
        # Patch module-level variables
        with patch.object(adapters.agora_voice, 'AGORA_APP_ID', 'singleton_test'), \
             patch.object(adapters.agora_voice, 'AGORA_APP_CERTIFICATE', 'test_cert'):
            manager1 = get_agora_manager()
            manager2 = get_agora_manager()
            
            assert manager1 is manager2
        
        # Cleanup
        adapters.agora_voice._agora_manager = None

    def test_get_agora_manager_missing_app_id_raises(self):
        """get_agora_manager without APP_ID should raise ValueError."""
        with patch.dict(os.environ, {"AGORA_APP_ID": ""}, clear=True):
            # Clear global instance
            import adapters.agora_voice
            adapters.agora_voice._agora_manager = None
            
            with pytest.raises(ValueError, match="AGORA_APP_ID not configured"):
                get_agora_manager()


# =============================================================================
# Error Handling Tests
# =============================================================================

class TestAgoraErrorHandling:
    """Tests for error conditions and edge cases."""

    @pytest.mark.asyncio
    async def test_channel_with_invalid_name(self):
        """Channel with invalid characters should still initialize (validation later)."""
        config = AgoraConfig(app_id="test", app_certificate="cert")
        channel = AgoraVoiceChannel(config, "invalid channel! @#$")
        
        # Should not crash during initialization
        await channel.initialize()
        assert channel.is_active is True

    @pytest.mark.asyncio
    async def test_join_with_duplicate_uid(self):
        """Joining with duplicate UID should update existing participant."""
        config = AgoraConfig(app_id="test", app_certificate="cert")
        channel = AgoraVoiceChannel(config, "dup_uid_test")
        await channel.initialize()
        
        # First join
        result1 = await channel.join_channel(uid=999, token="token1")
        assert len(channel.participants) == 1
        
        # Second join with same UID
        result2 = await channel.join_channel(uid=999, token="token2")
        assert len(channel.participants) == 1  # Still only one

    @pytest.mark.asyncio
    async def test_leave_nonexistent_user(self):
        """Leaving with nonexistent UID should not crash."""
        config = AgoraConfig(app_id="test", app_certificate="cert")
        channel = AgoraVoiceChannel(config, "leave_test")
        await channel.initialize()
        
        # Leave without joining
        await channel.leave_channel(9999)
        
        # Should not crash

    def test_token_generation_edge_cases(self):
        """Token generation with edge case inputs."""
        # Very long channel name
        long_channel = "a" * 1000
        token = AgoraTokenGenerator.generate_rtc_token(
            app_id="test",
            app_certificate="cert",
            channel_name=long_channel,
            uid=0,
            role=1,
            expire_time=1
        )
        assert token is not None
        
        # Very large UID
        token_large_uid = AgoraTokenGenerator.generate_rtc_token(
            app_id="test",
            app_certificate="cert",
            channel_name="ch",
            uid=2**32 - 1,  # Max 32-bit unsigned
            role=1,
            expire_time=1
        )
        assert token_large_uid is not None


# =============================================================================
# Configuration Tests
# =============================================================================

class TestAgoraConfig:
    """Tests for Agora configuration dataclass."""

    def test_default_config(self):
        """Default configuration should have sensible defaults."""
        config = AgoraConfig(app_id="test", app_certificate="cert")
        
        assert config.region == "GLOBAL"
        assert config.enable_noise_suppression is True
        assert config.enable_3d_audio is False
        assert config.audio_profile == "speech_standard"
        assert config.audio_scenario == "communication"
        assert config.sample_rate == 48000
        assert config.channels == 1

    def test_custom_config(self):
        """Custom configuration should override defaults."""
        config = AgoraConfig(
            app_id="custom",
            app_certificate="custom_cert",
            region="ASIA",
            enable_noise_suppression=False,
            enable_3d_audio=True,
            audio_profile="music_standard_stereo",
            audio_scenario="showroom",
            sample_rate=44100,
            channels=2
        )
        
        assert config.region == "ASIA"
        assert config.enable_noise_suppression is False
        assert config.enable_3d_audio is True
        assert config.audio_profile == "music_standard_stereo"
        assert config.audio_scenario == "showroom"
        assert config.sample_rate == 44100
        assert config.channels == 2
