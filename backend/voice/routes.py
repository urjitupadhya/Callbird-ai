"""Voice telephony API routes — webhooks, outbound calls, call management, and live monitoring.

Mounts alongside the existing FastAPI gateway to provide:
- POST /api/v1/voice/webhook  — ZIWO SIP webhook receiver
- POST /api/v1/voice/outbound — Outbound call initiation
- GET  /api/v1/voice/calls    — List active/recent calls
- GET  /api/v1/voice/calls/{call_id} — Call details + transcript
- POST /api/v1/voice/calls/{call_id}/end — Force-end a call
- POST /api/v1/voice/calls/{call_id}/transfer — Transfer to human
- GET  /api/v1/voice/stats    — Real-time call center metrics
- WS   /ws/voice/{call_id}    — WebSocket voice stream
- GET  /dashboard             — Live Call Monitoring Dashboard
"""

from __future__ import annotations

import os
import json
import asyncio
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from voice.session import (
    CallDirection,
    CallSession,
    CallSessionManager,
    CallState,
    TranscriptRole,
)
from voice.speech import create_stt_engine, create_tts_engine
from voice.ziwo_adapter import ZIWOAdapter, ZIWOWebhookPayload
from voice.ws_handler import VoiceStreamHandler

logger = logging.getLogger("voice.routes")

# ─── Module-level Singletons ─────────────────────────────────────────────────
session_manager = CallSessionManager()
ziwo_adapter = ZIWOAdapter(session_manager)

# Active WebSocket handlers
active_handlers: Dict[str, VoiceStreamHandler] = {}

# ─── Router ──────────────────────────────────────────────────────────────────
router = APIRouter(prefix="/api/v1/voice", tags=["Voice Telephony"])


# ─── Request Models ──────────────────────────────────────────────────────────

class OutboundCallRequest(BaseModel):
    target_number: str = Field(..., description="Phone number to call (E.164 format)")
    tenant_id: str = Field(default="default")
    customer_id: Optional[str] = None
    campaign_id: Optional[str] = None


class TransferRequest(BaseModel):
    target: str = Field(..., description="Agent extension or phone number")
    mode: str = Field(default="warm", description="warm or cold transfer")


class SimulateCallRequest(BaseModel):
    """Simulate a voice call via text (for testing without real telephony)."""
    caller_text: str = Field(..., description="Simulated caller utterance")
    caller_number: str = Field(default="+966551234567")
    direction: str = Field(default="inbound")


# ─── Webhook Endpoint ────────────────────────────────────────────────────────

@router.post("/webhook")
async def receive_ziwo_webhook(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Receive and process ZIWO SIP webhook events.

    ZIWO sends POST requests here for every call lifecycle event.
    Our adapter dispatches to the appropriate handler, creates/updates
    sessions, and returns action instructions to ZIWO.
    """
    try:
        webhook = ZIWOWebhookPayload.from_dict(payload)
        result = ziwo_adapter.process_webhook(webhook)
        logger.info(f"Webhook processed: {webhook.event_type.value} → {result.get('action')}")
        return result
    except Exception as e:
        logger.error(f"Webhook processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ─── Call Management Endpoints ────────────────────────────────────────────────

@router.post("/outbound")
async def initiate_outbound_call(req: OutboundCallRequest) -> Dict[str, Any]:
    """Initiate an outbound call via ZIWO SIP trunk."""
    return await ziwo_adapter.initiate_outbound_call(
        target_number=req.target_number,
        tenant_id=req.tenant_id,
        customer_id=req.customer_id,
        campaign_id=req.campaign_id,
    )


@router.get("/calls")
def list_calls(
    state: Optional[str] = None,
    direction: Optional[str] = None,
    limit: int = 50,
) -> Dict[str, Any]:
    """List active and recently completed calls."""
    active = list(session_manager.active.values())
    completed = session_manager.completed[-limit:]

    if state:
        active = [c for c in active if c.state.value == state]
        completed = [c for c in completed if c.state.value == state]

    if direction:
        active = [c for c in active if c.direction.value == direction]
        completed = [c for c in completed if c.direction.value == direction]

    return {
        "active_calls": [c.to_dict() for c in active],
        "recent_completed": [c.to_dict() for c in reversed(completed[:limit])],
        "stats": session_manager.stats,
    }


@router.get("/calls/{call_id}")
def get_call_details(call_id: str) -> Dict[str, Any]:
    """Get detailed call information including full transcript."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")

    result = session.to_dict()

    # Add handler metrics if call is active
    handler = active_handlers.get(call_id)
    if handler:
        result["live_metrics"] = handler.metrics

    return result


