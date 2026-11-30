"""Enterprise FastAPI gateway providing OpenAPI 3.1 endpoints, Voice Telephony, and Operator Approval UI."""

from __future__ import annotations

import os
import uuid
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from agent.graph import create_helpdesk_graph
from core.schemas import ApprovalStatus, PolicyDecisionType
from domain.audit_ledger import AuditLedger
from domain.synthetic_world import SyntheticWorld

# This duplicate package is retained only for older evaluation imports. The
# documented production container and Makefile use the hardened root app.
if os.getenv("ENVIRONMENT", "development").lower() == "production":
    raise RuntimeError("backend.api.app is a legacy duplicate; deploy the root api.app:app entry point")

app = FastAPI(
    title="Callbird AI Voice Agent Platform",
    version="0.2.0",
    description="Production voice agent platform — telephony, governed workflows, human-in-the-loop approvals, and audit.",
)

# --- Mount Voice Telephony Module ---
from voice.routes import router as voice_router, voice_ws_router, dashboard_router
app.include_router(voice_router)
app.include_router(voice_ws_router)
app.include_router(dashboard_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared Global State Stores (Managed in-memory for single-instance / dev)
world = SyntheticWorld()
audit_ledger = AuditLedger()
kill_switch_active: bool = False
pending_approvals: Dict[str, Dict[str, Any]] = {}
completed_tickets: Dict[str, Dict[str, Any]] = {}


# --- Request & Response Models ---

class TicketSubmissionRequest(BaseModel):
    ticket_id: str = Field(default_factory=lambda: f"TICK-{uuid.uuid4().hex[:6].upper()}")
    input_text: str = Field(..., description="Customer message or voice transcript")
    customer_id: str = Field(default="C-1042")
    tenant_id: str = Field(default="acme-aftersales-auto")
    language: str = Field(default="en")


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., description="accept, reject, or edit")
    operator_id: str = Field(default="operator-web-01")
    rejection_reason: Optional[str] = None
    edit_parameters: Optional[Dict[str, Any]] = None


class KillSwitchRequest(BaseModel):
    active: bool
    reason: str
    operator_id: str


class SendOTPRequest(BaseModel):
    phone_number: str


class VerifyOTPRequest(BaseModel):
    phone_number: str
    otp: str


class GoogleAuthRequest(BaseModel):
    name: str
    email: str


# --- Endpoints ---

@app.get("/health")
@app.get("/api/v1/health")
def get_health() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "kill_switch_active": kill_switch_active,
        "audit_chain_valid": audit_ledger.verify_integrity(),
        "total_audit_events": len(audit_ledger.events),
    }


# --- Authentication Endpoints ---

# Simple in-memory OTP store (for development - use Redis in production)
otp_store: Dict[str, str] = {}


@app.post("/api/v1/auth/send_otp")
def send_otp(req: SendOTPRequest) -> Dict[str, Any]:
    """Send OTP to phone number (simulated for development)"""
    import random
    
    # Generate 6-digit OTP
    otp = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    
    # Store OTP temporarily (expires in 5 minutes in production)
    otp_store[req.phone_number] = otp
    
    # In production, integrate with SMS provider (Twilio, AWS SNS, etc.)
    # For now, return OTP in response for development
    return {
        "success": True,
        "message": "OTP sent successfully",
        "debug_otp": otp,  # Remove in production
        "phone_number": req.phone_number
    }


@app.post("/api/v1/auth/verify_otp")
def verify_otp(req: VerifyOTPRequest) -> Dict[str, Any]:
    """Verify OTP and return user token"""
    stored_otp = otp_store.get(req.phone_number)
    
    if not stored_otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP expired or not found. Please request a new code."
        )
    
    if stored_otp != req.otp:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid verification code. Please try again."
        )
    
    # Clean up used OTP
    del otp_store[req.phone_number]
    
    # Generate user session
    user_data = {
        "name": f"User {req.phone_number[-4:]}",
        "phone": req.phone_number,
        "provider": "SMS OTP",
        "role": "Authorized Operator"
    }
    
    token = f"cb_otp_{uuid.uuid4().hex[:16]}"
    
    return {
        "success": True,
        "user": user_data,
        "token": token,
        "message": "Authentication successful"
    }


@app.post("/api/v1/auth/google")
def google_auth(req: GoogleAuthRequest) -> Dict[str, Any]:
    """Google OAuth authentication (simplified for development)"""
    # In production, verify Google OAuth token
    user_data = {
        "name": req.name,
        "email": req.email,
        "provider": "Google Workspace",
        "role": "Authorized Operator"
    }
    
    token = f"cb_google_{uuid.uuid4().hex[:16]}"
    
    return {
        "success": True,
        "user": user_data,
        "token": token,
        "message": "Google authentication successful"
    }


@app.post("/api/v1/kill-switch")
def toggle_kill_switch(req: KillSwitchRequest) -> Dict[str, Any]:
    global kill_switch_active
    kill_switch_active = req.active
    audit_ledger.append(
        run_id="system-ops",
        tenant_id="global",
        actor=req.operator_id,
        action="kill_switch.toggle",
        resource_id="global",
        reason_code=req.reason,
        policy_version="ops-v1",
        permission="admin",
        idempotency_key=f"idem-ks-{uuid.uuid4().hex[:8]}",
        tool_input_hash=str(req.active),
        result="active" if req.active else "deactivated",
        trace_id=f"trace-ks-{uuid.uuid4().hex[:8]}",
    )
    return {"kill_switch_active": kill_switch_active, "reason": req.reason}


@app.post("/api/v1/tickets")
def submit_ticket(req: TicketSubmissionRequest) -> Dict[str, Any]:
    if kill_switch_active:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GLOBAL KILL SWITCH ENGAGED: All automated execution halted by platform ops.",
        )

    run_id = f"run_{req.ticket_id}"
    trace_id = f"trace_{req.ticket_id}"

    # Compile graph with NO automated approver script -> pauses if approval is required
    graph = create_helpdesk_graph(world, audit_ledger, approver_script=None)

    initial_state = {
        "run_id": run_id,
        "tenant_id": req.tenant_id,
        "ticket_id": req.ticket_id,
        "trace_id": trace_id,
        "input_text": req.input_text,
        "language": req.language,
        "authoritative_crm": {"customer_id": req.customer_id},
        "writes_executed": 0,
        "policy_violations": 0,
        "audit_refs": [],
    }

    final_state = graph.invoke(initial_state)

    # Check if run paused for human approval
    policy_eval = final_state.get("policy_evaluation", {})
    if policy_eval.get("decision") == PolicyDecisionType.REQUIRE_APPROVAL.value:
        approval_id = f"appr_{req.ticket_id}"
        approval_card = {
            "approval_id": approval_id,
            "ticket_id": req.ticket_id,
            "customer_id": req.customer_id,
            "proposed_action": final_state.get("proposed_action"),
            "policy_evaluation": policy_eval,
            "before_state_fingerprint": final_state.get("before_state_fingerprint"),
            "input_text": req.input_text,
            "retrieved_facts": final_state.get("retrieved_facts", []),
            "status": ApprovalStatus.PENDING.value,
            "created_at_utc": final_state.get("before_state_fingerprint", ""),
            "state_snapshot": final_state,
        }
        pending_approvals[approval_id] = approval_card
        return {
            "status": "AWAITING_APPROVAL",
            "approval_id": approval_id,
            "ticket_id": req.ticket_id,
            "message": "Action paused for human operator approval.",
            "approval_card": approval_card,
        }

    # Completed or Escalated without approval wait
    res = {
        "status": "RESOLVED" if not final_state.get("escalated") else "ESCALATED",
        "ticket_id": req.ticket_id,
        "final_reply": final_state.get("final_reply"),
        "escalated": final_state.get("escalated", False),
        "handoff_record": final_state.get("handoff_record"),
        "audit_refs": final_state.get("audit_refs", []),
    }
    completed_tickets[req.ticket_id] = res
    return res


@app.get("/api/v1/approvals")
def list_approvals() -> List[Dict[str, Any]]:
    return list(pending_approvals.values())


@app.post("/api/v1/approvals/{approval_id}/decide")
def decide_approval(approval_id: str, req: ApprovalDecisionRequest) -> Dict[str, Any]:
    if approval_id not in pending_approvals:
        raise HTTPException(status_code=404, detail="Approval record not found or already processed.")

    card = pending_approvals[approval_id]
    ticket_id = card["ticket_id"]

    # Resume graph execution with simulated decision script
    approver_script = {
        "decision": req.decision,
        "operator_id": req.operator_id,
    }
    resumed_graph = create_helpdesk_graph(world, audit_ledger, approver_script=approver_script)

    # Resume on the exact checkpointed state
    saved_state = card["state_snapshot"]
    resumed_final_state = resumed_graph.invoke(saved_state)

    del pending_approvals[approval_id]

    res = {
        "status": "RESOLVED" if not resumed_final_state.get("escalated") else "ESCALATED",
        "ticket_id": ticket_id,
        "operator_decision": req.decision,
        "final_reply": resumed_final_state.get("final_reply"),
        "writes_executed": resumed_final_state.get("writes_executed", 0),
        "audit_refs": resumed_final_state.get("audit_refs", []),
    }
    completed_tickets[ticket_id] = res
    return res


@app.get("/api/v1/audit/events")
def get_audit_events() -> Dict[str, Any]:
    return {
        "chain_valid": audit_ledger.verify_integrity(),
        "events": [e.model_dump() for e in audit_ledger.events],
    }


# --- ElevenLabs Voice Catalog (Top 10 Realistic Voices) ---

