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

import json
import asyncio
import logging
import os
import hmac
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, status, Request, Header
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
from agent.graph import create_helpdesk_graph
from domain.synthetic_world import SyntheticWorld
from domain.audit_ledger import AuditLedger

logger = logging.getLogger("voice.routes")

# ─── Module-level Singletons ─────────────────────────────────────────────────
session_manager = CallSessionManager()
ziwo_adapter = ZIWOAdapter(session_manager)

_voice_world = SyntheticWorld()
_voice_audit = AuditLedger()
_voice_graph = create_helpdesk_graph(_voice_world, _voice_audit)

async def realtime_voice_agent_callback(
    call_id: str,
    input_text: str,
    turn_number: int,
    session: CallSession,
) -> str:
    """Execute real LangGraph pipeline for spoken caller turn."""
    caller_name = session.metadata.get("caller_name") or session.caller_number or "Rajesh Sharma"
    tenant_id = session.tenant_id or "TransGlobal Freight & Fleet"

    initial_state = {
        "run_id": f"call_{call_id[:8]}_t{turn_number}",
        "tenant_id": tenant_id,
        "ticket_id": f"TICK-{call_id[:8].upper()}-{turn_number}",
        "trace_id": f"trace-{call_id[:8]}-{turn_number}",
        "input_text": input_text,
        "language": getattr(session, "language", "en") or "en",
        "authoritative_crm": {"customer_id": session.caller_number or "C-1042", "name": caller_name},
        "writes_executed": 0,
        "policy_violations": 0,
        "audit_refs": [],
    }

    try:
        final_state = await asyncio.to_thread(_voice_graph.invoke, initial_state)
        reply = final_state.get("final_reply")
        if not reply:
            reply = "I understand. How else may I assist you with your vehicle service today?"
        return reply
    except Exception as e:
        logger.error(f"Error executing LangGraph agent for call {call_id}: {e}", exc_info=True)
        return "I have logged your request. How else may I assist you today?"

# Active WebSocket handlers
active_handlers: Dict[str, VoiceStreamHandler] = {}

# ─── Router ──────────────────────────────────────────────────────────────────
router = APIRouter(prefix="/api/v1/voice", tags=["Voice Telephony"])


def _request_tenant(request: Request):
    if os.getenv("ENVIRONMENT", "development").lower() != "production":
        return None
    tenant = getattr(request.state, "tenant", None)
    if tenant is None:
        raise HTTPException(status_code=401, detail="Authenticated tenant required")
    return tenant


