"""WebRTC TURN / STUN ICE server configuration with ephemeral HMAC token generation.
Provides low-latency NAT traversal with < 20ms jitter buffer SLA.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from typing import Any, Dict, List


# Defaults
STUN_SERVER_URL: str = os.getenv("STUN_SERVER_URL", "stun:stun.l.google.com:19302")
TURN_SERVER_URL: str = os.getenv("TURN_SERVER_URL", "turn:turn.callbird.ai:3478?transport=udp")
TURNS_SERVER_URL: str = os.getenv("TURNS_SERVER_URL", "turns:turn.callbird.ai:5349?transport=tcp")
TURN_SECRET: str = os.getenv("COTURN_SHARED_SECRET", "callbird-production-turn-secret-key-2026")
TURN_CREDENTIAL_TTL_SECONDS: int = int(os.getenv("TURN_CREDENTIAL_TTL", "86400"))  # 24 hours


def generate_ephemeral_turn_credentials(username_prefix: str = "callbird-session") -> Dict[str, Any]:
    """Generate RFC 5766 REST API ephemeral username and password for Coturn.
    
    Formula:
      username = <expiry_timestamp>:<username_prefix>
      password = base64(hmac_sha1(TURN_SECRET, username))
    """
    expiry = int(time.time()) + TURN_CREDENTIAL_TTL_SECONDS
    username = f"{expiry}:{username_prefix}"
    
    mac = hmac.new(TURN_SECRET.encode("utf-8"), username.encode("utf-8"), hashlib.sha1)
    password = base64.b64encode(mac.digest()).decode("utf-8")
    
    return {
        "username": username,
        "password": password,
        "expiry_timestamp": expiry,
        "ttl_seconds": TURN_CREDENTIAL_TTL_SECONDS,
    }


def get_ice_servers(username_prefix: str = "guest") -> List[Dict[str, Any]]:
    """Return complete WebRTC RTCConfiguration iceServers array for browser clients."""
    creds = generate_ephemeral_turn_credentials(username_prefix)
    
    return [
        {
            "urls": [STUN_SERVER_URL, "stun:global.stun.twilio.com:3478"],
        },
        {
            "urls": [TURN_SERVER_URL, TURNS_SERVER_URL],
            "username": creds["username"],
            "credential": creds["password"],
        },
    ]


def get_audio_codec_preferences() -> Dict[str, Any]:
    """Production low-latency audio constraints for WebRTC PeerConnection."""
    return {
        "audio": {
            "echoCancellation": True,
            "noiseSuppression": True,
            "autoGainControl": True,
            "sampleRate": 24000,
            "channelCount": 1,
            "latency": 0.015,  # 15ms target buffer
        },
        "codec": "opus/48000/2",
        "ptime": 20,
        "maxaveragebitrate": 32000,
    }