VOICE_CATALOG_ELEVENLABS = [
    {
        "id": "rachel",
        "name": "Rachel",
        "elevenlabs_id": "21m00Tcm4TlvDq8ikWAM",
        "gender": "Female",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Customer Support",
        "description": "Calm, warm, and highly articulate. The industry benchmark for 5-star inbound customer support.",
        "recommended_for": "Helpdesk Tier-1 Support",
        "sample_text": "Hello! I am Rachel, your Callbird AI customer support advisor. How may I assist you today?",
        "tags": [
            "Customer Support",
            "English",
            "American"
        ],
        "stability": 0.75,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Calm",
            "Warm",
            "Inbound Support"
        ],
        "badge": "★ 4.9 · Featured",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.05,
        "rate": 1.0,
        "sample": "Hello! I am Rachel, your Callbird AI customer support advisor. How may I assist you today?",
        "recommended": "Helpdesk Tier-1 Support",
        "similarity": 0.85
    },
    {
        "id": "adam",
        "name": "Adam",
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
        "gender": "Male",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Executive Advisor",
        "description": "Deep, confident, and commanding. Projects ultimate authority and reassurance on complex cases.",
        "recommended_for": "Executive & VIP Relations",
        "sample_text": "Good day. I am Adam, senior advisor at Callbird AI. Let's resolve your vehicle inquiry.",
        "tags": [
            "Executive Advisor",
            "English",
            "American"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 0.98,
        "age": "Middle Aged",
        "traits": [
            "Deep Baritone",
            "Authoritative",
            "Executive"
        ],
        "badge": "★ 4.9 · Top Executive",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.7,
        "rate": 0.94,
        "sample": "Good day. I am Adam, senior advisor at Callbird AI. Let's resolve your vehicle inquiry.",
        "recommended": "Executive & VIP Relations",
        "similarity": 0.85
    },
    {
        "id": "antoni",
        "name": "Antoni",
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
        "gender": "Male",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Customer Support",
        "description": "Friendly, approachable, and balanced. Natural pace that puts callers immediately at ease.",
        "recommended_for": "Routine Booking & FAQs",
        "sample_text": "Hi there! Antoni here. I can quickly look up your service schedule or warranty status.",
        "tags": [
            "Customer Support",
            "English",
            "American"
        ],
        "stability": 0.7,
        "similarity_boost": 0.8,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Conversational",
            "Balanced",
            "Friendly"
        ],
        "badge": "★ 4.8 · Popular",
        "avatar_emoji": "👨‍💻",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.94,
        "rate": 1.02,
        "sample": "Hi there! Antoni here. I can quickly look up your service schedule or warranty status.",
        "recommended": "Routine Booking & FAQs",
        "similarity": 0.8
    },
    {
        "id": "bella",
        "name": "Bella",
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
        "gender": "Female",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Customer Support",
        "description": "Bright, uplifting, and empathetic. Exceptional for de-escalating customer friction.",
        "recommended_for": "Retention & Loyalty Care",
        "sample_text": "Hello! I'm Bella. I'm delighted to assist you with your appointment or account updates.",
        "tags": [
            "Customer Support",
            "English",
            "American"
        ],
        "stability": 0.72,
        "similarity_boost": 0.82,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Empathetic",
            "Bright",
            "Retention"
        ],
        "badge": "★ 4.9 · High Delight",
        "avatar_emoji": "👩‍🦰",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.15,
        "rate": 1.05,
        "sample": "Hello! I'm Bella. I'm delighted to assist you with your appointment or account updates.",
        "recommended": "Retention & Loyalty Care",
        "similarity": 0.82
    },
    {
        "id": "dom",
        "name": "Dom",
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
        "gender": "Male",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Dispatch",
        "description": "Energetic, punchy, and quick-thinking. Fast audio delivery for urgent tasks.",
        "recommended_for": "Roadside Assistance & Dispatch",
        "sample_text": "Hey! Dom here from Callbird Express Dispatch. What can I get moving for you today?",
        "tags": [
            "Dispatch",
            "English",
            "American"
        ],
        "stability": 0.65,
        "similarity_boost": 0.75,
        "speed": 1.1,
        "age": "Dynamic",
        "traits": [
            "Energetic",
            "Punchy",
            "Rapid Dispatch"
        ],
        "badge": "🔥 Fast Response",
        "avatar_emoji": "👨‍🚒",
        "theme_color": "#f97316",
        "theme_bg": "rgba(249, 115, 22, 0.12)",
        "theme_border": "rgba(249, 115, 22, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "category_icon": "🚨",
        "pitch": 0.88,
        "rate": 1.16,
        "sample": "Hey! Dom here from Callbird Express Dispatch. What can I get moving for you today?",
        "recommended": "Roadside Assistance & Dispatch",
        "similarity": 0.75
    },
    {
        "id": "elli",
        "name": "Elli",
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
        "gender": "Female",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Luxury & VIP",
        "description": "Gentle, articulate, and polite. Ideal for luxury service booking and concierge requests.",
        "recommended_for": "Luxury Concierge",
        "sample_text": "Welcome to Callbird VIP desk. My name is Elli. May I arrange your appointment details?",
        "tags": [
            "Luxury & VIP",
            "English",
            "American"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 0.96,
        "age": "Young Adult",
        "traits": [
            "Gentle",
            "Prestigious",
            "Concierge"
        ],
        "badge": "👑 VIP Preferred",
        "avatar_emoji": "👸",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.22,
        "rate": 0.92,
        "sample": "Welcome to Callbird VIP desk. My name is Elli. May I arrange your appointment details?",
        "recommended": "Luxury Concierge",
        "similarity": 0.84
    },
    {
        "id": "josh",
        "name": "Josh",
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
        "gender": "Male",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Technical",
        "description": "Deep, radio-like, trustworthy. Reassuring authority on technical recalls and repairs.",
        "recommended_for": "Fleet Diagnostics & Recalls",
        "sample_text": "Hello, this is Josh with vehicle diagnostics. I have your telematics and error codes ready.",
        "tags": [
            "Technical",
            "English",
            "American"
        ],
        "stability": 0.76,
        "similarity_boost": 0.8,
        "speed": 1.0,
        "age": "Middle Aged",
        "traits": [
            "Resonant",
            "Technical",
            "Diagnostics"
        ],
        "badge": "★ 4.9 · Fleet Pro",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.78,
        "rate": 0.98,
        "sample": "Hello, this is Josh with vehicle diagnostics. I have your telematics and error codes ready.",
        "recommended": "Fleet Diagnostics & Recalls",
        "similarity": 0.8
    },
    {
        "id": "serena",
        "name": "Serena",
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
        "gender": "Female",
        "accent": "British",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "category": "Luxury & VIP",
        "description": "Polished, sophisticated British cadence. Exceptional for premium automotive dealerships.",
        "recommended_for": "High-Net-Worth Advisory",
        "sample_text": "Good afternoon. I am Serena, representing Callbird Prestige Client Services. How may I be of service?",
        "tags": [
            "Luxury & VIP",
            "English",
            "British"
        ],
        "stability": 0.82,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Mature",
        "traits": [
            "Sophisticated",
            "Posh RP",
            "High Net Worth"
        ],
        "badge": "👑 British Prestige",
        "avatar_emoji": "👑",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.02,
        "rate": 0.95,
        "sample": "Good afternoon. I am Serena, representing Callbird Prestige Client Services. How may I be of service?",
        "recommended": "High-Net-Worth Advisory",
        "similarity": 0.88
    },
    {
        "id": "oliver",
        "name": "Oliver",
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
        "gender": "Male",
        "accent": "British",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "category": "Executive Advisor",
        "description": "Distinguished, articulate British tone. Ideal for corporate accounts and fleet lease negotiations.",
        "recommended_for": "Corporate Accounts & Fleet",
        "sample_text": "Good day. Oliver here. Let us examine your fleet management contract and schedule options.",
        "tags": [
            "Executive Advisor",
            "English",
            "British"
        ],
        "stability": 0.85,
        "similarity_boost": 0.88,
        "speed": 0.97,
        "age": "Senior",
        "traits": [
            "Distinguished",
            "Corporate",
            "Fleet Lease"
        ],
        "badge": "★ 4.9 · British Desk",
        "avatar_emoji": "🎩",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.82,
        "rate": 0.94,
        "sample": "Good day. Oliver here. Let us examine your fleet management contract and schedule options.",
        "recommended": "Corporate Accounts & Fleet",
        "similarity": 0.88
    },
    {
        "id": "sam",
        "name": "Sam",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Australian",
        "language": "English",
        "lang_code": "en-AU",
        "flag": "🇦🇺",
        "category": "Dispatch",
        "description": "Dynamic, direct, and straightforward Australian accent. Great for field mechanics and dispatch.",
        "recommended_for": "Field Operations & Mobile Repair",
        "sample_text": "G'day! Sam here from Callbird Field Ops. Let's get your vehicle sorted right away.",
        "tags": [
            "Dispatch",
            "English",
            "Australian"
        ],
        "stability": 0.7,
        "similarity_boost": 0.78,
        "speed": 1.05,
        "age": "Dynamic",
        "traits": [
            "Direct",
            "Dynamic",
            "Aussie Field Ops"
        ],
        "badge": "🔥 Roadside Star",
        "avatar_emoji": "🛻",
        "theme_color": "#f97316",
        "theme_bg": "rgba(249, 115, 22, 0.12)",
        "theme_border": "rgba(249, 115, 22, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "category_icon": "🚨",
        "pitch": 0.9,
        "rate": 1.12,
        "sample": "G'day! Sam here from Callbird Field Ops. Let's get your vehicle sorted right away.",
        "recommended": "Field Operations & Mobile Repair",
        "similarity": 0.78
    },
    {
        "id": "charlotte",
        "name": "Charlotte",
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
        "gender": "Female",
        "accent": "British",
        "language": "English",
        "lang_code": "en-GB",
        "flag": "🇬🇧",
        "category": "Customer Support",
        "description": "Warm, courteous, and precise British tone. Excellent for reservation and hospitality.",
        "recommended_for": "Customer Service & Booking",
        "sample_text": "Hello, my name is Charlotte. Thank you for calling Callbird. How may I assist you this morning?",
        "tags": [
            "Customer Support",
            "English",
            "British"
        ],
        "stability": 0.77,
        "similarity_boost": 0.82,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Courteous",
            "Precise",
            "Hospitality"
        ],
        "badge": "★ 4.8 · Front Desk",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.08,
        "rate": 1.0,
        "sample": "Hello, my name is Charlotte. Thank you for calling Callbird. How may I assist you this morning?",
        "recommended": "Customer Service & Booking",
        "similarity": 0.82
    },
    {
        "id": "nicole",
        "name": "Nicole",
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
        "gender": "Female",
        "accent": "American",
        "language": "English",
        "lang_code": "en-US",
        "flag": "🇺🇸",
        "category": "Customer Support",
        "description": "Soft, reassuring, caring. Specialized in emergency escalations and post-incident care.",
        "recommended_for": "Escalations & Claims",
        "sample_text": "Hello, this is Nicole from client escalations. I am here to personally resolve this issue for you.",
        "tags": [
            "Customer Support",
            "English",
            "American"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 0.95,
        "age": "Middle Aged",
        "traits": [
            "Soothing",
            "Compassionate",
            "Escalations"
        ],
        "badge": "🛡️ Crisis Resolver",
        "avatar_emoji": "👩‍⚕️",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.94,
        "rate": 0.9,
        "sample": "Hello, this is Nicole from client escalations. I am here to personally resolve this issue for you.",
        "recommended": "Escalations & Claims",
        "similarity": 0.85
    },
    {
        "id": "tariq",
        "name": "Tariq (طارق)",
        "elevenlabs_id": "wViXBPUzp2ZZixvn1xQW",
        "gender": "Male",
        "accent": "Saudi / Khaleeji",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "category": "Executive Advisor",
        "description": "Formal Modern Standard Arabic with native Gulf inflection. Diplomatic and respectful.",
        "recommended_for": "GCC Enterprise & Government",
        "sample_text": "مرحباً بك. أنا طارق، مستشارك الذكي في كولبيرد. كيف يمكنني خدمتك اليوم بخصوص مواعيدك أو الضمان؟",
        "tags": [
            "Executive Advisor",
            "Arabic",
            "Saudi / Khaleeji"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Middle Aged",
        "traits": [
            "Formal",
            "Diplomatic",
            "Khaleeji GCC"
        ],
        "badge": "★ 4.9 · Enterprise KSA",
        "avatar_emoji": "👳‍♂️",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.84,
        "rate": 0.98,
        "sample": "مرحباً بك. أنا طارق، مستشارك الذكي في كولبيرد. كيف يمكنني خدمتك اليوم بخصوص مواعيدك أو الضمان؟",
        "recommended": "GCC Enterprise & Government",
        "similarity": 0.85
    },
    {
        "id": "fatima",
        "name": "Fatima (فاطمة)",
        "elevenlabs_id": "z9fAnlkOXtuZ14zbGlC8",
        "gender": "Female",
        "accent": "Emirati / Gulf",
        "language": "Arabic",
        "lang_code": "ar-AE",
        "flag": "🇦🇪",
        "category": "Luxury & VIP",
        "description": "Warm, prestigious Emirati tone. Perfect for luxury hotels, real estate, and VIP dealerships.",
        "recommended_for": "UAE VIP Concierge",
        "sample_text": "أهلاً وسهلاً بك في خدمة كولبيرد المتميزة. معك فاطمة، يسعدني الترحيب بك ومساعدتك في كافة استفساراتك.",
        "tags": [
            "Luxury & VIP",
            "Arabic",
            "Emirati / Gulf"
        ],
        "stability": 0.82,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Young Adult",
        "traits": [
            "Prestigious",
            "Warm Gulf",
            "Emirati VIP"
        ],
        "badge": "👑 UAE Concierge",
        "avatar_emoji": "🧕",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.1,
        "rate": 0.96,
        "sample": "أهلاً وسهلاً بك في خدمة كولبيرد المتميزة. معك فاطمة، يسعدني الترحيب بك ومساعدتك في كافة استفساراتك.",
        "recommended": "UAE VIP Concierge",
        "similarity": 0.88
    },
    {
        "id": "omar",
        "name": "Omar (عمر)",
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
        "gender": "Male",
        "accent": "Saudi / Khaleeji",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "category": "Technical",
        "description": "Articulate Saudi tone specialized in automotive diagnostics, spare parts, and fleet.",
        "recommended_for": "Fleet & Diagnostics",
        "sample_text": "أهلاً بك، معك المهندس عمر من الدعم الفني لأسطول المركبات. سأتحقق فوراً من حالة فحص سيارتك والضمان.",
        "tags": [
            "Technical",
            "Arabic",
            "Saudi / Khaleeji"
        ],
        "stability": 0.78,
        "similarity_boost": 0.82,
        "speed": 1.0,
        "age": "Middle Aged",
        "traits": [
            "Technical",
            "Analytical",
            "Fleet Diagnostics"
        ],
        "badge": "★ 4.9 · Auto Engineer",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.82,
        "rate": 1.02,
        "sample": "أهلاً بك، معك المهندس عمر من الدعم الفني لأسطول المركبات. سأتحقق فوراً من حالة فحص سيارتك والضمان.",
        "recommended": "Fleet & Diagnostics",
        "similarity": 0.82
    },
    {
        "id": "laila",
        "name": "Laila (ليلى)",
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
        "gender": "Female",
        "accent": "Emirati / Gulf",
        "language": "Arabic",
        "lang_code": "ar-AE",
        "flag": "🇦🇪",
        "category": "Customer Support",
        "description": "Empathetic, clear, and reassuring Gulf customer care representative.",
        "recommended_for": "Tier-1 Customer Helpdesk",
        "sample_text": "مرحباً، معك ليلى من خدمة العملاء. يسعدني مساعدتك في تأكيد أو تعديل موعد الصيانة الخاص بك.",
        "tags": [
            "Customer Support",
            "Arabic",
            "Emirati / Gulf"
        ],
        "stability": 0.75,
        "similarity_boost": 0.8,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Empathetic",
            "Clear",
            "Helpdesk Care"
        ],
        "badge": "★ 4.8 · Customer Desk",
        "avatar_emoji": "🧕",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.06,
        "rate": 1.0,
        "sample": "مرحباً، معك ليلى من خدمة العملاء. يسعدني مساعدتك في تأكيد أو تعديل موعد الصيانة الخاص بك.",
        "recommended": "Tier-1 Customer Helpdesk",
        "similarity": 0.8
    },
    {
        "id": "zayd",
        "name": "Zayd (زيد)",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Egyptian / Pan-Arab",
        "language": "Arabic",
        "lang_code": "ar-EG",
        "flag": "🇪🇬",
        "category": "Customer Support",
        "description": "Clear, conversational, and energetic Modern Standard Arabic with Egyptian warmth.",
        "recommended_for": "Pan-Arab Support & Retail",
        "sample_text": "أهلاً بحضرتك! أنا زيد من كولبيرد. تحت أمرك في أي استفسار بخصوص خدماتنا أو استرداد المدفوعات.",
        "tags": [
            "Customer Support",
            "Arabic",
            "Egyptian / Pan-Arab"
        ],
        "stability": 0.74,
        "similarity_boost": 0.8,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Conversational",
            "Energetic",
            "Pan-Arab Retail"
        ],
        "badge": "🔥 Fast Retail",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.94,
        "rate": 1.04,
        "sample": "أهلاً بحضرتك! أنا زيد من كولبيرد. تحت أمرك في أي استفسار بخصوص خدماتنا أو استرداد المدفوعات.",
        "recommended": "Pan-Arab Support & Retail",
        "similarity": 0.8
    },
    {
        "id": "nour",
        "name": "Nour (نور)",
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
        "gender": "Female",
        "accent": "Levantine / GCC",
        "language": "Arabic",
        "lang_code": "ar-SA",
        "flag": "🇸🇦",
        "category": "Healthcare",
        "description": "Gentle, clinical, and reassuring tone. Ideal for medical intake and appointments.",
        "recommended_for": "Healthcare & Clinic Desk",
        "sample_text": "أهلاً وسهلاً، معك نور من العيادات المعتمدة. كيف يمكنني التنسيق لك لحجز الموعد الطبي؟",
        "tags": [
            "Healthcare",
            "Arabic",
            "Levantine / GCC"
        ],
        "stability": 0.8,
        "similarity_boost": 0.86,
        "speed": 0.97,
        "age": "Young Adult",
        "traits": [
            "Gentle",
            "Clinical",
            "Healthcare Intake"
        ],
        "badge": "🩺 Clinic Desk",
        "avatar_emoji": "👩‍⚕️",
        "theme_color": "#ec4899",
        "theme_bg": "rgba(236, 72, 153, 0.12)",
        "theme_border": "rgba(236, 72, 153, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #be185d 0%, #ec4899 100%)",
        "category_icon": "🩺",
        "pitch": 1.12,
        "rate": 0.96,
        "sample": "أهلاً وسهلاً، معك نور من العيادات المعتمدة. كيف يمكنني التنسيق لك لحجز الموعد الطبي؟",
        "recommended": "Healthcare & Clinic Desk",
        "similarity": 0.86
    },
    {
        "id": "priya",
        "name": "Priya (प्रिया)",
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
        "gender": "Female",
        "accent": "Indian / Delhi",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "category": "Customer Support",
        "description": "Sweet, highly articulate, polite Hindi with natural Hinglish code-switching.",
        "recommended_for": "Indian Customer Support",
        "sample_text": "नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?",
        "tags": [
            "Customer Support",
            "Hindi",
            "Indian / Delhi"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Sweet",
            "Bilingual",
            "Delhi CX"
        ],
        "badge": "★ 5.0 · Top Indian CX",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.12,
        "rate": 1.02,
        "sample": "नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक। आज मैं आपके वाहन की सर्विस या वारंटी में क्या सहायता कर सकती हूँ?",
        "recommended": "Indian Customer Support",
        "similarity": 0.84
    },
    {
        "id": "aarav",
        "name": "Aarav (आरव)",
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
        "gender": "Male",
        "accent": "Indian / Mumbai",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "category": "Dispatch",
        "description": "Fast-paced, confident Mumbai cadence. Ideal for delivery logistics and rapid roadside dispatch.",
        "recommended_for": "Logistics & Dispatch",
        "sample_text": "नमस्ते, मैं आरव बोल रहा हूँ कॉलबर्ड डिस्पैच से। आपकी गाड़ी की लोकेशन क्या है, हम तुरंत मदद भेज रहे हैं।",
        "tags": [
            "Dispatch",
            "Hindi",
            "Indian / Mumbai"
        ],
        "stability": 0.72,
        "similarity_boost": 0.78,
        "speed": 1.08,
        "age": "Dynamic",
        "traits": [
            "Fast-paced",
            "Street-smart",
            "Mumbai Logistics"
        ],
        "badge": "🔥 Rapid Dispatch",
        "avatar_emoji": "🛵",
        "theme_color": "#f97316",
        "theme_bg": "rgba(249, 115, 22, 0.12)",
        "theme_border": "rgba(249, 115, 22, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "category_icon": "🚨",
        "pitch": 0.88,
        "rate": 1.14,
        "sample": "नमस्ते, मैं आरव बोल रहा हूँ कॉलबर्ड डिस्पैच से। आपकी गाड़ी की लोकेशन क्या है, हम तुरंत मदद भेज रहे हैं।",
        "recommended": "Logistics & Dispatch",
        "similarity": 0.78
    },
    {
        "id": "ananya",
        "name": "Ananya (अनन्या)",
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
        "gender": "Female",
        "accent": "Indian / Bengaluru",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "category": "Technical",
        "description": "Crisp, modern tech-savvy accent. Tailored for software, IT support, and diagnostics.",
        "recommended_for": "Tech Support & IT Desk",
        "sample_text": "हेलो, मैं अनन्या हूँ। मैंने आपके सिस्टम के डायग्नोस्टिक्स चेक कर लिए हैं। आइए इस समस्या को ठीक करते हैं।",
        "tags": [
            "Technical",
            "Hindi",
            "Indian / Bengaluru"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Crisp",
            "Tech-savvy",
            "Bengaluru IT Desk"
        ],
        "badge": "★ 4.9 · Tech Lead",
        "avatar_emoji": "👩‍💻",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 1.06,
        "rate": 1.02,
        "sample": "हेलो, मैं अनन्या हूँ। मैंने आपके सिस्टम के डायग्नोस्टिक्स चेक कर लिए हैं। आइए इस समस्या को ठीक करते हैं।",
        "recommended": "Tech Support & IT Desk",
        "similarity": 0.82
    },
    {
        "id": "vikram",
        "name": "Vikram (विक्रम)",
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
        "gender": "Male",
        "accent": "Indian / Delhi",
        "language": "Hindi",
        "lang_code": "hi-IN",
        "flag": "🇮🇳",
        "category": "Financial",
        "description": "Mature, authoritative, and trustworthy voice. Specialized for banking and KYC verifications.",
        "recommended_for": "Banking & Financial Services",
        "sample_text": "नमस्कार, मैं विक्रम हूँ कॉलबर्ड सत्यापन डेस्क से। आपकी सुरक्षा के लिए हम इस ट्रांज़ैक्शन को वेरीफाई करेंगे।",
        "tags": [
            "Financial",
            "Hindi",
            "Indian / Delhi"
        ],
        "stability": 0.82,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Mature",
        "traits": [
            "Authoritative",
            "Mature",
            "Banking & KYC"
        ],
        "badge": "🏛️ Banking Trust",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#8b5cf6",
        "theme_bg": "rgba(139, 92, 246, 0.12)",
        "theme_border": "rgba(139, 92, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #6d28d9 0%, #8b5cf6 100%)",
        "category_icon": "🏛️",
        "pitch": 0.8,
        "rate": 0.96,
        "sample": "नमस्कार, मैं विक्रम हूँ कॉलबर्ड सत्यापन डेस्क से। आपकी सुरक्षा के लिए हम इस ट्रांज़ैक्शन को वेरीफाई करेंगे।",
        "recommended": "Banking & Financial Services",
        "similarity": 0.88
    },
    {
        "id": "mateo",
        "name": "Mateo",
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
        "gender": "Male",
        "accent": "Castilian Spanish",
        "language": "Spanish",
        "lang_code": "es-ES",
        "flag": "🇪🇸",
        "category": "Executive Advisor",
        "description": "Formal, cultured Castilian Spanish. Projects institutional trust and authority.",
        "recommended_for": "European Enterprise",
        "sample_text": "Buenos días. Le atiende Mateo de Callbird España. Estoy a su entera disposición para gestionar sus requerimientos.",
        "tags": [
            "Executive Advisor",
            "Spanish",
            "Castilian Spanish"
        ],
        "stability": 0.8,
        "similarity_boost": 0.86,
        "speed": 0.98,
        "age": "Mature",
        "traits": [
            "Cultured",
            "Formal",
            "Madrid Enterprise"
        ],
        "badge": "★ 4.9 · Spanish B2B",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.86,
        "rate": 0.98,
        "sample": "Buenos días. Le atiende Mateo de Callbird España. Estoy a su entera disposición para gestionar sus requerimientos.",
        "recommended": "European Enterprise",
        "similarity": 0.86
    },
    {
        "id": "sofia",
        "name": "Sofía",
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
        "gender": "Female",
        "accent": "Mexican Spanish",
        "language": "Spanish",
        "lang_code": "es-MX",
        "flag": "🇲🇽",
        "category": "Customer Support",
        "description": "Warm, welcoming Latin American Spanish with crisp diction and friendly empathy.",
        "recommended_for": "Latin America Tier-1 Support",
        "sample_text": "¡Hola! Qué gusto saludarte. Soy Sofía de atención a clientes Callbird. ¿En qué puedo apoyarte con tu servicio hoy?",
        "tags": [
            "Customer Support",
            "Spanish",
            "Mexican Spanish"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Warm",
            "Welcoming",
            "Mexico CX"
        ],
        "badge": "★ 4.9 · Tier-1 Care",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.08,
        "rate": 1.02,
        "sample": "¡Hola! Qué gusto saludarte. Soy Sofía de atención a clientes Callbird. ¿En qué puedo apoyarte con tu servicio hoy?",
        "recommended": "Latin America Tier-1 Support",
        "similarity": 0.82
    },
    {
        "id": "diego",
        "name": "Diego",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Mexican Spanish",
        "language": "Spanish",
        "lang_code": "es-MX",
        "flag": "🇲🇽",
        "category": "Technical",
        "description": "Practical, clear, and reassuring automotive specialist for fleet and workshop repairs.",
        "recommended_for": "Automotive & Fleet Care",
        "sample_text": "Hola, soy Diego del taller de servicio Callbird. Revisemos el estado de la batería y la garantía de tu unidad.",
        "tags": [
            "Technical",
            "Spanish",
            "Mexican Spanish"
        ],
        "stability": 0.74,
        "similarity_boost": 0.8,
        "speed": 1.04,
        "age": "Middle Aged",
        "traits": [
            "Practical",
            "Automotive",
            "Workshop Fleet"
        ],
        "badge": "★ 4.8 · Master Tech",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.88,
        "rate": 1.04,
        "sample": "Hola, soy Diego del taller de servicio Callbird. Revisemos el estado de la batería y la garantía de tu unidad.",
        "recommended": "Automotive & Fleet Care",
        "similarity": 0.8
    },
    {
        "id": "valentina",
        "name": "Valentina",
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
        "gender": "Female",
        "accent": "Colombian Spanish",
        "language": "Spanish",
        "lang_code": "es-CO",
        "flag": "🇨🇴",
        "category": "Healthcare",
        "description": "Gentle, neutral, and exceptionally clear Latin American pronunciation.",
        "recommended_for": "Healthcare & Inbound",
        "sample_text": "Bienvenido a la línea de atención. Mi nombre es Valentina. Con gusto le ayudo a coordinar su cita médica.",
        "tags": [
            "Healthcare",
            "Spanish",
            "Colombian Spanish"
        ],
        "stability": 0.78,
        "similarity_boost": 0.85,
        "speed": 0.98,
        "age": "Young Adult",
        "traits": [
            "Neutral",
            "Gentle",
            "Clinical Care"
        ],
        "badge": "🩺 Health Desk",
        "avatar_emoji": "👩‍⚕️",
        "theme_color": "#ec4899",
        "theme_bg": "rgba(236, 72, 153, 0.12)",
        "theme_border": "rgba(236, 72, 153, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #be185d 0%, #ec4899 100%)",
        "category_icon": "🩺",
        "pitch": 1.1,
        "rate": 0.98,
        "sample": "Bienvenido a la línea de atención. Mi nombre es Valentina. Con gusto le ayudo a coordinar su cita médica.",
        "recommended": "Healthcare & Inbound",
        "similarity": 0.85
    },
    {
        "id": "carlos",
        "name": "Carlos",
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
        "gender": "Male",
        "accent": "US Bilingual Spanish",
        "language": "Spanish",
        "lang_code": "es-US",
        "flag": "🇺🇸",
        "category": "Dispatch",
        "description": "Natural bilingual voice for North American Hispanic customer service and emergency roadside.",
        "recommended_for": "Bilingual Emergency Dispatch",
        "sample_text": "Hola, habla Carlos de asistencia vial de Callbird. Indíqueme su ubicación para enviar la grúa de inmediato.",
        "tags": [
            "Dispatch",
            "Spanish",
            "US Bilingual Spanish"
        ],
        "stability": 0.7,
        "similarity_boost": 0.76,
        "speed": 1.06,
        "age": "Dynamic",
        "traits": [
            "Bilingual",
            "Urgent",
            "US Roadside"
        ],
        "badge": "🔥 Bilingual Dispatch",
        "avatar_emoji": "👨‍🚒",
        "theme_color": "#f97316",
        "theme_bg": "rgba(249, 115, 22, 0.12)",
        "theme_border": "rgba(249, 115, 22, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "category_icon": "🚨",
        "pitch": 0.9,
        "rate": 1.1,
        "sample": "Hola, habla Carlos de asistencia vial de Callbird. Indíqueme su ubicación para enviar la grúa de inmediato.",
        "recommended": "Bilingual Emergency Dispatch",
        "similarity": 0.76
    },
    {
        "id": "camille",
        "name": "Camille",
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
        "gender": "Female",
        "accent": "Parisian French",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "category": "Luxury & VIP",
        "description": "Elegant, poised Parisian French. High-end concierge, fragrance, luxury automotive.",
        "recommended_for": "Luxury Concierge & VIP",
        "sample_text": "Bonjour et bienvenue chez Callbird Concierge. Je m'appelle Camille. Comment puis-je sublimer votre expérience aujourd'hui ?",
        "tags": [
            "Luxury & VIP",
            "French",
            "Parisian French"
        ],
        "stability": 0.84,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Young Adult",
        "traits": [
            "Elegant",
            "Poised",
            "Paris VIP"
        ],
        "badge": "👑 Luxury Concierge",
        "avatar_emoji": "👒",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.08,
        "rate": 0.96,
        "sample": "Bonjour et bienvenue chez Callbird Concierge. Je m'appelle Camille. Comment puis-je sublimer votre expérience aujourd'hui ?",
        "recommended": "Luxury Concierge & VIP",
        "similarity": 0.88
    },
    {
        "id": "antoine",
        "name": "Antoine",
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
        "gender": "Male",
        "accent": "French",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "category": "Executive Advisor",
        "description": "Refined, articulate corporate French. Exceptional for legal and corporate consultations.",
        "recommended_for": "Corporate & Legal Relations",
        "sample_text": "Bonjour. Antoine à votre écoute pour Callbird Solutions. Examinons ensemble votre dossier et vos garanties.",
        "tags": [
            "Executive Advisor",
            "French",
            "French"
        ],
        "stability": 0.82,
        "similarity_boost": 0.86,
        "speed": 0.98,
        "age": "Middle Aged",
        "traits": [
            "Refined",
            "Articulate",
            "Legal & Corporate"
        ],
        "badge": "★ 4.9 · Corporate Desk",
        "avatar_emoji": "👨‍⚖️",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.84,
        "rate": 0.98,
        "sample": "Bonjour. Antoine à votre écoute pour Callbird Solutions. Examinons ensemble votre dossier et vos garanties.",
        "recommended": "Corporate & Legal Relations",
        "similarity": 0.86
    },
    {
        "id": "juliette",
        "name": "Juliette",
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
        "gender": "Female",
        "accent": "Quebecois French",
        "language": "French",
        "lang_code": "fr-CA",
        "flag": "🇨🇦",
        "category": "Customer Support",
        "description": "Energetic, warm Canadian French for bilingual enterprise helpdesks.",
        "recommended_for": "North American French Support",
        "sample_text": "Bonjour! Ici Juliette du service à la clientèle Callbird. C'est un plaisir de vous aider avec votre réservation.",
        "tags": [
            "Customer Support",
            "French",
            "Quebecois French"
        ],
        "stability": 0.75,
        "similarity_boost": 0.8,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Energetic",
            "Canadian",
            "Quebec Inbound"
        ],
        "badge": "★ 4.8 · Quebec Support",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.06,
        "rate": 1.02,
        "sample": "Bonjour! Ici Juliette du service à la clientèle Callbird. C'est un plaisir de vous aider avec votre réservation.",
        "recommended": "North American French Support",
        "similarity": 0.8
    },
    {
        "id": "etienne",
        "name": "Étienne",
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
        "gender": "Male",
        "accent": "French",
        "language": "French",
        "lang_code": "fr-FR",
        "flag": "🇫🇷",
        "category": "Technical",
        "description": "Technical precision, calm and analytical. Diagnostic inspections and engineering helpdesks.",
        "recommended_for": "Engineering & Telemetry",
        "sample_text": "Bonjour, ici Étienne du support technique flotte. J'ai bien reçu les télémesures de votre véhicule.",
        "tags": [
            "Technical",
            "French",
            "French"
        ],
        "stability": 0.78,
        "similarity_boost": 0.82,
        "speed": 1.0,
        "age": "Middle Aged",
        "traits": [
            "Analytical",
            "Engineering",
            "Telemetry"
        ],
        "badge": "⚙️ Fleet Diagnostic",
        "avatar_emoji": "👨‍💻",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.88,
        "rate": 1.0,
        "sample": "Bonjour, ici Étienne du support technique flotte. J'ai bien reçu les télémesures de votre véhicule.",
        "recommended": "Engineering & Telemetry",
        "similarity": 0.82
    },
    {
        "id": "hans",
        "name": "Hans",
        "elevenlabs_id": "g5CIjZEefAph4nJUwfWv",
        "gender": "Male",
        "accent": "German / Hochdeutsch",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "category": "Technical",
        "description": "Precise, calm, engineered Hochdeutsch. Definitive authority for German automotive OEM support.",
        "recommended_for": "German OEM & Fleet",
        "sample_text": "Guten Tag! Hier spricht Hans vom Callbird Automobil-Service. Ich prüfe umgehend Ihren Garantie- und Inspektionsstatus.",
        "tags": [
            "Technical",
            "German",
            "German / Hochdeutsch"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Mature",
        "traits": [
            "Engineered",
            "Hochdeutsch",
            "German OEM"
        ],
        "badge": "⚡ 24kHz OEM Audio",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.84,
        "rate": 0.98,
        "sample": "Guten Tag! Hier spricht Hans vom Callbird Automobil-Service. Ich prüfe umgehend Ihren Garantie- und Inspektionsstatus.",
        "recommended": "German OEM & Fleet",
        "similarity": 0.85
    },
    {
        "id": "greta",
        "name": "Greta",
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
        "gender": "Female",
        "accent": "German / Berlin",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "category": "Customer Support",
        "description": "Clear, polite, and efficient German. Tailored for enterprise B2B inbound support.",
        "recommended_for": "Enterprise Customer Care",
        "sample_text": "Guten Tag, mein Name ist Greta vom Callbird Kundenservice. Wie kann ich Ihnen heute bei Ihrer Buchung behilflich sein?",
        "tags": [
            "Customer Support",
            "German",
            "German / Berlin"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Efficient",
            "Crisp",
            "Berlin Enterprise"
        ],
        "badge": "★ 4.9 · B2B Inbound",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.06,
        "rate": 1.0,
        "sample": "Guten Tag, mein Name ist Greta vom Callbird Kundenservice. Wie kann ich Ihnen heute bei Ihrer Buchung behilflich sein?",
        "recommended": "Enterprise Customer Care",
        "similarity": 0.84
    },
    {
        "id": "lukas",
        "name": "Lukas",
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
        "gender": "Male",
        "accent": "German / Frankfurt",
        "language": "German",
        "lang_code": "de-DE",
        "flag": "🇩🇪",
        "category": "Financial",
        "description": "Confident, sober, and business-focused tone. Corporate banking and compliance.",
        "recommended_for": "Banking & Corporate Desk",
        "sample_text": "Guten Tag, Lukas mein Name von Callbird Financial Services. Lassen Sie uns die Transaktionsdetails verifizieren.",
        "tags": [
            "Financial",
            "German",
            "German / Frankfurt"
        ],
        "stability": 0.82,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Middle Aged",
        "traits": [
            "Confident",
            "Sober",
            "Frankfurt Banking"
        ],
        "badge": "🏛️ Corporate Banking",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#8b5cf6",
        "theme_bg": "rgba(139, 92, 246, 0.12)",
        "theme_border": "rgba(139, 92, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #6d28d9 0%, #8b5cf6 100%)",
        "category_icon": "🏛️",
        "pitch": 0.82,
        "rate": 0.96,
        "sample": "Guten Tag, Lukas mein Name von Callbird Financial Services. Lassen Sie uns die Transaktionsdetails verifizieren.",
        "recommended": "Banking & Corporate Desk",
        "similarity": 0.88
    },
    {
        "id": "heidi",
        "name": "Heidi",
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
        "gender": "Female",
        "accent": "Swiss German",
        "language": "German",
        "lang_code": "de-CH",
        "flag": "🇨🇭",
        "category": "Luxury & VIP",
        "description": "Warm, welcoming Swiss multilingual tone. Private banking and Swiss hospitality.",
        "recommended_for": "Swiss Private Banking",
        "sample_text": "Grüezi und herzlich willkommen bei Callbird. Mein Name ist Heidi. Wie darf ich Sie heute unterstützen?",
        "tags": [
            "Luxury & VIP",
            "German",
            "Swiss German"
        ],
        "stability": 0.84,
        "similarity_boost": 0.88,
        "speed": 0.96,
        "age": "Young Adult",
        "traits": [
            "Swiss",
            "Multilingual",
            "Private Banking"
        ],
        "badge": "👑 Swiss Private",
        "avatar_emoji": "🏔️",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.1,
        "rate": 0.95,
        "sample": "Grüezi und herzlich willkommen bei Callbird. Mein Name ist Heidi. Wie darf ich Sie heute unterstützen?",
        "recommended": "Swiss Private Banking",
        "similarity": 0.88
    },
    {
        "id": "gianna",
        "name": "Gianna",
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
        "gender": "Female",
        "accent": "Milanese Italian",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "category": "Luxury & VIP",
        "description": "Chic, rhythmic, and sophisticated Italian. Perfect for luxury automotive and fashion.",
        "recommended_for": "Italian Luxury Concierge",
        "sample_text": "Buongiorno e benvenuti a Callbird Concierge. Sono Gianna. È un vero piacere assistervi nella gestione del vostro veicolo.",
        "tags": [
            "Luxury & VIP",
            "Italian",
            "Milanese Italian"
        ],
        "stability": 0.82,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Young Adult",
        "traits": [
            "Chic",
            "Sophisticated",
            "Milanese Luxury"
        ],
        "badge": "👑 Italian Luxury",
        "avatar_emoji": "👠",
        "theme_color": "#f59e0b",
        "theme_bg": "rgba(245, 158, 11, 0.12)",
        "theme_border": "rgba(245, 158, 11, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #b45309 0%, #f59e0b 100%)",
        "category_icon": "👑",
        "pitch": 1.1,
        "rate": 0.98,
        "sample": "Buongiorno e benvenuti a Callbird Concierge. Sono Gianna. È un vero piacere assistervi nella gestione del vostro veicolo.",
        "recommended": "Italian Luxury Concierge",
        "similarity": 0.88
    },
    {
        "id": "lorenzo",
        "name": "Lorenzo",
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
        "gender": "Male",
        "accent": "Italian / Rome",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "category": "Customer Support",
        "description": "Warm, articulate, and conversational Roman Italian for inbound customer care.",
        "recommended_for": "Customer Support Tier-1",
        "sample_text": "Buongiorno! Mi chiamo Lorenzo dell'assistenza clienti Callbird. Come posso esserle utile oggi con il suo appuntamento?",
        "tags": [
            "Customer Support",
            "Italian",
            "Italian / Rome"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Warm",
            "Conversational",
            "Roman Care"
        ],
        "badge": "★ 4.8 · Inbound Pro",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.92,
        "rate": 1.02,
        "sample": "Buongiorno! Mi chiamo Lorenzo dell'assistenza clienti Callbird. Come posso esserle utile oggi con il suo appuntamento?",
        "recommended": "Customer Support Tier-1",
        "similarity": 0.82
    },
    {
        "id": "matteo_it",
        "name": "Matteo",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Italian / Turin",
        "language": "Italian",
        "lang_code": "it-IT",
        "flag": "🇮🇹",
        "category": "Technical",
        "description": "Direct, technical Italian. Great for automotive engineering and industrial machinery.",
        "recommended_for": "Industrial Machinery & Auto",
        "sample_text": "Salve, sono Matteo dell'ufficio tecnico. Ho verificato la telemetria della vettura e la copertura della garanzia.",
        "tags": [
            "Technical",
            "Italian",
            "Italian / Turin"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Middle Aged",
        "traits": [
            "Technical",
            "Direct",
            "Turin Machinery"
        ],
        "badge": "⚙️ Industrial Tech",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.84,
        "rate": 1.0,
        "sample": "Salve, sono Matteo dell'ufficio tecnico. Ho verificato la telemetria della vettura e la copertura della garanzia.",
        "recommended": "Industrial Machinery & Auto",
        "similarity": 0.84
    },
    {
        "id": "kenji",
        "name": "Kenji (健二)",
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
        "gender": "Male",
        "accent": "Japanese / Tokyo",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "category": "Executive Advisor",
        "description": "Formal, respectful Keigo Japanese. Projects corporate dignity and institutional precision.",
        "recommended_for": "Corporate Business Desk",
        "sample_text": "お電話ありがとうございます。コールバード・エグゼクティブデスクの健二と申します。本日のご用件を承ります。",
        "tags": [
            "Executive Advisor",
            "Japanese",
            "Japanese / Tokyo"
        ],
        "stability": 0.85,
        "similarity_boost": 0.9,
        "speed": 0.98,
        "age": "Senior",
        "traits": [
            "Formal Keigo",
            "Dignified",
            "Tokyo Boardroom"
        ],
        "badge": "★ 5.0 · Executive Desk",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.82,
        "rate": 0.96,
        "sample": "お電話ありがとうございます。コールバード・エグゼクティブデスクの健二と申します。本日のご用件を承ります。",
        "recommended": "Corporate Business Desk",
        "similarity": 0.9
    },
    {
        "id": "sakura",
        "name": "Sakura (さくら)",
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
        "gender": "Female",
        "accent": "Japanese / Tokyo",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "category": "Customer Support",
        "description": "Polite, gentle, and courteous Japanese customer service voice.",
        "recommended_for": "Tier-1 Customer Helpdesk",
        "sample_text": "こんにちは！コールバードカスタマーサポートのさくらです。点検のご予約や保証について、何でもお申し付けください。",
        "tags": [
            "Customer Support",
            "Japanese",
            "Japanese / Tokyo"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Polite",
            "Gentle",
            "Helpdesk Desk"
        ],
        "badge": "🌸 5-Star Hospitality",
        "avatar_emoji": "🌸",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.14,
        "rate": 1.0,
        "sample": "こんにちは！コールバードカスタマーサポートのさくらです。点検のご予約や保証について、何でもお申し付けください。",
        "recommended": "Tier-1 Customer Helpdesk",
        "similarity": 0.85
    },
    {
        "id": "daiki",
        "name": "Daiki (大樹)",
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
        "gender": "Male",
        "accent": "Japanese / Osaka",
        "language": "Japanese",
        "lang_code": "ja-JP",
        "flag": "🇯🇵",
        "category": "Dispatch",
        "description": "Energetic, efficient Japanese for rapid logistics, dispatch, and emergency response.",
        "recommended_for": "Logistics & Quick Dispatch",
        "sample_text": "お世話になっております！コールバード緊急配車デスクの大樹です。迅速にお手配を進めさせていただきます。",
        "tags": [
            "Dispatch",
            "Japanese",
            "Japanese / Osaka"
        ],
        "stability": 0.74,
        "similarity_boost": 0.8,
        "speed": 1.08,
        "age": "Dynamic",
        "traits": [
            "Energetic",
            "Rapid",
            "Osaka Dispatch"
        ],
        "badge": "🔥 Fast Dispatch",
        "avatar_emoji": "🏎️",
        "theme_color": "#f97316",
        "theme_bg": "rgba(249, 115, 22, 0.12)",
        "theme_border": "rgba(249, 115, 22, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #c2410c 0%, #f97316 100%)",
        "category_icon": "🚨",
        "pitch": 0.92,
        "rate": 1.1,
        "sample": "お世話になっております！コールバード緊急配車デスクの大樹です。迅速にお手配を進めさせていただきます。",
        "recommended": "Logistics & Quick Dispatch",
        "similarity": 0.8
    },
    {
        "id": "rodrigo",
        "name": "Rodrigo",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Brazilian / São Paulo",
        "language": "Portuguese",
        "lang_code": "pt-BR",
        "flag": "🇧🇷",
        "category": "Financial",
        "description": "Dynamic, modern Brazilian Portuguese. FinTech, banking, and high-tech startups.",
        "recommended_for": "FinTech & Banking",
        "sample_text": "Olá! Aqui é o Rodrigo do atendimento Callbird. Como posso te ajudar hoje com a sua conta ou agendamento?",
        "tags": [
            "Financial",
            "Portuguese",
            "Brazilian / São Paulo"
        ],
        "stability": 0.75,
        "similarity_boost": 0.8,
        "speed": 1.04,
        "age": "Middle Aged",
        "traits": [
            "Assertive",
            "Banking",
            "FinTech SP"
        ],
        "badge": "🏛️ Brazilian Banking",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#8b5cf6",
        "theme_bg": "rgba(139, 92, 246, 0.12)",
        "theme_border": "rgba(139, 92, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #6d28d9 0%, #8b5cf6 100%)",
        "category_icon": "🏛️",
        "pitch": 0.86,
        "rate": 0.98,
        "sample": "Olá! Aqui é o Rodrigo do atendimento Callbird. Como posso te ajudar hoje com a sua conta ou agendamento?",
        "recommended": "FinTech & Banking",
        "similarity": 0.8
    },
    {
        "id": "camila",
        "name": "Camila",
        "elevenlabs_id": "EXAVITQu4vr4xnSDxMaL",
        "gender": "Female",
        "accent": "Brazilian / Rio",
        "language": "Portuguese",
        "lang_code": "pt-BR",
        "flag": "🇧🇷",
        "category": "Customer Support",
        "description": "Warm, cheerful, and approachable Brazilian Portuguese for customer support.",
        "recommended_for": "Consumer Inbound Support",
        "sample_text": "Oi! Tudo bem? Meu nome é Camila da Callbird. Vai ser um prazer tirar suas dúvidas e confirmar seu atendimento.",
        "tags": [
            "Customer Support",
            "Portuguese",
            "Brazilian / Rio"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Friendly",
            "Melodic",
            "Customer CX"
        ],
        "badge": "★ 4.9 · Support Star",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.08,
        "rate": 1.02,
        "sample": "Oi! Tudo bem? Meu nome é Camila da Callbird. Vai ser um prazer tirar suas dúvidas e confirmar seu atendimento.",
        "recommended": "Consumer Inbound Support",
        "similarity": 0.84
    },
    {
        "id": "duarte",
        "name": "Duarte",
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
        "gender": "Male",
        "accent": "European Portuguese",
        "language": "Portuguese",
        "lang_code": "pt-PT",
        "flag": "🇵🇹",
        "category": "Executive Advisor",
        "description": "Formal, classic European Portuguese. Institutional, legal, and public sector consultations.",
        "recommended_for": "European Portuguese Desk",
        "sample_text": "Bom dia. Fala Duarte dos serviços corporativos da Callbird. Estou inteiramente ao seu dispor para resolver a sua questão.",
        "tags": [
            "Executive Advisor",
            "Portuguese",
            "European Portuguese"
        ],
        "stability": 0.82,
        "similarity_boost": 0.86,
        "speed": 0.98,
        "age": "Mature",
        "traits": [
            "Formal",
            "Diplomatic",
            "Lisbon B2B"
        ],
        "badge": "★ 4.8 · Lisbon Executive",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.84,
        "rate": 0.96,
        "sample": "Bom dia. Fala Duarte dos serviços corporativos da Callbird. Estou inteiramente ao seu dispor para resolver a sua questão.",
        "recommended": "European Portuguese Desk",
        "similarity": 0.86
    },
    {
        "id": "wei",
        "name": "Wei (伟)",
        "elevenlabs_id": "pNInz6obpgDQGcFmaJgB",
        "gender": "Male",
        "accent": "Standard Mandarin",
        "language": "Chinese",
        "lang_code": "zh-CN",
        "flag": "🇨🇳",
        "category": "Executive Advisor",
        "description": "Deep, articulate Standard Mandarin. High-level corporate and automotive client relations.",
        "recommended_for": "Enterprise & VIP Relations",
        "sample_text": "您好，我是Callbird客户顾问小伟。很高兴为您服务，请问有什么可以协助您处理的汽车保养或保修事宜？",
        "tags": [
            "Executive Advisor",
            "Chinese",
            "Standard Mandarin"
        ],
        "stability": 0.84,
        "similarity_boost": 0.88,
        "speed": 0.98,
        "age": "Middle Aged",
        "traits": [
            "Authoritative",
            "Executive",
            "Corporate B2B"
        ],
        "badge": "★ 4.9 · Beijing Boardroom",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 0.84,
        "rate": 0.96,
        "sample": "您好，我是Callbird客户顾问小伟。很高兴为您服务，请问有什么可以协助您处理的汽车保养或保修事宜？",
        "recommended": "Enterprise & VIP Relations",
        "similarity": 0.88
    },
    {
        "id": "lin",
        "name": "Lin (林)",
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
        "gender": "Female",
        "accent": "Standard Mandarin",
        "language": "Chinese",
        "lang_code": "zh-CN",
        "flag": "🇨🇳",
        "category": "Customer Support",
        "description": "Gentle, friendly, and crystal-clear Standard Mandarin for consumer helpdesks.",
        "recommended_for": "Tier-1 Customer Support",
        "sample_text": "您好！欢迎致电Callbird智能客服中心，我是小林。请问您需要预约保养还是查询车辆保修呢？",
        "tags": [
            "Customer Support",
            "Chinese",
            "Standard Mandarin"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Clear",
            "Polite",
            "Shanghai CX"
        ],
        "badge": "★ 4.9 · Helpdesk Benchmark",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.1,
        "rate": 1.0,
        "sample": "您好！欢迎致电Callbird智能客服中心，我是小林。请问您需要预约保养还是查询车辆保修呢？",
        "recommended": "Tier-1 Customer Support",
        "similarity": 0.84
    },
    {
        "id": "chen",
        "name": "Chen (陈)",
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
        "gender": "Male",
        "accent": "Taiwanese Mandarin",
        "language": "Chinese",
        "lang_code": "zh-TW",
        "flag": "🇹🇼",
        "category": "Technical",
        "description": "Polite, clear conversational Mandarin. Tech support and warranty claims processing.",
        "recommended_for": "Technical Support & Claims",
        "sample_text": "您好，我是Callbird技术服务部的陈专员。已为您调取车辆诊断记录，我们立即为您确认保修范围。",
        "tags": [
            "Technical",
            "Chinese",
            "Taiwanese Mandarin"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Technical",
            "Precise",
            "EV Telemetry"
        ],
        "badge": "⚙️ Hardware & EV Tech",
        "avatar_emoji": "👨‍💻",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.9,
        "rate": 1.02,
        "sample": "您好，我是Callbird技术服务部的陈专员。已为您调取车辆诊断记录，我们立即为您确认保修范围。",
        "recommended": "Technical Support & Claims",
        "similarity": 0.82
    },
    {
        "id": "minjun",
        "name": "Min-jun (민준)",
        "elevenlabs_id": "onwK4e9ZLuTAKqWW03F9",
        "gender": "Male",
        "accent": "Korean / Seoul",
        "language": "Korean",
        "lang_code": "ko-KR",
        "flag": "🇰🇷",
        "category": "Technical",
        "description": "High-tech, clear, and modern Seoul Korean. Electronics, battery diagnostics, and auto support.",
        "recommended_for": "High-Tech Diagnostics",
        "sample_text": "안녕하십니까. 콜버드 기술지원팀 민준입니다. 고객님 차량의 배터리 상태 및 보증 내역을 확인해 드리겠습니다.",
        "tags": [
            "Technical",
            "Korean",
            "Korean / Seoul"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Modern",
            "Tech-focused",
            "Diagnostic Pro"
        ],
        "badge": "★ 4.9 · Seoul IT Pro",
        "avatar_emoji": "👨‍💻",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.9,
        "rate": 1.02,
        "sample": "안녕하십니까. 콜버드 기술지원팀 민준입니다. 고객님 차량의 배터리 상태 및 보증 내역을 확인해 드리겠습니다.",
        "recommended": "High-Tech Diagnostics",
        "similarity": 0.85
    },
    {
        "id": "seoyeon",
        "name": "Seo-yeon (서연)",
        "elevenlabs_id": "MF3mGyEYCl7XYWbV9V6O",
        "gender": "Female",
        "accent": "Korean / Seoul",
        "language": "Korean",
        "lang_code": "ko-KR",
        "flag": "🇰🇷",
        "category": "Customer Support",
        "description": "Polite, melodic, and respectful Korean. High-volume inbound customer care.",
        "recommended_for": "Customer Care & Booking",
        "sample_text": "안녕하세요! 콜버드 고객센터 서연입니다. 서비스 예약 변경이나 문의사항을 친절히 안내해 드리겠습니다.",
        "tags": [
            "Customer Support",
            "Korean",
            "Korean / Seoul"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Bright",
            "Courteous",
            "Hospitality"
        ],
        "badge": "★ 4.9 · Premier Service",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.12,
        "rate": 1.0,
        "sample": "안녕하세요! 콜버드 고객센터 서연입니다. 서비스 예약 변경이나 문의사항을 친절히 안내해 드리겠습니다.",
        "recommended": "Customer Care & Booking",
        "similarity": 0.84
    },
    {
        "id": "bram",
        "name": "Bram",
        "elevenlabs_id": "yoZ06aMxZJJ28mfd3POQ",
        "gender": "Male",
        "accent": "Dutch / Amsterdam",
        "language": "Dutch",
        "lang_code": "nl-NL",
        "flag": "🇳🇱",
        "category": "Customer Support",
        "description": "Direct, pragmatic, and friendly Dutch. Customer care, logistics, and service booking.",
        "recommended_for": "Dutch Commercial Support",
        "sample_text": "Goedemorgen! U spreekt met Bram van Callbird klantenservice. Waarmee kan ik u vandaag van dienst zijn?",
        "tags": [
            "Customer Support",
            "Dutch",
            "Dutch / Amsterdam"
        ],
        "stability": 0.76,
        "similarity_boost": 0.8,
        "speed": 1.02,
        "age": "Middle Aged",
        "traits": [
            "Direct",
            "Clear",
            "Amsterdam Inbound"
        ],
        "badge": "★ 4.8 · Dutch B2B",
        "avatar_emoji": "🚲",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.88,
        "rate": 1.02,
        "sample": "Goedemorgen! U spreekt met Bram van Callbird klantenservice. Waarmee kan ik u vandaag van dienst zijn?",
        "recommended": "Dutch Commercial Support",
        "similarity": 0.8
    },
    {
        "id": "anouk",
        "name": "Anouk",
        "elevenlabs_id": "XB0fDUnXU5powFXDhCwa",
        "gender": "Female",
        "accent": "Dutch / Rotterdam",
        "language": "Dutch",
        "lang_code": "nl-NL",
        "flag": "🇳🇱",
        "category": "Executive Advisor",
        "description": "Articulate, professional Dutch tone. Corporate fleet and maritime logistics.",
        "recommended_for": "Fleet & Logistics Desk",
        "sample_text": "Hallo, mijn naam is Anouk van Callbird Fleet Management. Laten we uw onderhoudsplanning doornemen.",
        "tags": [
            "Executive Advisor",
            "Dutch",
            "Dutch / Rotterdam"
        ],
        "stability": 0.8,
        "similarity_boost": 0.85,
        "speed": 1.0,
        "age": "Mature",
        "traits": [
            "Cultured",
            "Executive",
            "Logistics & Trade"
        ],
        "badge": "★ 4.9 · Rotterdam Executive",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#3b82f6",
        "theme_bg": "rgba(59, 130, 246, 0.12)",
        "theme_border": "rgba(59, 130, 246, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%)",
        "category_icon": "👔",
        "pitch": 1.04,
        "rate": 0.96,
        "sample": "Hallo, mijn naam is Anouk van Callbird Fleet Management. Laten we uw onderhoudsplanning doornemen.",
        "recommended": "Fleet & Logistics Desk",
        "similarity": 0.85
    },
    {
        "id": "emre",
        "name": "Emre",
        "elevenlabs_id": "AZnzlk1XvdvUeBnXmlld",
        "gender": "Male",
        "accent": "Turkish / Istanbul",
        "language": "Turkish",
        "lang_code": "tr-TR",
        "flag": "🇹🇷",
        "category": "Customer Support",
        "description": "Warm, welcoming, and energetic Turkish. Automotive, travel, and retail service.",
        "recommended_for": "Automotive & Travel Desk",
        "sample_text": "Merhaba! Ben Emre, Callbird müşteri danışmanınız. Bugün araç servisiniz veya garantiniz konusunda nasıl yardımcı olabilirim?",
        "tags": [
            "Customer Support",
            "Turkish",
            "Turkish / Istanbul"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Dynamic",
            "Warm",
            "Retail Operations"
        ],
        "badge": "🔥 Istanbul Fast Support",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.92,
        "rate": 1.04,
        "sample": "Merhaba! Ben Emre, Callbird müşteri danışmanınız. Bugün araç servisiniz veya garantiniz konusunda nasıl yardımcı olabilirim?",
        "recommended": "Automotive & Travel Desk",
        "similarity": 0.82
    },
    {
        "id": "elif",
        "name": "Elif",
        "elevenlabs_id": "piTKgcLEGmPE4e6mEKli",
        "gender": "Female",
        "accent": "Turkish / Ankara",
        "language": "Turkish",
        "lang_code": "tr-TR",
        "flag": "🇹🇷",
        "category": "Customer Support",
        "description": "Polite, clear, and helpful Turkish customer service representative.",
        "recommended_for": "Customer Support Tier-1",
        "sample_text": "İyi günler, Callbird destek hattına hoş geldiniz. Ben Elif. Randevu değişikliklerinizi hemen gerçekleştirebilirim.",
        "tags": [
            "Customer Support",
            "Turkish",
            "Turkish / Ankara"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Gentle",
            "Helpful",
            "Customer Loyalty"
        ],
        "badge": "★ 4.9 · Customer Desk",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.1,
        "rate": 1.0,
        "sample": "İyi günler, Callbird destek hattına hoş geldiniz. Ben Elif. Randevu değişikliklerinizi hemen gerçekleştirebilirim.",
        "recommended": "Customer Support Tier-1",
        "similarity": 0.84
    },
    {
        "id": "dmitry",
        "name": "Dmitry (Дмитрий)",
        "elevenlabs_id": "TxGEqnHWrfWFTfGW9XjX",
        "gender": "Male",
        "accent": "Russian",
        "language": "Russian",
        "lang_code": "ru-RU",
        "flag": "🌐",
        "category": "Technical",
        "description": "Calm, analytical, and authoritative Russian. Automotive telematics and engineering support.",
        "recommended_for": "Telematics & Technical Support",
        "sample_text": "Здравствуйте. Меня зовут Дмитрий, специалист технической поддержки Callbird. Готов проверить диагностику вашего автомобиля.",
        "tags": [
            "Technical",
            "Russian",
            "Russian"
        ],
        "stability": 0.8,
        "similarity_boost": 0.86,
        "speed": 0.98,
        "age": "Middle Aged",
        "traits": [
            "Deep",
            "Technical",
            "Industrial Machinery"
        ],
        "badge": "⚙️ Heavy Equipment Pro",
        "avatar_emoji": "👨‍🔧",
        "theme_color": "#06b6d4",
        "theme_bg": "rgba(6, 182, 212, 0.12)",
        "theme_border": "rgba(6, 182, 212, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #0e7490 0%, #06b6d4 100%)",
        "category_icon": "⚙️",
        "pitch": 0.78,
        "rate": 0.96,
        "sample": "Здравствуйте. Меня зовут Дмитрий, специалист технической поддержки Callbird. Готов проверить диагностику вашего автомобиля.",
        "recommended": "Telematics & Technical Support",
        "similarity": 0.86
    },
    {
        "id": "elena_ru",
        "name": "Elena (Елена)",
        "elevenlabs_id": "pMsSTgWluhvC2Y1z7J9D",
        "gender": "Female",
        "accent": "Russian",
        "language": "Russian",
        "lang_code": "ru-RU",
        "flag": "🌐",
        "category": "Customer Support",
        "description": "Polite, professional, and reassuring Russian customer care voice.",
        "recommended_for": "Customer Care & Claims",
        "sample_text": "Добрый день! Вас приветствует служба поддержки Callbird, меня зовут Елена. Чем я могу помочь вам сегодня?",
        "tags": [
            "Customer Support",
            "Russian",
            "Russian"
        ],
        "stability": 0.78,
        "similarity_boost": 0.84,
        "speed": 1.0,
        "age": "Young Adult",
        "traits": [
            "Clear",
            "Articulate",
            "Enterprise Care"
        ],
        "badge": "★ 4.9 · Helpdesk Lead",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.08,
        "rate": 1.0,
        "sample": "Добрый день! Вас приветствует служба поддержки Callbird, меня зовут Елена. Чем я могу помочь вам сегодня?",
        "recommended": "Customer Care & Claims",
        "similarity": 0.84
    },
    {
        "id": "maya",
        "name": "Maya",
        "elevenlabs_id": "ThT5KcBeYPX3keUQqHPh",
        "gender": "Female",
        "accent": "Indian English",
        "language": "English",
        "lang_code": "en-IN",
        "flag": "🇮🇳",
        "category": "Customer Support",
        "description": "Polite, global Indian English accent. International BPO and tech operations center.",
        "recommended_for": "Global Support Desk",
        "sample_text": "Hello! This is Maya from Callbird Global Operations. I am happy to help you with your service booking.",
        "tags": [
            "Customer Support",
            "English",
            "Indian English"
        ],
        "stability": 0.76,
        "similarity_boost": 0.82,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Melodic",
            "Warm",
            "Global CX"
        ],
        "badge": "★ 4.9 · Global Inbound",
        "avatar_emoji": "👩‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 1.06,
        "rate": 1.0,
        "sample": "Hello! This is Maya from Callbird Global Operations. I am happy to help you with your service booking.",
        "recommended": "Global Support Desk",
        "similarity": 0.82
    },
    {
        "id": "liam",
        "name": "Liam",
        "elevenlabs_id": "ErXwobaYiN019PkySvjV",
        "gender": "Male",
        "accent": "Australian",
        "language": "English",
        "lang_code": "en-AU",
        "flag": "🇦🇺",
        "category": "Customer Support",
        "description": "Friendly, relaxed Australian tone. Outstanding for conflict resolution and customer loyalty.",
        "recommended_for": "Customer Loyalty & Retention",
        "sample_text": "Hey there! Liam from Callbird Customer Care. Let's get this sorted out for you in no time.",
        "tags": [
            "Customer Support",
            "English",
            "Australian"
        ],
        "stability": 0.74,
        "similarity_boost": 0.8,
        "speed": 1.02,
        "age": "Young Adult",
        "traits": [
            "Approachable",
            "Energetic",
            "Global Desk"
        ],
        "badge": "★ 4.8 · Inbound Booking",
        "avatar_emoji": "👨‍💼",
        "theme_color": "#10b981",
        "theme_bg": "rgba(16, 185, 129, 0.12)",
        "theme_border": "rgba(16, 185, 129, 0.3)",
        "avatar_bg": "linear-gradient(135deg, #047857 0%, #10b981 100%)",
        "category_icon": "🎧",
        "pitch": 0.94,
        "rate": 1.04,
        "sample": "Hey there! Liam from Callbird Customer Care. Let's get this sorted out for you in no time.",
        "recommended": "Customer Loyalty & Retention",
        "similarity": 0.8
    }
]