@router.post("/calls/{call_id}/end")
async def force_end_call(call_id: str) -> Dict[str, Any]:
    """Force-end an active call (operator action)."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")

    if session.state in (CallState.COMPLETED, CallState.FAILED):
        return {"status": "already_ended", "call_id": call_id}

    # Stop the WebSocket handler
    handler = active_handlers.pop(call_id, None)
    if handler:
        handler._active = False

    session_manager.end_session(call_id, success=True, post_call_data={
        "ended_reason": "operator_force_end",
    })

    return {"status": "call_ended", "call_id": call_id}


@router.post("/calls/{call_id}/transfer")
async def transfer_call(call_id: str, req: TransferRequest) -> Dict[str, Any]:
    """Transfer active call to a human agent or external number."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")

    if not session.ziwo_channel_id:
        return {"status": "no_channel", "call_id": call_id}

    result = await ziwo_adapter.transfer_call(
        channel_id=session.ziwo_channel_id,
        target=req.target,
        mode=req.mode,
    )

    session.hold()
    session.add_transcript_segment(
        role=TranscriptRole.SYSTEM,
        text=f"[Call transferred to {req.target} ({req.mode} transfer)]",
    )

    return result


@router.get("/stats")
def get_call_stats() -> Dict[str, Any]:
    """Real-time call center statistics and performance metrics."""
    stats = session_manager.stats

    # Add voice handler metrics
    handler_metrics = []
    for call_id, handler in active_handlers.items():
        handler_metrics.append(handler.metrics)

    stats["active_handler_metrics"] = handler_metrics
    stats["total_handlers"] = len(active_handlers)

    return stats


# ─── Simulated Voice Call (Text-mode testing) ─────────────────────────────────

@router.post("/simulate")
async def simulate_voice_call(req: SimulateCallRequest) -> Dict[str, Any]:
    """Simulate a complete voice call turn using text input.

    This endpoint lets you test the entire voice pipeline
    (session creation → STT mock → agent processing → TTS mock)
    without needing actual phone hardware or ZIWO integration.
    """
    # Retrieve active studio voice
    active_voice_id = "rachel"
    try:
        from api.app import active_studio_config
        active_voice_id = active_studio_config.get("active_voice", {}).get("id", "rachel")
    except Exception:
        pass

    # Create session
    direction = CallDirection.INBOUND if req.direction == "inbound" else CallDirection.OUTBOUND
    session = session_manager.create_session(
        direction=direction,
        caller_number=req.caller_number,
        callee_number="+966500000000",
        voice_id=active_voice_id,
    )
    session.connect()

    # Create handler with mock engines
    handler = VoiceStreamHandler(
        session=session,
        session_manager=session_manager,
    )

    # Run agent turn directly (bypassing WebSocket audio)
    await handler._process_agent_turn(req.caller_text)

    # Collect response
    responses = []
    while not handler._response_queue.empty():
        item = await handler._response_queue.get()
        if item["type"] == "audio":
            responses.append({
                "type": "agent_reply",
                "text": item.get("text", ""),
                "duration_ms": item.get("duration_ms", 0),
            })
        elif item["type"] == "end_call":
            responses.append({"type": "end_call", "reason": item.get("reason")})

    # End session
    session_manager.end_session(session.call_id, success=True)

    return {
        "call_id": session.call_id,
        "caller_input": req.caller_text,
        "responses": responses,
        "transcript": [s.to_dict() for s in session.transcript],
        "duration_seconds": session.duration_seconds,
        "metrics": handler.metrics,
    }


# ─── WebSocket Voice Stream ──────────────────────────────────────────────────

voice_ws_router = APIRouter()