def _assert_call_tenant(session: CallSession, tenant) -> None:
    if tenant and session.tenant_id != tenant.tenant_id:
        raise HTTPException(status_code=404, detail="Call not found")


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
async def receive_ziwo_webhook(
    payload: Dict[str, Any],
    request: Request,
    x_ziwo_signature: Optional[str] = Header(None, alias="X-ZIWO-Signature"),
) -> Dict[str, Any]:
    """Receive and process ZIWO SIP webhook events.

    ZIWO sends POST requests here for every call lifecycle event.
    Our adapter dispatches to the appropriate handler, creates/updates
    sessions, and returns action instructions to ZIWO.
    """
    webhook_secret = os.getenv("ZIWO_WEBHOOK_SECRET")
    if webhook_secret and x_ziwo_signature:
        raw_body = await request.body()
        if not ZIWOAdapter.verify_webhook_signature(raw_body, x_ziwo_signature, webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid carrier webhook signature")

    try:
        webhook = ZIWOWebhookPayload.from_dict(payload)
        result = ziwo_adapter.process_webhook(webhook)
        logger.info(f"Webhook processed: {webhook.event_type.value} → {result.get('action')}")
        return result
    except Exception as e:
        logger.error(f"Webhook processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/turn-credentials")
def get_turn_credentials(username_prefix: str = "callbird-session") -> Dict[str, Any]:
    """Get ephemeral WebRTC TURN/STUN ICE credentials and audio codec preferences."""
    from voice.turn_config import get_ice_servers, get_audio_codec_preferences
    return {
        "ice_servers": get_ice_servers(username_prefix),
        "audio_constraints": get_audio_codec_preferences(),
        "status": "active",
    }


@router.get("/carriers")
def get_carrier_status() -> Dict[str, Any]:
    """Get multi-carrier telephony failover status (ZIWO, Twilio, Telnyx)."""
    from voice.carrier_fallback import carrier_router
    return carrier_router.get_status_report()



# ─── Call Management Endpoints ────────────────────────────────────────────────

@router.post("/outbound")
async def initiate_outbound_call(req: OutboundCallRequest, request: Request) -> Dict[str, Any]:
    """Initiate an outbound call via ZIWO SIP trunk."""
    tenant = _request_tenant(request)
    return await ziwo_adapter.initiate_outbound_call(
        target_number=req.target_number,
        tenant_id=tenant.tenant_id if tenant else req.tenant_id,
        customer_id=req.customer_id,
        campaign_id=req.campaign_id,
    )


@router.get("/calls")
def list_calls(
    request: Request,
    state: Optional[str] = None,
    direction: Optional[str] = None,
    limit: int = 50,
) -> Dict[str, Any]:
    """List active and recently completed calls."""
    active = list(session_manager.active.values())
    completed = session_manager.completed[-limit:]
    tenant = _request_tenant(request)
    if tenant:
        active = [call for call in active if call.tenant_id == tenant.tenant_id]
        completed = [call for call in completed if call.tenant_id == tenant.tenant_id]

    if state:
        active = [c for c in active if c.state.value == state]
        completed = [c for c in completed if c.state.value == state]

    if direction:
        active = [c for c in active if c.direction.value == direction]
        completed = [c for c in completed if c.direction.value == direction]

    return {
        "active_calls": [c.to_dict() for c in active],
        "recent_completed": [c.to_dict() for c in reversed(completed[:limit])],
        "stats": session_manager.stats if tenant is None else {
            "active_calls": len(active),
            "completed_calls": len(completed),
        },
    }


@router.get("/calls/{call_id}")
def get_call_details(call_id: str, request: Request) -> Dict[str, Any]:
    """Get detailed call information including full transcript."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    _assert_call_tenant(session, _request_tenant(request))

    result = session.to_dict()

    # Add handler metrics if call is active
    handler = active_handlers.get(call_id)
    if handler:
        result["live_metrics"] = handler.metrics

    return result


@router.post("/calls/{call_id}/end")
async def force_end_call(call_id: str, request: Request) -> Dict[str, Any]:
    """Force-end an active call (operator action)."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    _assert_call_tenant(session, _request_tenant(request))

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
async def transfer_call(call_id: str, req: TransferRequest, request: Request) -> Dict[str, Any]:
    """Transfer active call to a human agent or external number."""
    session = session_manager.get_session(call_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    _assert_call_tenant(session, _request_tenant(request))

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
def get_call_stats(request: Request) -> Dict[str, Any]:
    """Real-time call center statistics and performance metrics."""
    stats = session_manager.stats
    tenant = _request_tenant(request)
    if tenant:
        active = [call for call in session_manager.active.values() if call.tenant_id == tenant.tenant_id]
        completed = [call for call in session_manager.completed if call.tenant_id == tenant.tenant_id]
        stats = {"active_calls": len(active), "completed_calls": len(completed)}

    # Add voice handler metrics
    handler_metrics = []
    for call_id, handler in active_handlers.items():
        handler_metrics.append(handler.metrics)

    stats["active_handler_metrics"] = handler_metrics
    stats["total_handlers"] = len(active_handlers)

    return stats


# ─── Simulated Voice Call (Text-mode testing) ─────────────────────────────────

@router.post("/simulate")
async def simulate_voice_call(req: SimulateCallRequest, request: Request) -> Dict[str, Any]:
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
    tenant = _request_tenant(request)
    session = session_manager.create_session(
        direction=direction,
        caller_number=req.caller_number,
        callee_number="+966500000000",
        voice_id=active_voice_id,
        tenant_id=tenant.tenant_id if tenant else "default",
    )
    session.connect()

    # Create handler with real LangGraph agent callback
    handler = VoiceStreamHandler(
        session=session,
        session_manager=session_manager,
        agent_callback=realtime_voice_agent_callback,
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
    session = session_manager.get_session(call_id)
    api_key = websocket.headers.get("x-api-key")
    tenant = None
    if api_key:
        from core.tenant import get_tenant_manager
        tenant = get_tenant_manager().get_tenant_by_api_key(api_key)
        if tenant is None or not tenant.is_active:
            await websocket.close(code=1008, reason="Invalid tenant credentials")
            return
    elif os.getenv("ENVIRONMENT", "development").lower() == "production":
        await websocket.close(code=1008, reason="Tenant credentials required")
        return

    if session and tenant and not hmac.compare_digest(session.tenant_id, tenant.tenant_id):
        await websocket.close(code=1008, reason="Call does not belong to tenant")
        return
    if call_id == "live-mic" and os.getenv("ENVIRONMENT", "development").lower() == "production":
        await websocket.close(code=1008, reason="Browser microphone sessions are disabled in production")
        return

    await websocket.accept()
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

    # Create handler for this connection with real LangGraph agent callback
    handler = VoiceStreamHandler(
        session=session,
        session_manager=session_manager,
        agent_callback=realtime_voice_agent_callback,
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
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Epilogue:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-void: #f7f9f5;
            --bg-sidebar: #ffffff;
            --bg-primary: #ffffff;
            --bg-secondary: #f2f6f0;
            --bg-card: #ffffff;
            --bg-card-hover: #f4f8f2;
            --bg-inset: #f8faf6;
            --text-primary: #14281e;
            --text-secondary: #4b6656;
            --text-muted: #7c9a86;
            --accent-cyan: #257c52;
            --accent-emerald: #257c52;
            --accent-mint: #34d399;
            --accent-violet: #1b5e3b;
            --accent-rose: #e11d48;
            --accent-amber: #d97706;
            --accent-blue: #257c52;
            --accent-teal: #059669;
            --border-subtle: #e2ede0;
            --border-active: #257c52;
            --glow-cyan: 0 2px 10px rgba(37, 124, 82, 0.12);
            --glow-emerald: 0 2px 10px rgba(37, 124, 82, 0.15);
            --glow-rose: 0 2px 10px rgba(225, 29, 72, 0.12);
            --font: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            --font-headline: 'Epilogue', Georgia, -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
        }

        [data-theme="dark"] {
            --bg-void: #060b13;
            --bg-sidebar: #0a1220;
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
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            background: var(--bg-void);
            color: var(--text-primary);
            font-family: var(--font);
            height: 100vh;
            display: flex;
            overflow: hidden;
            -webkit-font-smoothing: antialiased;
        }

        h1, h2, h3, .brand-title {
            font-family: var(--font-headline);
            letter-spacing: -0.015em;
        }

        /* --- Persistent Left Sidebar --- */
        aside.sidebar {
            width: 270px;
            background: var(--bg-sidebar);
            border-right: 1px solid var(--border-subtle);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 18px 14px;
            flex-shrink: 0;
            user-select: none;
            overflow-y: auto;
            position: relative;
            z-index: 10;
        }

        aside.sidebar::-webkit-scrollbar { width: 4px; }
        aside.sidebar::-webkit-scrollbar-thumb { background: rgba(0, 0, 0, 0.08); border-radius: 4px; }

        .brand-wrapper {
            padding: 4px 6px 18px 6px;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 18px;
        }

        .brand-top {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .brand-badge {
            width: 36px;
            height: 36px;
            border-radius: 10px;
            background: linear-gradient(135deg, #257c52 0%, #16a34a 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #ffffff;
            box-shadow: 0 4px 14px rgba(37, 124, 82, 0.25);
            flex-shrink: 0;
        }

        .brand-name {
            font-size: 1.15rem;
            font-weight: 800;
            color: var(--text-primary);
            display: flex;
            align-items: center;
            gap: 6px;
            line-height: 1.2;
            font-family: var(--font-headline);
        }

        .brand-status {
            font-size: 0.68rem;
            color: var(--text-muted);
            font-weight: 500;
            display: flex;
            align-items: center;
            gap: 6px;
            margin-top: 3px;
        }

        .pulse-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #257c52;
            box-shadow: 0 0 8px #257c52;
            animation: pulse-glow 2s infinite;
        }

        @keyframes pulse-glow {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.4; transform: scale(0.85); }
        }

        .nav-group {
            margin-bottom: 20px;
        }

        .nav-group-title {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--text-muted);
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 4px 10px;
            margin-bottom: 6px;
            opacity: 0.75;
        }

        .nav-item {
            display: flex;
            align-items: center;
            gap: 11px;
            padding: 9px 12px;
            border-radius: 8px;
            color: var(--text-secondary);
            font-size: 0.84rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.16s ease;
            text-decoration: none;
            margin-bottom: 2px;
        }

        .nav-item svg {
            width: 17px;
            height: 17px;
            stroke-width: 2;
            flex-shrink: 0;
            transition: transform 0.16s ease;
        }

        .nav-item:hover {
            background: rgba(37, 124, 82, 0.06);
            color: var(--text-primary);
            transform: translateX(3px);
        }

        .nav-item:hover svg {
            stroke: var(--accent-mint);
        }

        .nav-item.active {
            background: linear-gradient(90deg, rgba(37, 124, 82, 0.12) 0%, rgba(37, 124, 82, 0.02) 100%);
            color: var(--accent-cyan);
            font-weight: 700;
            border-left: 3px solid var(--accent-cyan);
            box-shadow: inset 1px 0 0 rgba(37, 124, 82, 0.2);
        }

        .nav-item.active svg {
            stroke: var(--accent-cyan);
        }

        .nav-badge-pill {
            margin-left: auto;
            background: rgba(217, 119, 6, 0.12);
            color: var(--accent-amber);
            font-size: 0.7rem;
            padding: 2px 8px;
            border-radius: 999px;
            font-weight: 700;
            border: 1px solid rgba(217, 119, 6, 0.25);
        }

        .nav-badge-new {
            margin-left: auto;
            background: rgba(37, 124, 82, 0.12);
            color: var(--accent-cyan);
            font-size: 0.65rem;
            padding: 2px 7px;
            border-radius: 999px;
            font-weight: 700;
            border: 1px solid rgba(37, 124, 82, 0.25);
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .sidebar-footer {
            border-top: 1px solid var(--border-subtle);
            padding-top: 14px;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        .theme-pill-btn {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            padding: 9px 12px;
            border-radius: 8px;
            font-size: 0.8rem;
            font-weight: 600;
            color: var(--text-primary);
            cursor: pointer;
            transition: all 0.16s ease;
        }

        .theme-pill-btn:hover {
            border-color: var(--accent-cyan);
            background: rgba(37, 124, 82, 0.08);
            color: var(--accent-cyan);
        }

        .workspace-card {
            display: flex;
            align-items: center;
            gap: 10px;
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            padding: 8px 10px;
            border-radius: 8px;
            font-size: 0.78rem;
            color: var(--text-secondary);
        }

        .workspace-avatar {
            width: 26px;
            height: 26px;
            border-radius: 6px;
            background: linear-gradient(135deg, #257c52, #10b981);
            color: #fff;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.7rem;
        }

        /* --- Main Right-Hand Dashboard Canvas --- */
        .dashboard-main {
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow-y: auto;
            position: relative;
            padding: 24px 32px 60px 32px;
        }

        .dashboard-main::-webkit-scrollbar { width: 6px; }
        .dashboard-main::-webkit-scrollbar-thumb { background: rgba(0, 0, 0, 0.08); border-radius: 4px; }

        /* Top Breadcrumb & Back Bar */
        .top-navigation-bar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            margin-bottom: 20px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border-subtle);
        }

        .header-back-group {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .btn-back-studio {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            padding: 8px 16px;
            border-radius: 8px;
            font-size: 0.82rem;
            font-weight: 700;
            text-decoration: none;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
            transition: all 0.18s ease;
            cursor: pointer;
        }

        .btn-back-studio:hover {
            border-color: var(--accent-cyan);
            background: var(--bg-secondary);
            color: var(--accent-cyan);
            transform: translateX(-2px);
        }

        .header-breadcrumb {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.82rem;
            color: var(--text-muted);
        }

        .breadcrumb-crumb {
            color: var(--text-secondary);
            text-decoration: none;
            font-weight: 600;
            transition: color 0.15s ease;
        }

        .breadcrumb-crumb:hover {
            color: var(--accent-cyan);
        }

        .breadcrumb-sep {
            color: var(--text-muted);
            opacity: 0.5;
        }

        .breadcrumb-current {
            color: var(--text-primary);
            font-weight: 700;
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
            padding: 0;
            border: 0;
            background: transparent;
            cursor: pointer;
            text-align: left;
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
    <!-- Persistent Left Sidebar matching Callbird Studio -->
    <aside class="sidebar">
        <div>
            <div class="brand-wrapper">
                <div class="brand-top">
                    <div class="brand-badge">🐦</div>
                    <div class="brand-info">
                        <div class="brand-name">
                            Callbird
                            <span style="font-size: 0.65rem; font-weight: 700; color: #257c52; background: rgba(37, 124, 82, 0.12); padding: 2px 6px; border-radius: 4px; border: 1px solid rgba(37, 124, 82, 0.25);">AI OS</span>
                        </div>
                        <div class="brand-status">
                            <span class="pulse-dot"></span>
                            <span>Engine Active · Telephony</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Group 1: Core Agent Studio -->
            <div class="nav-group">
                <div class="nav-group-title">Agent Architecture</div>
                <a class="nav-item" href="/studio">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="3" y="3" width="7" height="7" rx="1.5"></rect><rect x="14" y="3" width="7" height="7" rx="1.5"></rect><rect x="14" y="14" width="7" height="7" rx="1.5"></rect><rect x="3" y="14" width="7" height="7" rx="1.5"></rect></svg>
                    <span>Agent Studio</span>
                </a>
                <a class="nav-item" href="/studio#voice-studio-card">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
                    <span>Voice Library</span>
                    <span class="nav-badge-new">10 Voices</span>
                </a>
                <a class="nav-item active" href="/dashboard">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                    <span>Live Call Center</span>
                </a>
                <a class="nav-item" href="/operator">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
                    <span>Operator Desk</span>
                </a>
            </div>

            <!-- Group 2: Intelligence & Evals -->
            <div class="nav-group">
                <div class="nav-group-title">Intelligence & Evals</div>
                <a class="nav-item" href="/studio#guardrails-card">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"></path><path d="M6 6h10"></path><path d="M6 10h10"></path></svg>
                    <span>Knowledge Base</span>
                </a>
                <a class="nav-item" href="/studio">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>
                    <span>Benchmark & Evals</span>
                </a>
                <a class="nav-item" href="/dashboard">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>
                    <span>Deploy & Channels</span>
                </a>
            </div>

            <!-- Group 3: Telephony & CRM -->
            <div class="nav-group">
                <div class="nav-group-title">Telephony Infrastructure</div>
                <a class="nav-item active" href="/dashboard">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"></rect><line x1="12" y1="18" x2="12.01" y2="18"></line></svg>
                    <span>DID & Phone Lines</span>
                </a>
                <a class="nav-item active" href="/dashboard">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
                    <span>Call Transcripts & Audio</span>
                </a>
                <a class="nav-item" href="/operator">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>
                    <span>CRM & ZIWO Webhooks</span>
                </a>
            </div>
        </div>

        <div class="sidebar-footer">
            <button class="theme-pill-btn" onclick="toggleTheme()">
                <span id="dashboard-theme-icon">🌿</span>
                <span id="dashboard-theme-text">Nature Light</span>
            </button>
            <div class="workspace-card">
                <div class="workspace-avatar">CB</div>
                <div style="flex: 1; min-width: 0;">
                    <div style="font-weight: 700; color: var(--text-primary); font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Callbird Enterprise</div>
                    <div style="font-size: 0.66rem; color: #257c52;">Online · PCM 16kHz</div>
                </div>
            </div>
        </div>
    </aside>

    <!-- Main Right-Hand Dashboard -->
    <main class="dashboard-main">
        <!-- Top Back Bar & Breadcrumbs -->
        <div class="top-navigation-bar">
            <div class="header-back-group">
                <a href="/studio" class="btn-back-studio" title="Return to Agent Studio">
                    <span style="font-size: 1.15rem; line-height: 1;">←</span>
                    <span>Back to Agent Studio</span>
                </a>
                <div class="header-breadcrumb">
                    <a href="/studio" class="breadcrumb-crumb">Agent Studio</a>
                    <span class="breadcrumb-sep">/</span>
                    <span class="breadcrumb-current">Live Call Center Dashboard</span>
                </div>
            </div>
            <div class="header-actions">
                <div class="live-badge" style="background: rgba(245, 158, 11, 0.12); color: #f59e0b; border-color: rgba(245, 158, 11, 0.35);">
                    <div class="live-dot" style="background: #f59e0b;"></div>
                    DEMO
                </div>
                <button class="btn" id="theme-btn" onclick="toggleTheme()">🌙 Switch to dark</button>
                <button class="btn" onclick="refreshDashboard()">⟳ Refresh</button>
                <button class="btn btn-primary" onclick="showSimulate()">+ Simulate Call</button>
                <a href="/operator" class="btn">🛡️ Operator Desk</a>
            </div>
        </div>

        <div id="dashboard-status" role="status" aria-live="polite" style="min-height: 1.4rem; margin: 0 0 8px; color: var(--text-secondary); font-size: 0.78rem;"></div>
        <header class="header" style="margin-bottom: 20px; padding: 6px 0 16px 0;">
            <div class="brand">
                <div class="brand-icon">🐦</div>
                <div class="brand-text">
                    <h1>Call Center</h1>
                    <span>Callbird · Demo workspace</span>
                </div>
            </div>
        </header>

        <div role="status" style="margin: -8px 0 20px; padding: 10px 16px; border: 1px solid rgba(245, 158, 11, 0.35); background: rgba(245, 158, 11, 0.08); border-radius: 8px; color: #b45309; font-size: 0.8rem; text-align: center;">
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
                            Test an agent turn with text input. This simulation does not capture speech or place a call.
                        </p>
                        <textarea class="simulate-input" id="sim-input" rows="3" placeholder="Type what the caller says, e.g.: I want to reschedule my appointment to Friday"></textarea>
                        <div style="display: flex; gap: 8px; margin-top: 10px;">
                            <button class="btn btn-primary" onclick="simulateCall()" style="flex: 1;">▶ Run Simulation</button>
                        </div>
                        <div class="simulate-result" id="sim-result" role="status" aria-live="polite"></div>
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

        function setDashboardStatus(message) {
            const status = document.getElementById('dashboard-status');
            if (status) status.textContent = message;
        }

        async function fetchJson(url, options) {
            const response = await fetch(url, options);
            const data = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(data.detail || 'Request failed (' + response.status + ')');
            }
            return data;
        }

        function escapeHtml(value) {
            return String(value ?? '').replace(/[&<>"']/g, character => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#39;',
            })[character]);
        }

        async function refreshDashboard() {
            try {
                // Fetch stats
                const stats = await fetchJson('/api/v1/voice/stats');
                document.getElementById('stat-active').textContent = stats.active_calls || 0;
                document.getElementById('stat-inbound').textContent = stats.inbound_active || 0;
                document.getElementById('stat-outbound').textContent = stats.outbound_active || 0;
                document.getElementById('stat-avg-duration').textContent = (stats.avg_call_duration_seconds || 0) + 's';
                document.getElementById('stat-completed').textContent = stats.total_completed || 0;

                // Fetch calls
                const data = await fetchJson('/api/v1/voice/calls');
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
                        <div class="call-card ${stateClass}">
                            <div class="call-header">
                                <button type="button" class="call-id" data-action="transcript" data-call-id="${escapeHtml(call.call_id)}" aria-label="View transcript for ${escapeHtml(call.call_id)}">${escapeHtml(call.call_id)}</button>
                                <span class="call-state ${escapeHtml(call.state)}">${escapeHtml(call.state)}</span>
                            </div>
                            <div class="call-meta">
                                <span>📱 <strong>${escapeHtml(call.caller_number || 'Private caller')}</strong></span>
                                <span>⏱ <strong>${duration}</strong></span>
                                <span>📋 <strong>${escapeHtml(call.direction)}</strong></span>
                                <span>🎙 <strong>${(call.transcript_segments || []).length} segments</strong></span>
                            </div>
                            ${stateClass === 'active' ? `
                                <div class="call-actions">
                                    <button class="btn btn-danger" data-action="end" data-call-id="${escapeHtml(call.call_id)}">⏹ End Call</button>
                                    <button class="btn" data-action="transfer" data-call-id="${escapeHtml(call.call_id)}">↗ Transfer</button>
                                </div>
                            ` : ''}
                        </div>
                    `;
                }).join('');

                container.querySelectorAll('[data-action]').forEach(button => {
                    button.addEventListener('click', event => {
                        event.stopPropagation();
                        const action = button.dataset.action;
                        const callId = button.dataset.callId;
                        if (!callId) return;
                        if (action === 'transcript') selectCall(callId);
                        if (action === 'end') endCall(callId);
                        if (action === 'transfer') transferCall(callId);
                    });
                });

                // Refresh selected call transcript
                if (selectedCallId) {
                    await loadTranscript(selectedCallId);
                }

            } catch (err) {
                console.error('Dashboard refresh error:', err);
                setDashboardStatus('Could not refresh call data: ' + (err.message || 'Check the server connection.'));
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
                    const roleClass = ['caller', 'agent', 'system'].includes(seg.role) ? seg.role : 'system';
                    const avatar = seg.role === 'caller' ? '👤' : seg.role === 'agent' ? '🤖' : '⚙️';
                    const mins = Math.floor(seg.timestamp_ms / 60000);
                    const secs = Math.floor((seg.timestamp_ms % 60000) / 1000);

                    return `
                        <div class="transcript-segment ${roleClass}">
                            <div class="avatar">${avatar}</div>
                            <div>
                                <div class="transcript-bubble">${escapeHtml(seg.text)}</div>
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
                const data = await fetchJson('/api/v1/voice/simulate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ caller_text: input, caller_number: 'Demo caller' }),
                });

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
            const current = document.documentElement.getAttribute('data-theme') || 'light';
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            localStorage.setItem('callbird_theme', next);
            updateThemeBtn(next);
        }

        function updateThemeBtn(theme) {
            const btn = document.getElementById('theme-btn');
            if (btn) btn.textContent = theme === 'light' ? '🌙 Switch to dark' : '🌿 Switch to light';
            const sIcon = document.getElementById('dashboard-theme-icon');
            const sText = document.getElementById('dashboard-theme-text');
            if (sIcon && sText) {
                sIcon.textContent = theme === 'light' ? '🌙' : '🌿';
                sText.textContent = theme === 'light' ? 'Switch to dark' : 'Switch to light';
            }
        }

        const savedTheme = localStorage.getItem('callbird_theme') || 'light';
        document.documentElement.setAttribute('data-theme', savedTheme);
        updateThemeBtn(savedTheme);

        // Auto-refresh every 3 seconds
        setInterval(refreshDashboard, 3000);
        refreshDashboard();
    </script>
    </main>
</body>
</html>"""