# --- Studio Configuration & Post-Call Extraction Endpoints ---

active_studio_config: Dict[str, Any] = {
    "agent_name": "Callbird Voice AI Agent",
    "style_guardrails": "- Always introduce yourself in a friendly and professional manner at the start of each call.\n- Announce clearly that you are an AI assistant and identify as Callbird Auto Support.\n- Utilize a conversational tone throughout your interactions to make users feel comfortable and engaged.\n- Ensure all responses are straightforward and easy to comprehend, sustaining a balance between being comprehensive and concise.\n- Adapt your style to align with the nature of the phone call, be it casual or formal.\n- Stay precise and follow the user's instructions closely, while preserving fluency and the dynamic flow of conversation.\n- Quote stable knowledge source IDs [source_id: KB-XXX] for all technical claims.\n- Never execute financial refunds or appointment modifications without passing through our coded policy engine.",
    "greeting": "Hello! I am your Callbird AI service advisor. How can I help you today?",
    "dialogue_initiator": "ai",
    "voice_provider": "elevenlabs",
    "active_voice": {
        "id": "rachel",
        "name": "Rachel",
        "gender": "Female",
        "accent": "American",
        "category": "Customer Support",
        "stability": 0.75,
        "similarity_boost": 0.85,
        "speed": 1.0,
    },
    "tools_enabled": ["end_call", "reschedule_appointment", "lookup_warranty", "issue_refund"],
    "policy_version": "aftersales-v1.3",
    "post_call_schema": ["call_summary", "customer_intent", "promises_made", "customer_sentiment", "sha256_audit_ref"]
}