@voice_ws_router.websocket("/ws/voice/{call_id}")
async def voice_websocket(websocket: WebSocket, call_id: str):
    """Bidirectional voice WebSocket for real-time audio streaming.

    Protocol:
    - Client sends: raw PCM 16kHz 16-bit mono audio bytes
    - Server sends: PCM audio (TTS response) OR JSON text (control messages)
    - Control messages include: interim_transcript, call_ending
    """
    await websocket.accept()

    session = session_manager.get_session(call_id)
    if not session:
        if call_id == "live-mic":
            active_voice_id = websocket.query_params.get("voice_id")
            if not active_voice_id:
                try:
                    from api.app import active_studio_config
                    active_voice_id = active_studio_config.get("active_voice", {}).get("id", "rachel")
                except Exception:
                    active_voice_id = "rachel"
            session = session_manager.create_session(
                direction=CallDirection.INBOUND,
                caller_number="+1-BROWSER-MIC",
                callee_number="+966500000000",
                voice_id=active_voice_id,
            )
            session.connect()
        else:
            await websocket.send_text(json.dumps({
                "error": "session_not_found",
                "call_id": call_id,
            }))
            await websocket.close()
            return

    # Create handler for this connection
    handler = VoiceStreamHandler(
        session=session,
        session_manager=session_manager,
    )
    active_handlers[call_id] = handler

    try:
        await handler.handle_connection(websocket)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: call_id={call_id}")
    finally:
        active_handlers.pop(call_id, None)
        try:
            await websocket.close()
        except Exception:
            pass


# ─── Live Call Dashboard ──────────────────────────────────────────────────────

dashboard_router = APIRouter()


@dashboard_router.get("/dashboard", response_class=HTMLResponse)
def get_live_dashboard() -> str:
    """Live Call Monitoring Dashboard — real-time call center overview."""
    return _DASHBOARD_HTML