@app.get("/api/v1/voice/voices")
def get_voice_catalog() -> List[Dict[str, Any]]:
    """Return catalog of voices dynamically from Voice Registry (Sarvam Bulbul V3, ElevenLabs, Cartesia)."""
    from voice.registry import default_voice_registry
    registry_voices = default_voice_registry.to_catalog_dicts()
    return registry_voices if registry_voices else VOICE_CATALOG_ELEVENLABS


@app.get("/api/v1/voice/providers")
def get_voice_providers() -> Dict[str, Any]:
    """Return list of active TTS providers and telephony capabilities."""
    return {
        "status": "healthy",
        "providers": [
            {
                "id": "sarvam",
                "name": "Sarvam AI (Bulbul V3)",
                "description": "35+ Indic voices, single-pass Hinglish, 8kHz telephony native",
                "formats": ["mulaw_8000", "alaw_8000", "pcm_24000"],
                "status": "active",
            },
            {
                "id": "elevenlabs",
                "name": "ElevenLabs",
                "description": "Premium 24kHz HD studio voices for Global English, German, Arabic, Spanish",
                "formats": ["pcm_24000", "mp3_44100"],
                "status": "active",
            },
            {
                "id": "cartesia",
                "name": "Cartesia Sonic",
                "description": "Ultra-low latency (<100ms TTFB) emergency dispatch & live interruption",
                "formats": ["mulaw_8000", "pcm_24000"],
                "status": "active",
            },
        ],
    }


@app.post("/api/v1/voice/synthesize")
async def synthesize_voice_telephony(req: Dict[str, Any]) -> Dict[str, Any]:
    """Synthesize voice using Sarvam Bulbul V3, ElevenLabs, or Cartesia with citation stripping."""
    import base64
    from voice.tts.manager import default_tts_manager
    voice_id = req.get("voice_id", "priya")
    text = req.get("text", "")
    telephony_native = req.get("telephony_native", True)
    settings = req.get("settings", {})
    
    res = await default_tts_manager.synthesize(
        voice_id=voice_id,
        text=text,
        settings=settings,
        telephony_native=telephony_native,
    )
    return {
        "status": "ok",
        "voice_id": res.voice_id,
        "provider": res.provider,
        "format": res.format.value,
        "sample_rate": res.sample_rate,
        "duration_ms": res.duration_ms,
        "latency_ms": res.latency_ms,
        "consent_ref": res.metadata.get("consent_ref", ""),
        "audio_base64": base64.b64encode(res.audio_bytes).decode("ascii"),
    }


@app.post("/api/v1/voice/voices/select")
def select_agent_voice(req: Dict[str, Any]) -> Dict[str, Any]:
    """Select active voice from Voice Registry and save voice parameters."""
    global active_studio_config
    from voice.registry import default_voice_registry
    voice_id = req.get("voice_id", "priya")
    all_voices = default_voice_registry.to_catalog_dicts() or VOICE_CATALOG_ELEVENLABS
    selected_voice = next((v for v in all_voices if v["id"] == voice_id), all_voices[0])
    
    active_studio_config["active_voice"] = {
        **selected_voice,
        "stability": req.get("stability", selected_voice.get("stability", 0.8)),
        "similarity_boost": req.get("similarity_boost", selected_voice.get("similarity_boost", 0.85)),
        "speed": req.get("speed", selected_voice.get("speed", 1.0)),
    }
    
    audit_ledger.append(
        run_id="voice-select",
        tenant_id="acme-aftersales-auto",
        actor="studio-operator",
        action="agent_voice.update",
        resource_id=f"voice-{voice_id}",
        reason_code="voice_profile_changed",
        policy_version=active_studio_config.get("policy_version", "v1.3"),
        permission="admin",
        idempotency_key=f"idem-voice-{uuid.uuid4().hex[:8]}",
        tool_input_hash=voice_id,
        result=f"Selected {selected_voice['name']} ({selected_voice.get('provider', 'tts')} · {selected_voice.get('category', 'Support')})",
        trace_id=f"trace-voice-{uuid.uuid4().hex[:8]}",
    )
    return {"status": "ok", "active_voice": active_studio_config["active_voice"]}