# ─── Dashboard HTML ──────────────────────────────────────────────────────────

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Call Center | Callbird</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-void: #060b13;
            --bg-primary: #0a1322;
            --bg-secondary: #0f1c30;
            --bg-card: #14233c;
            --bg-card-hover: #1a2d4c;
            --bg-inset: #08101c;
            --text-primary: #f0fdf4;
            --text-secondary: #a7f3d0;
            --text-muted: #7ca392;
            --accent-cyan: #10b981;
            --accent-emerald: #10b981;
            --accent-mint: #34d399;
            --accent-violet: #059669;
            --accent-rose: #f43f5e;
            --accent-amber: #f59e0b;
            --accent-blue: #38bdf8;
            --accent-teal: #14b8a6;
            --border-subtle: rgba(52, 211, 153, 0.14);
            --border-active: rgba(16, 185, 129, 0.45);
            --glow-cyan: 0 0 20px rgba(16, 185, 129, 0.22);
            --glow-emerald: 0 0 20px rgba(52, 211, 153, 0.25);
            --glow-rose: 0 0 20px rgba(244, 63, 94, 0.15);
            --font: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        [data-theme="light"] {
            --bg-void: #f2fbf6;
            --bg-primary: #ffffff;
            --bg-secondary: #eaf6ef;
            --bg-card: #ffffff;
            --bg-card-hover: #f0faf4;
            --bg-inset: #e5f5ec;
            --text-primary: #064e3b;
            --text-secondary: #047857;
            --text-muted: #4b6357;
            --accent-cyan: #059669;
            --accent-emerald: #10b981;
            --accent-mint: #059669;
            --accent-violet: #047857;
            --accent-rose: #e11d48;
            --accent-amber: #d97706;
            --accent-blue: #0284c7;
            --accent-teal: #0d9488;
            --border-subtle: #d1fae5;
            --border-active: #10b981;
            --glow-cyan: 0 2px 12px rgba(16, 185, 129, 0.15);
            --glow-emerald: 0 2px 12px rgba(16, 185, 129, 0.15);
            --glow-rose: 0 2px 12px rgba(225, 29, 72, 0.15);
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            background: var(--bg-void);
            color: var(--text-primary);
            font-family: var(--font);
            line-height: 1.5;
            overflow-x: hidden;
        }

        /* Ambient background */
        body::before {
            content: '';
            position: fixed;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(ellipse at 30% 20%, rgba(6, 182, 212, 0.04) 0%, transparent 50%),
                        radial-gradient(ellipse at 70% 80%, rgba(139, 92, 246, 0.03) 0%, transparent 50%);
            pointer-events: none;
            z-index: 0;
        }

        .app-container {
            position: relative;
            z-index: 1;
            max-width: 1440px;
            margin: 0 auto;
            padding: 24px;
        }

        /* Header */
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px 0;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 28px;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .brand-icon {
            width: 44px;
            height: 44px;
            background: linear-gradient(135deg, #10b981, #059669);
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.4rem;
            box-shadow: 0 4px 16px rgba(16, 185, 129, 0.3);
        }

        .brand-text h1 {
            font-size: 1.3rem;
            font-weight: 700;
            letter-spacing: -0.02em;
        }

        .brand-text span {
            font-size: 0.72rem;
            color: var(--text-muted);
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        .header-actions {
            display: flex;
            gap: 10px;
            align-items: center;
        }

        .live-badge {
            display: flex;
            align-items: center;
            gap: 6px;
            background: rgba(16, 185, 129, 0.1);
            color: var(--accent-emerald);
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.2);
        }

        .live-dot {
            width: 8px;
            height: 8px;
            background: var(--accent-emerald);
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(0.8); }
        }

        .btn {
            cursor: pointer;
            padding: 8px 16px;
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.8rem;
            border: 1px solid var(--border-subtle);
            background: var(--bg-card);
            color: var(--text-primary);
            transition: all 0.2s ease;
            font-family: var(--font);
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }

        .btn:hover { background: var(--bg-card-hover); border-color: var(--border-active); }
        .btn-primary { 
            background: linear-gradient(135deg, #10b981, #047857); 
            border-color: #10b981; 
            color: #ffffff; 
            box-shadow: 0 2px 10px rgba(16, 185, 129, 0.3);
        }
        .btn-primary:hover { filter: brightness(1.12); box-shadow: 0 4px 16px rgba(16, 185, 129, 0.45); }
        .btn-danger { color: var(--accent-rose); border-color: rgba(244, 63, 94, 0.3); }
        .btn-danger:hover { background: rgba(244, 63, 94, 0.15); }

        /* Stats Grid */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 16px;
            margin-bottom: 28px;
        }

        .stat-card {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            padding: 20px;
            position: relative;
            overflow: hidden;
            transition: all 0.3s ease;
        }

        .stat-card:hover {
            border-color: var(--border-active);
            transform: translateY(-2px);
            box-shadow: var(--glow-cyan);
        }

        .stat-card::after {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
        }

        .stat-card.cyan::after { background: linear-gradient(90deg, var(--accent-cyan), transparent); }
        .stat-card.emerald::after { background: linear-gradient(90deg, var(--accent-emerald), transparent); }
        .stat-card.violet::after { background: linear-gradient(90deg, var(--accent-violet), transparent); }
        .stat-card.amber::after { background: linear-gradient(90deg, var(--accent-amber), transparent); }
        .stat-card.rose::after { background: linear-gradient(90deg, var(--accent-rose), transparent); }

        .stat-label {
            font-size: 0.72rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 600;
            margin-bottom: 8px;
        }

        .stat-value {
            font-size: 2rem;
            font-weight: 800;
            line-height: 1;
            margin-bottom: 4px;
        }

        .stat-value.cyan { color: var(--accent-cyan); }
        .stat-value.emerald { color: var(--accent-emerald); }
        .stat-value.violet { color: var(--accent-violet); }
        .stat-value.amber { color: var(--accent-amber); }
        .stat-value.rose { color: var(--accent-rose); }

        .stat-sub {
            font-size: 0.72rem;
            color: var(--text-secondary);
        }

        /* Main Grid */
        .main-grid {
            display: grid;
            grid-template-columns: 1fr 400px;
            gap: 20px;
        }

        .panel {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            overflow: hidden;
        }

        .panel-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 16px 20px;
            border-bottom: 1px solid var(--border-subtle);
            background: rgba(0, 0, 0, 0.2);
        }

        .panel-title {
            font-size: 0.9rem;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .panel-body {
            padding: 16px 20px;
            max-height: 600px;
            overflow-y: auto;
        }

        .panel-body::-webkit-scrollbar { width: 4px; }
        .panel-body::-webkit-scrollbar-track { background: transparent; }
        .panel-body::-webkit-scrollbar-thumb { background: var(--border-subtle); border-radius: 4px; }

        /* Call Card */
        .call-card {
            background: var(--bg-inset);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 16px;
            margin-bottom: 12px;
            transition: all 0.2s ease;
            cursor: pointer;
        }

        .call-card:hover {
            border-color: var(--border-active);
            background: rgba(6, 182, 212, 0.04);
        }

        .call-card.active { border-left: 3px solid var(--accent-emerald); }
        .call-card.completed { border-left: 3px solid var(--text-muted); opacity: 0.7; }
        .call-card.failed { border-left: 3px solid var(--accent-rose); }

        .call-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }

        .call-id {
            font-weight: 700;
            font-size: 0.85rem;
            color: var(--accent-cyan);
            font-family: 'SF Mono', 'Fira Code', monospace;
        }

        .call-state {
            font-size: 0.7rem;
            font-weight: 600;
            padding: 3px 10px;
            border-radius: 12px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .call-state.connected {
            background: rgba(16, 185, 129, 0.15);
            color: var(--accent-emerald);
        }

        .call-state.ringing {
            background: rgba(245, 158, 11, 0.15);
            color: var(--accent-amber);
            animation: pulse 1.5s infinite;
        }

        .call-state.completed {
            background: rgba(100, 116, 139, 0.15);
            color: var(--text-muted);
        }

        .call-state.failed {
            background: rgba(244, 63, 94, 0.15);
            color: var(--accent-rose);
        }

        .call-meta {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
            font-size: 0.78rem;
            color: var(--text-secondary);
        }

        .call-meta strong { color: var(--text-primary); }

        .call-actions {
            display: flex;
            gap: 8px;
            margin-top: 12px;
        }

        .call-actions .btn { font-size: 0.72rem; padding: 5px 12px; }

        /* Transcript Panel */
        .transcript-container {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }

        .transcript-segment {
            display: flex;
            gap: 10px;
            font-size: 0.82rem;
        }

        .transcript-segment .avatar {
            width: 28px;
            height: 28px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            font-size: 0.7rem;
        }

        .transcript-segment.caller .avatar {
            background: rgba(139, 92, 246, 0.2);
            color: var(--accent-violet);
        }

        .transcript-segment.agent .avatar {
            background: rgba(6, 182, 212, 0.2);
            color: var(--accent-cyan);
        }

        .transcript-segment.system .avatar {
            background: rgba(245, 158, 11, 0.2);
            color: var(--accent-amber);
        }

        .transcript-bubble {
            flex: 1;
            background: rgba(0, 0, 0, 0.2);
            padding: 10px 14px;
            border-radius: 10px;
            line-height: 1.5;
        }

        .transcript-segment.agent .transcript-bubble {
            background: rgba(6, 182, 212, 0.06);
            border: 1px solid rgba(6, 182, 212, 0.1);
        }

        .transcript-time {
            font-size: 0.65rem;
            color: var(--text-muted);
            margin-top: 4px;
        }

        /* Simulate Panel */
        .simulate-input {
            width: 100%;
            background: var(--bg-inset);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 12px 14px;
            color: var(--text-primary);
            font-size: 0.85rem;
            font-family: var(--font);
            resize: none;
            transition: border-color 0.2s;
        }

        .simulate-input:focus {
            outline: none;
            border-color: var(--accent-cyan);
        }

        .simulate-result {
            margin-top: 14px;
            background: var(--bg-inset);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 14px;
            font-family: 'SF Mono', 'Fira Code', monospace;
            font-size: 0.78rem;
            white-space: pre-wrap;
            max-height: 300px;
            overflow-y: auto;
            display: none;
        }

        /* Waveform animation */
        .waveform {
            display: flex;
            align-items: center;
            gap: 2px;
            height: 20px;
        }

        .waveform-bar {
            width: 3px;
            background: var(--accent-cyan);
            border-radius: 2px;
            animation: wave 1.2s ease-in-out infinite;
        }

        .waveform-bar:nth-child(1) { animation-delay: 0s; height: 60%; }
        .waveform-bar:nth-child(2) { animation-delay: 0.1s; height: 100%; }
        .waveform-bar:nth-child(3) { animation-delay: 0.2s; height: 40%; }
        .waveform-bar:nth-child(4) { animation-delay: 0.3s; height: 80%; }
        .waveform-bar:nth-child(5) { animation-delay: 0.4s; height: 50%; }

        @keyframes wave {
            0%, 100% { transform: scaleY(0.5); }
            50% { transform: scaleY(1); }
        }

        .empty-state {
            text-align: center;
            padding: 48px 20px;
            color: var(--text-muted);
        }

        .empty-state-icon {
            font-size: 2.5rem;
            margin-bottom: 12px;
            opacity: 0.5;
        }

        .empty-state p {
            font-size: 0.85rem;
            max-width: 280px;
            margin: 0 auto;
            line-height: 1.6;
        }

        /* Responsive */
        @media (max-width: 1200px) {
            .stats-grid { grid-template-columns: repeat(3, 1fr); }
            .main-grid { grid-template-columns: 1fr; }
        }

        @media (max-width: 768px) {
            .stats-grid { grid-template-columns: repeat(2, 1fr); }
            .header { flex-direction: column; align-items: flex-start; gap: 12px; }
            .header-actions { flex-wrap: wrap; width: 100%; }
            .app-container { padding: 14px; }
            .btn { min-height: 44px; }
        }

        @media (max-width: 520px) {
            .stats-grid { grid-template-columns: 1fr; }
            .stat-card { padding: 16px; }
            .brand-text h1 { font-size: 1.1rem; }
            .header-actions .btn { flex: 1 1 auto; justify-content: center; }
        }
    </style>
</head>
<body>
    <div class="app-container">
        <!-- Header -->
        <header class="header">
            <div class="brand">
                <div class="brand-icon">🐦</div>
                <div class="brand-text">
                    <h1>Call Center</h1>
                    <span>Callbird · Demo workspace</span>
                </div>
            </div>
            <div class="header-actions">
                <div class="live-badge" style="background: rgba(245, 158, 11, 0.12); color: #f59e0b; border-color: rgba(245, 158, 11, 0.3);">
                    <div class="live-dot" style="background: #f59e0b;"></div>
                    DEMO
                </div>
                <button class="btn" id="theme-btn" onclick="toggleTheme()">🌙 Switch to dark</button>
                <button class="btn" onclick="refreshDashboard()">⟳ Refresh</button>
                <button class="btn btn-primary" onclick="showSimulate()">+ Simulate Call</button>
                <a href="/studio" class="btn">🎛 Agent Studio</a>
                <a href="/operator" class="btn">🛡️ Governance</a>
            </div>
        </header>

        <div role="status" style="margin: -12px 0 24px; padding: 10px 16px; border: 1px solid rgba(245, 158, 11, 0.3); background: rgba(245, 158, 11, 0.08); border-radius: 8px; color: #fbbf24; font-size: 0.8rem; text-align: center;">
            Demo environment — sample data, no live calls. Simulations here do not place a real call.
        </div>

        <!-- Stats Grid -->
        <div class="stats-grid" id="stats-grid">
            <div class="stat-card cyan">
                <div class="stat-label">Active Calls</div>
                <div class="stat-value cyan" id="stat-active">0</div>
                <div class="stat-sub">Currently connected</div>
            </div>
            <div class="stat-card emerald">
                <div class="stat-label">Inbound</div>
                <div class="stat-value emerald" id="stat-inbound">0</div>
                <div class="stat-sub">Active inbound calls</div>
            </div>
            <div class="stat-card violet">
                <div class="stat-label">Outbound</div>
                <div class="stat-value violet" id="stat-outbound">0</div>
                <div class="stat-sub">Active outbound calls</div>
            </div>
            <div class="stat-card amber">
                <div class="stat-label">Avg Duration</div>
                <div class="stat-value amber" id="stat-avg-duration">0s</div>
                <div class="stat-sub">Average call length</div>
            </div>
            <div class="stat-card rose">
                <div class="stat-label">Total Completed</div>
                <div class="stat-value rose" id="stat-completed">0</div>
                <div class="stat-sub">Calls resolved today</div>
            </div>
        </div>

        <!-- Main Content -->
        <div class="main-grid">
            <!-- Active Calls Panel -->
            <div class="panel">
                <div class="panel-header">
                    <div class="panel-title">
                        <div class="waveform">
                            <div class="waveform-bar"></div>
                            <div class="waveform-bar"></div>
                            <div class="waveform-bar"></div>
                            <div class="waveform-bar"></div>
                            <div class="waveform-bar"></div>
                        </div>
                        Active & Recent Calls
                    </div>
                    <span style="font-size: 0.72rem; color: var(--text-muted);" id="call-count">0 calls</span>
                </div>
                <div class="panel-body" id="calls-container">
                    <div class="empty-state">
                        <div class="empty-state-icon">📞</div>
                        <p>No active calls. Use "Simulate Call" to test the voice pipeline or connect ZIWO webhooks for live calls.</p>
                    </div>
                </div>
            </div>

            <!-- Right Sidebar -->
            <div style="display: flex; flex-direction: column; gap: 20px;">
                <!-- Simulate Call -->
                <div class="panel" id="simulate-panel">
                    <div class="panel-header">
                        <div class="panel-title">🎙️ Simulate Voice Call</div>
                    </div>
                    <div class="panel-body">
                        <p style="font-size: 0.78rem; color: var(--text-secondary); margin-bottom: 12px;">
                            Test the voice AI pipeline with text input. Simulates STT → Agent → TTS flow.
                        </p>
                        <textarea class="simulate-input" id="sim-input" rows="3" placeholder="Type what the caller says, e.g.: I want to reschedule my appointment to Friday"></textarea>
                        <div style="display: flex; gap: 8px; margin-top: 10px;">
                            <button class="btn btn-primary" onclick="simulateCall()" style="flex: 1;">▶ Run Simulation</button>
                        </div>
                        <div class="simulate-result" id="sim-result"></div>
                    </div>
                </div>

                <!-- Live Transcript -->
                <div class="panel" id="transcripts">
                    <div class="panel-header">
                        <div class="panel-title">💬 Live Transcript</div>
                        <span style="font-size: 0.72rem; color: var(--text-muted);" id="transcript-call-id">Select a call</span>
                    </div>
                    <div class="panel-body" id="transcript-container">
                        <div class="empty-state">
                            <div class="empty-state-icon">💬</div>
                            <p>Click on an active call to view its live transcript.</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let selectedCallId = null;

        async function refreshDashboard() {
            try {
                // Fetch stats
                const statsRes = await fetch('/api/v1/voice/stats');
                const stats = await statsRes.json();
                document.getElementById('stat-active').textContent = stats.active_calls || 0;
                document.getElementById('stat-inbound').textContent = stats.inbound_active || 0;
                document.getElementById('stat-outbound').textContent = stats.outbound_active || 0;
                document.getElementById('stat-avg-duration').textContent = (stats.avg_call_duration_seconds || 0) + 's';
                document.getElementById('stat-completed').textContent = stats.total_completed || 0;

                // Fetch calls
                const callsRes = await fetch('/api/v1/voice/calls');
                const data = await callsRes.json();
                const container = document.getElementById('calls-container');
                const allCalls = [...(data.active_calls || []), ...(data.recent_completed || [])];

                document.getElementById('call-count').textContent = `${allCalls.length} calls`;

                if (allCalls.length === 0) {
                    container.innerHTML = `
                        <div class="empty-state">
                            <div class="empty-state-icon">📞</div>
                            <p>No active calls. Use "Simulate Call" to test the voice pipeline.</p>
                        </div>`;
                    return;
                }

                container.innerHTML = allCalls.map(call => {
                    const stateClass = ['connected', 'recording'].includes(call.state) ? 'active' :
                                       call.state === 'completed' ? 'completed' :
                                       call.state === 'failed' ? 'failed' : 'active';
                    const duration = call.duration_seconds ? Math.round(call.duration_seconds) + 's' : '—';

                    return `
                        <div class="call-card ${stateClass}" onclick="selectCall('${call.call_id}')">
                            <div class="call-header">
                                <span class="call-id">${call.call_id}</span>
                                <span class="call-state ${call.state}">${call.state}</span>
                            </div>
                            <div class="call-meta">
                                <span>📱 <strong>${call.caller_number || '—'}</strong></span>
                                <span>⏱ <strong>${duration}</strong></span>
                                <span>📋 <strong>${call.direction}</strong></span>
                                <span>🎙 <strong>${(call.transcript_segments || []).length} segments</strong></span>
                            </div>
                            ${stateClass === 'active' ? `
                                <div class="call-actions">
                                    <button class="btn btn-danger" onclick="event.stopPropagation(); endCall('${call.call_id}')">⏹ End Call</button>
                                    <button class="btn" onclick="event.stopPropagation(); transferCall('${call.call_id}')">↗ Transfer</button>
                                </div>
                            ` : ''}
                        </div>
                    `;
                }).join('');

                // Refresh selected call transcript
                if (selectedCallId) {
                    await loadTranscript(selectedCallId);
                }

            } catch (err) {
                console.error('Dashboard refresh error:', err);
            }
        }

        async function selectCall(callId) {
            selectedCallId = callId;
            document.getElementById('transcript-call-id').textContent = callId;
            await loadTranscript(callId);
        }

        async function loadTranscript(callId) {
            try {
                const res = await fetch(`/api/v1/voice/calls/${callId}`);
                const data = await res.json();
                const container = document.getElementById('transcript-container');

                const segments = data.transcript_segments || [];
                if (segments.length === 0) {
                    container.innerHTML = '<div class="empty-state"><p>No transcript segments yet.</p></div>';
                    return;
                }

                container.innerHTML = segments.map(seg => {
                    const roleClass = seg.role;
                    const avatar = seg.role === 'caller' ? '👤' : seg.role === 'agent' ? '🤖' : '⚙️';
                    const mins = Math.floor(seg.timestamp_ms / 60000);
                    const secs = Math.floor((seg.timestamp_ms % 60000) / 1000);

                    return `
                        <div class="transcript-segment ${roleClass}">
                            <div class="avatar">${avatar}</div>
                            <div>
                                <div class="transcript-bubble">${seg.text}</div>
                                <div class="transcript-time">${mins}:${String(secs).padStart(2, '0')} · ${(seg.confidence * 100).toFixed(0)}% confidence</div>
                            </div>
                        </div>
                    `;
                }).join('');

                container.scrollTop = container.scrollHeight;
            } catch (err) {
                console.error('Transcript load error:', err);
            }
        }

        async function simulateCall() {
            const input = document.getElementById('sim-input').value.trim();
            if (!input) return;

            const resultDiv = document.getElementById('sim-result');
            resultDiv.style.display = 'block';
            resultDiv.textContent = '🎙 Running voice simulation...';

            try {
                const res = await fetch('/api/v1/voice/simulate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ caller_text: input }),
                });
                const data = await res.json();

                let output = `✅ Call ID: ${data.call_id}\\n`;
                output += `📱 Caller: "${data.caller_input}"\\n\\n`;
                output += `--- Agent Responses ---\\n`;
                (data.responses || []).forEach(r => {
                    if (r.type === 'agent_reply') {
                        output += `🤖 ${r.text}\\n`;
                        output += `   Duration: ${r.duration_ms}ms\\n\\n`;
                    } else if (r.type === 'end_call') {
                        output += `📴 Call ended: ${r.reason}\\n`;
                    }
                });
                output += `\\n--- Metrics ---\\n`;
                output += `Duration: ${data.duration_seconds}s\\n`;
                output += `Turns: ${data.metrics?.turn_count || 0}\\n`;
                output += `Transcript segments: ${(data.transcript || []).length}`;

                resultDiv.textContent = output;
                document.getElementById('sim-input').value = '';
                refreshDashboard();
            } catch (err) {
                resultDiv.textContent = '❌ Error: ' + err;
            }
        }

        async function endCall(callId) {
            if (!confirm(`End call ${callId}?`)) return;
            try {
                await fetch(`/api/v1/voice/calls/${callId}/end`, { method: 'POST' });
                refreshDashboard();
            } catch (err) {
                alert('Error: ' + err);
            }
        }

        async function transferCall(callId) {
            const target = prompt('Transfer to (agent extension or number):');
            if (!target) return;
            try {
                await fetch(`/api/v1/voice/calls/${callId}/transfer`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ target: target, mode: 'warm' }),
                });
                refreshDashboard();
            } catch (err) {
                alert('Error: ' + err);
            }
        }

        function showSimulate() {
            document.getElementById('sim-input').focus();
        }

        // Theme Toggle
        function toggleTheme() {
            const current = document.documentElement.getAttribute('data-theme') || 'dark';
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            localStorage.setItem('callbird_theme', next);
            updateThemeBtn(next);
        }

        function updateThemeBtn(theme) {
            const btn = document.getElementById('theme-btn');
            if (btn) btn.textContent = theme === 'light' ? '🌙 Switch to dark' : '🌿 Switch to light';
        }

        const savedTheme = localStorage.getItem('callbird_theme') || 'dark';
        document.documentElement.setAttribute('data-theme', savedTheme);
        updateThemeBtn(savedTheme);

        // Auto-refresh every 3 seconds
        setInterval(refreshDashboard, 3000);
        refreshDashboard();
    </script>
</body>
</html>"""