@app.get("/api/v1/studio/config")
def get_studio_config() -> Dict[str, Any]:
    return active_studio_config


@app.post("/api/v1/studio/config")
def update_studio_config(config_updates: Dict[str, Any]) -> Dict[str, Any]:
    global active_studio_config
    active_studio_config.update(config_updates)
    
    # Audit configuration publication
    audit_ledger.append(
        run_id="studio-config",
        tenant_id="acme-aftersales-auto",
        actor="studio-operator",
        action="agent_config.publish",
        resource_id="agent_v1.3",
        reason_code="guardrails_updated",
        policy_version=active_studio_config.get("policy_version", "v1.3"),
        permission="admin",
        idempotency_key=f"idem-cfg-{uuid.uuid4().hex[:8]}",
        tool_input_hash=str(len(active_studio_config["style_guardrails"])),
        result="published",
        trace_id=f"trace-cfg-{uuid.uuid4().hex[:8]}",
    )
    return {"status": "published", "config": active_studio_config}


class PIIRedactRequest(BaseModel):
    text: str
    mode: Optional[str] = "partial"  # "partial", "label", "hash_token"


@app.post("/api/v1/pii/redact")
def redact_pii_endpoint(req: PIIRedactRequest) -> Dict[str, Any]:
    """Inspect and redact PII entities (credit cards, emails, phones, SSNs, VINs)."""
    from core.pii_redactor import PIIRedactor, RedactionMode
    mode_map = {
        "partial": RedactionMode.MASK_PARTIAL,
        "label": RedactionMode.REPLACE_LABEL,
        "hash_token": RedactionMode.HASH_TOKEN,
    }
    redactor = PIIRedactor(mode=mode_map.get(req.mode or "partial", RedactionMode.MASK_PARTIAL))
    sanitized, spans = redactor.redact(req.text)
    return {
        "original_text": req.text,
        "sanitized_text": sanitized,
        "detected_spans": [
            {
                "type": s.pii_type.value,
                "start": s.start,
                "end": s.end,
                "confidence": s.confidence,
                "masked_value": s.masked_value,
            }
            for s in spans
        ],
        "total_pii_entities": len(spans),
    }


@app.post("/api/v1/studio/extract")
def extract_post_call_data(req: Dict[str, Any]) -> Dict[str, Any]:
    transcript = req.get("transcript", "")
    return {
        "call_summary": "Customer discussed vehicle service and appointment scheduling.",
        "customer_intent": "appointment_reschedule",
        "promises_made": ["Appointment logged for review", "SMS receipt issued"],
        "customer_sentiment": "positive",
        "sha256_audit_ref": audit_ledger.events[-1].event_hash if audit_ledger.events else "GENESIS",
    }


# --- UI Routes ---

@app.get("/", response_class=HTMLResponse)
@app.get("/studio", response_class=HTMLResponse)
def get_studio_ui() -> str:
    ui_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui", "index.html")
    if os.path.exists(ui_path):
        with open(ui_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Studio UI file not found.</h1>"


@app.get("/operator", response_class=HTMLResponse)
def get_operator_workspace() -> str:

    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Operator desk | Callbird</title>
    <style>
        :root {
            --bg-primary: #070b12;
            --bg-secondary: #0e1726;
            --bg-card: #142136;
            --text-primary: #f0fdf4;
            --text-muted: #869ab8;
            --accent-blue: #10b981;
            --accent-emerald: #10b981;
            --accent-mint: #34d399;
            --accent-rose: #ef4444;
            --accent-amber: #f59e0b;
            --border-subtle: #1e304d;
            --font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            background-color: var(--bg-primary);
            color: var(--text-primary);
            font-family: var(--font-family);
            line-height: 1.5;
            padding: 24px;
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 24px;
        }

        .brand-title {
            font-size: 1.4rem;
            font-weight: 700;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .badge-verified {
            background: rgba(16, 185, 129, 0.15);
            color: var(--accent-emerald);
            padding: 4px 10px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.3);
        }

        .controls {
            display: flex;
            gap: 12px;
        }

        button {
            cursor: pointer;
            padding: 8px 16px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.85rem;
            border: none;
            transition: all 0.15s ease;
        }

        .btn-kill {
            background: rgba(239, 68, 68, 0.2);
            color: var(--accent-rose);
            border: 1px solid var(--accent-rose);
        }
        .btn-kill:hover { background: var(--accent-rose); color: #fff; }

        .btn-refresh {
            background: var(--bg-card);
            color: var(--text-primary);
            border: 1px solid var(--border-subtle);
        }
        .btn-refresh:hover { background: var(--border-subtle); }

        .dashboard-grid {
            display: grid;
            grid-template-columns: 1fr 340px;
            gap: 24px;
        }

        .panel {
            background: var(--bg-secondary);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 20px;
        }

        .panel-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
            font-size: 1rem;
            font-weight: 600;
        }

        .approval-card {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            padding: 18px;
            margin-bottom: 16px;
        }

        .approval-card.pending {
            border-left: 4px solid var(--accent-amber);
        }

        .card-row {
            display: flex;
            justify-content: space-between;
            margin-bottom: 8px;
            font-size: 0.85rem;
        }

        .tag-amber {
            background: rgba(245, 158, 11, 0.15);
            color: var(--accent-amber);
            padding: 2px 8px;
            border-radius: 4px;
            font-weight: 600;
        }

        .customer-quote {
            background: rgba(0, 0, 0, 0.25);
            border-left: 2px solid var(--accent-blue);
            padding: 8px 12px;
            font-style: italic;
            font-size: 0.9rem;
            margin: 12px 0;
            color: #d1d5db;
        }

        .diff-box {
            background: #0f1523;
            border: 1px solid var(--border-subtle);
            border-radius: 6px;
            padding: 10px 14px;
            font-family: monospace;
            font-size: 0.82rem;
            margin: 10px 0;
        }

        .btn-approve {
            background: var(--accent-emerald);
            color: #fff;
        }
        .btn-approve:hover { filter: brightness(1.1); }

        .btn-reject {
            background: transparent;
            color: var(--accent-rose);
            border: 1px solid var(--accent-rose);
        }
        .btn-reject:hover { background: rgba(239, 68, 68, 0.15); }

        .quick-test-input {
            width: 100%;
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 6px;
            padding: 10px;
            color: var(--text-primary);
            font-size: 0.85rem;
            margin-bottom: 12px;
            resize: vertical;
        }
        .btn-submit {
            background: var(--accent-blue);
            color: #fff;
            width: 100%;
        }

        /* --- Approval detail & operator feedback --- */
        .detail-row {
            display: flex;
            gap: 12px;
            padding: 4px 0;
            border-bottom: 1px solid rgba(148, 163, 184, 0.1);
            font-family: var(--font, inherit);
            font-size: 0.85rem;
        }
        .detail-row:last-child { border-bottom: none; }
        .detail-label {
            flex: 0 0 130px;
            color: var(--text-muted);
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            padding-top: 2px;
        }
        .detail-value {
            flex: 1;
            color: var(--text-primary);
            overflow-wrap: anywhere;
        }
        .proposed-change {
            background: #0f1523;
            border: 1px solid rgba(16, 185, 129, 0.25);
            border-radius: 8px;
            padding: 12px 14px;
            margin: 10px 0;
        }
        .proposed-change-title {
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #34d399;
            margin-bottom: 6px;
        }
        .approval-actions {
            display: flex;
            gap: 10px;
            margin-top: 14px;
            flex-wrap: wrap;
        }
        .approval-actions button { min-height: 44px; flex: 1 1 140px; }
        #operator-notice {
            display: none;
            margin: 0 0 18px;
            padding: 10px 16px;
            border: 1px solid rgba(16, 185, 129, 0.4);
            border-radius: 8px;
            background: rgba(16, 185, 129, 0.08);
            font-size: 0.85rem;
        }

        @media (max-width: 900px) {
            .dashboard-grid { grid-template-columns: 1fr; }
            .header { flex-direction: column; align-items: flex-start; gap: 12px; }
            .controls { flex-wrap: wrap; }
        }

        @media (max-width: 560px) {
            .app-container { padding: 14px; }
            .detail-row { flex-direction: column; gap: 2px; }
            .detail-label { flex-basis: auto; }
            .controls button { min-height: 44px; }
        }
    </style>
</head>
<body>
    <header>
        <div class="brand-title">
            <span style="color: var(--accent-mint);">🐦</span>
            <span>Callbird</span>
            <span class="badge-verified">Operator desk</span>
            <span class="badge-verified" style="background: rgba(245,158,11,0.12); color: #f59e0b; border-color: rgba(245,158,11,0.3);">DEMO</span>
            <span id="audit-badge" class="badge-verified">SHA-256 Audit: Valid</span>
        </div>
        <div class="controls">
            <a href="/studio" style="text-decoration: none; padding: 8px 14px; background: var(--bg-card); color: var(--text-primary); border: 1px solid var(--border-subtle); border-radius: 6px; font-weight: 600; font-size: 0.85rem; display: inline-flex; align-items: center; gap: 6px;">🎛 Agent Studio</a>
            <a href="/dashboard" style="text-decoration: none; padding: 8px 14px; background: var(--bg-card); color: var(--text-primary); border: 1px solid var(--border-subtle); border-radius: 6px; font-weight: 600; font-size: 0.85rem; display: inline-flex; align-items: center; gap: 6px;">📞 Call Center</a>
            <button class="btn-refresh" onclick="refreshData()">🔄 Refresh Queue</button>
            <button class="btn-kill" onclick="toggleKillSwitch()">🛑 Global Kill Switch</button>
        </div>
    </header>

    <div role="status" style="margin: -4px 0 18px; padding: 10px 16px; border: 1px solid rgba(245,158,11,0.3); background: rgba(245,158,11,0.08); border-radius: 8px; color: #fbbf24; font-size: 0.82rem; text-align: center;">
        Demo environment — sample approvals only. Decisions here do not affect a live account.
    </div>

    <div id="operator-notice" role="status" aria-live="polite"></div>

    <div class="dashboard-grid">
        <div class="panel">
            <div class="panel-header">
                <span>Pending Human Approvals</span>
                <span id="approval-count" style="color: var(--accent-amber);">0 tickets waiting</span>
            </div>
            <div id="approvals-container">
                <p style="color: var(--text-muted); font-size: 0.9rem;">No pending approvals in queue. The agent is autonomously handling low-risk work.</p>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">
                <span>Simulate Support Ticket</span>
            </div>
            <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 12px;">Submit a customer ticket directly into the 7-node LangGraph execution loop:</p>
            <textarea id="ticket-input" class="quick-test-input" rows="4" placeholder="e.g. Move my appointment APT-8801 to Friday FRI-1400"></textarea>
            <button class="btn-submit" onclick="submitTicket()">Submit Ticket to Graph</button>
            
            <div id="submission-result" style="margin-top: 16px; font-size: 0.82rem; font-family: monospace; display: none;"></div>
        </div>
    </div>

    <script>
        function escapeHtml(value) {
            return String(value === null || value === undefined ? '' : value)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;');
        }

        function formatFieldName(key) {
            const spaced = String(key || '')
                .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
                .replace(/[_-]+/g, ' ')
                .trim();
            return spaced ? spaced.charAt(0).toUpperCase() + spaced.slice(1) : 'Field';
        }

        function formatFieldValue(value) {
            if (value === null || value === undefined || value === '') return '—';
            if (typeof value === 'object') {
                return Object.entries(value)
                    .map(([key, nested]) => `${formatFieldName(key)}: ${formatFieldValue(nested)}`)
                    .join(' · ');
            }
            return escapeHtml(value);
        }

        function formatTimestamp(value) {
            if (!value) return 'Not recorded';
            const date = new Date(value);
            return Number.isNaN(date.getTime()) ? escapeHtml(value) : date.toLocaleString();
        }

        function showOperatorNotice(message, isError) {
            const notice = document.getElementById('operator-notice');
            if (!notice) return;
            notice.textContent = message;
            notice.style.display = 'block';
            notice.style.borderColor = isError ? 'rgba(239, 68, 68, 0.4)' : 'rgba(16, 185, 129, 0.4)';
            notice.style.color = isError ? '#fca5a5' : '#6ee7b7';
        }

        async function refreshData() {
            try {
                const res = await fetch('/api/v1/approvals');
                const approvals = await res.json();
                const container = document.getElementById('approvals-container');
                const countBadge = document.getElementById('approval-count');
                
                countBadge.innerText = `${approvals.length} tickets waiting`;

                if (approvals.length === 0) {
                    container.innerHTML = '<p style="color: var(--text-muted); font-size: 0.9rem;">No pending approvals in queue. The agent is autonomously handling low-risk work.</p>';
                    return;
                }

                container.innerHTML = approvals.map(appr => {
                    const action = appr.proposed_action || {};
                    const policy = appr.policy_evaluation || {};
                    const params = action.parameters || {};
                    const amount = Number(action.estimated_amount_usd || 0);
                    const risk = Number(policy.risk_score || 0);
                    const paramRows = Object.keys(params).length
                        ? Object.entries(params).map(([key, value]) => `
                            <div class="detail-row">
                                <span class="detail-label">${escapeHtml(formatFieldName(key))}</span>
                                <span class="detail-value">${formatFieldValue(value)}</span>
                            </div>`).join('')
                        : '<div class="detail-row"><span class="detail-label">Change</span><span class="detail-value">No parameters supplied</span></div>';

                    return `
                    <div class="approval-card pending">
                        <div class="card-row">
                            <strong>${escapeHtml(action.action_type || 'Proposed action')}</strong>
                            <span class="tag-amber">Approval required</span>
                        </div>
                        <div class="customer-quote">“${escapeHtml(appr.input_text || 'No caller summary recorded.')}”</div>
                        <div class="diff-box">
                            <div class="detail-row">
                                <span class="detail-label">Requested</span>
                                <span class="detail-value">${escapeHtml(action.action_type || 'Unknown action')} on ${escapeHtml(action.resource_id || 'unknown resource')}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Why</span>
                                <span class="detail-value">${escapeHtml(action.rationale || 'No rationale provided.')}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Financial impact</span>
                                <span class="detail-value">$${amount.toFixed(2)}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Policy</span>
                                <span class="detail-value">${escapeHtml(policy.cited_clause || 'n/a')} · ${escapeHtml(policy.policy_version || 'unversioned')} · risk ${(risk * 100).toFixed(0)}%</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Policy reason</span>
                                <span class="detail-value">${escapeHtml(policy.reason || 'No policy reason recorded.')}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Ticket</span>
                                <span class="detail-value">${escapeHtml(appr.ticket_id || 'n/a')}</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Expires</span>
                                <span class="detail-value">${formatTimestamp(appr.expires_at_utc)}</span>
                            </div>
                        </div>
                        <div class="proposed-change">
                            <div class="proposed-change-title">Proposed change</div>
                            ${paramRows}
                        </div>
                        <div class="approval-actions">
                            <button class="btn-approve" onclick="decide('${appr.approval_id}', 'accept')">✓ Approve</button>
                            <button class="btn-reject" onclick="decide('${appr.approval_id}', 'reject')">✕ Reject</button>
                        </div>
                    </div>`;
                }).join('');
            } catch (err) {
                console.error("Failed to fetch approvals:", err);
            }
        }

        async function decide(approvalId, decision) {
            try {
                const res = await fetch(`/api/v1/approvals/${approvalId}/decide`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ decision: decision, operator_id: 'operator-desk-01' })
                });
                const data = await res.json();
                showOperatorNotice(`Decision committed: ${decision.toUpperCase()}. Final outcome: ${data.final_reply || 'recorded'}.`, false);
                refreshData();
            } catch (err) {
                showOperatorNotice('Error committing decision: ' + err, true);
            }
        }

        async function submitTicket() {
            const text = document.getElementById('ticket-input').value.trim();
            if (!text) return;

            const resDiv = document.getElementById('submission-result');
            resDiv.style.display = 'block';
            resDiv.innerText = 'Routing ticket through LangGraph 7-node workflow...';

            try {
                const res = await fetch('/api/v1/tickets', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ input_text: text })
                });
                const data = await res.json();
                resDiv.innerText = JSON.stringify(data, null, 2);
                document.getElementById('ticket-input').value = '';
                refreshData();
            } catch (err) {
                resDiv.innerText = 'Error: ' + err;
            }
        }

        async function toggleKillSwitch() {
            const confirmed = confirm("Are you sure you want to engage the GLOBAL KILL SWITCH? This immediately halts all tool writes.");
            if (!confirmed) return;
            try {
                const res = await fetch('/api/v1/kill-switch', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ active: true, reason: 'Operator manual stop', operator_id: 'operator-desk' })
                });
                const data = await res.json();
                showOperatorNotice('Global kill switch engaged. Automated writes are halted.', false);
            } catch (err) {
                showOperatorNotice('Error toggling kill switch: ' + err, true);
            }
        }

        setInterval(refreshData, 5000);
        refreshData();
    </script>
</body>
</html>
    """
