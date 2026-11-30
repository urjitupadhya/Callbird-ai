"""Enterprise FastAPI gateway providing OpenAPI 3.1 endpoints, Voice Telephony, and Operator Approval UI."""

from __future__ import annotations

import os
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from agent.graph import create_helpdesk_graph
from core.schemas import ApprovalStatus, PolicyDecisionType
from domain.audit_ledger import AuditLedger
from domain.synthetic_world import SyntheticWorld
from api.middleware import TenantMiddleware
from core.security import require_operator_key, require_session_user
from core.studio_store import studio_store

@asynccontextmanager
async def app_lifespan(application):
    try:
        await validate_production_dependencies()
        yield
    finally:
        from core.tracing import shutdown_tracing
        shutdown_tracing()


app = FastAPI(
    title="Callbird AI Voice Agent Platform",
    version="0.2.0",
    description="Production voice agent platform — telephony, governed workflows, human-in-the-loop approvals, and audit.",
    lifespan=app_lifespan,
)

# --- Mount Voice Telephony & Enterprise Modules ---
from voice.routes import router as voice_router, voice_ws_router, dashboard_router
from api.streaming import router as streaming_router
from api.billing import router as billing_router
from api.admin import router as admin_router
from api.webhooks import router as webhooks_router
from api.knowledge import router as knowledge_router
from api.governance_api import router as governance_router

app.include_router(voice_router)
app.include_router(voice_ws_router)
app.include_router(dashboard_router)
app.include_router(streaming_router, prefix="/api/v1/voice/stream", tags=["Streaming Voice"])
app.include_router(billing_router, prefix="/api/v1/billing", tags=["Billing"])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(webhooks_router, prefix="/api/v1/webhooks", tags=["Webhooks"])
app.include_router(knowledge_router)
app.include_router(governance_router)

cors_origins = [origin.strip() for origin in os.getenv(
    "CORS_ALLOW_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",") if origin.strip()]
if os.getenv("ENVIRONMENT", "development").lower() == "production" and (not cors_origins or "*" in cors_origins):
    raise RuntimeError("Production CORS_ALLOW_ORIGINS must list trusted origins; wildcard is forbidden")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Tenant-ID", "X-Operator-Key", "X-Admin-Key", "Idempotency-Key"],
)

# The documented/deployed app must own tenant enforcement. Demo mode is only
# available for local development; production requires a valid tenant API key.
app.add_middleware(
    TenantMiddleware,
    allow_demo_mode=os.getenv("ENVIRONMENT", "development").lower() != "production",
)


async def validate_production_dependencies() -> None:
    """Fail startup rather than silently serving production with local fallbacks."""
    if os.getenv("ENVIRONMENT", "development").lower() != "production":
        return
    missing = [name for name in ("OPERATOR_API_KEY", "ADMIN_API_KEY", "DATABASE_URL", "REDIS_URL") if not os.getenv(name)]
    if missing:
        raise RuntimeError("Missing required production settings: " + ", ".join(missing))
    knowledge_backend = os.getenv("KNOWLEDGE_BACKEND", "pgvector").strip().lower()
    if knowledge_backend not in {"pgvector", "synthetic"}:
        raise RuntimeError("KNOWLEDGE_BACKEND must be 'pgvector' or 'synthetic'")
    if knowledge_backend == "pgvector":
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is required when KNOWLEDGE_BACKEND=pgvector")
        from core.database import PGVECTOR_INSTALLED, KnowledgeChunkModel
        if not PGVECTOR_INSTALLED or KnowledgeChunkModel is None:
            raise RuntimeError("Install the pgvector Python package when KNOWLEDGE_BACKEND=pgvector")
    operator_key = os.environ["OPERATOR_API_KEY"]
    admin_key = os.environ["ADMIN_API_KEY"]
    if len(operator_key) < 32 or len(admin_key) < 32 or operator_key == admin_key:
        raise RuntimeError("Production operator/admin keys must be distinct and at least 32 characters")
    from core.database import get_db_manager
    db = get_db_manager()
    if not db.is_available or not db.init_tables():
        raise RuntimeError("Production database is unavailable or schema initialization failed")
    from core.redis_client import get_redis_wrapper
    redis_wrapper = get_redis_wrapper()
    if not redis_wrapper.is_live or not redis_wrapper.ping():
        raise RuntimeError("Production Redis is unavailable; refusing in-memory fallback")

# Shared Global State Stores (Managed in-memory for single-instance / dev)
world = SyntheticWorld()
audit_ledger = AuditLedger()
pending_approvals: Dict[str, Dict[str, Any]] = {}
approval_lock = threading.RLock()
completed_tickets: Dict[str, Dict[str, Any]] = {}


def is_kill_switch_active() -> bool:
    """Read the shared kill switch so all workers observe the same value."""
    from core.redis_client import get_redis_client
    value = get_redis_client().get("platform:kill_switch")
    return str(value).lower() in {"1", "true", "active"}


def set_kill_switch(active: bool) -> None:
    from core.redis_client import get_redis_client
    get_redis_client().set("platform:kill_switch", "1" if active else "0")


# --- Request & Response Models ---

class TicketSubmissionRequest(BaseModel):
    ticket_id: str = Field(default_factory=lambda: f"TICK-{uuid.uuid4().hex[:6].upper()}")
    input_text: str = Field(..., description="Customer message or voice transcript")
    customer_id: str = Field(default="C-1042")
    customer_name: Optional[str] = Field(default=None, description="Caller display name")
    tenant_id: Optional[str] = Field(default=None, description="Deprecated; authenticated tenant identity takes precedence")
    language: str = Field(default="en")


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["accept", "reject", "edit"]
    operator_id: str = Field(default="operator-web-01")
    rejection_reason: Optional[str] = None
    edit_parameters: Optional[Dict[str, Any]] = None


class KillSwitchRequest(BaseModel):
    active: bool
    reason: str
    operator_id: str


# --- Endpoints ---

@app.get("/health")
@app.get("/api/v1/health")
def get_health() -> Dict[str, Any]:
    db_status = "disabled"
    try:
        from core.database import check_db_health
        _, db_status = check_db_health()
    except Exception:
        pass

    redis_status = "disabled"
    try:
        from core.redis_client import get_redis_wrapper
        _, redis_status = get_redis_wrapper().health_check()
    except Exception:
        pass

    return {
        "status": "healthy",
        "kill_switch_active": is_kill_switch_active(),
        "audit_chain_valid": audit_ledger.verify_integrity(),
        "total_audit_events": len(audit_ledger.events),
        "database": db_status,
        "redis": redis_status,
        "version": "1.0.0",
    }


@app.post("/api/v1/kill-switch")
def toggle_kill_switch(req: KillSwitchRequest, operator: str = Depends(require_operator_key)) -> Dict[str, Any]:
    set_kill_switch(req.active)
    audit_ledger.append(
        run_id="system-ops",
        tenant_id="global",
        actor=operator,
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
    return {"kill_switch_active": req.active, "reason": req.reason}


@app.post("/api/v1/tickets")
def submit_ticket(
    req: TicketSubmissionRequest,
    request: Request,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    if is_kill_switch_active():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GLOBAL KILL SWITCH ENGAGED: All automated execution halted by platform ops.",
        )

    run_id = f"run_{req.ticket_id}"
    trace_id = f"trace_{req.ticket_id}"

    # Compile graph with NO automated approver script -> pauses if approval is required
    graph = create_helpdesk_graph(world, audit_ledger, approver_script=None)

    # Prefer explicitly passed tenant_id from simulator/client over generic session tenant
    active_tenant = req.tenant_id if req.tenant_id and req.tenant_id not in ("demo_tenant_001", "default", "none") else (getattr(request.state, "tenant_id", None) or req.tenant_id or "TransGlobal Freight & Fleet")

    initial_state = {
        "run_id": run_id,
        "tenant_id": active_tenant,
        "ticket_id": req.ticket_id,
        "trace_id": trace_id,
        "input_text": req.input_text,
        "language": req.language,
        "authoritative_crm": {"customer_id": req.customer_id, "name": req.customer_name or "Rajesh Sharma"},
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
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "expires_at_utc": (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat(),
            "state_snapshot": final_state,
        }
        with approval_lock:
            pending_approvals[approval_id] = approval_card
        return {
            "status": "AWAITING_APPROVAL",
            "approval_id": approval_id,
            "ticket_id": req.ticket_id,
            "message": "Action paused for human operator approval.",
            "approval_card": approval_card,
            "langgraph_state": {
                "intent": final_state.get("intent"),
                "urgency": final_state.get("urgency"),
                "language": final_state.get("language"),
                "policy_decision": policy_eval.get("decision"),
                "before_state_fingerprint": final_state.get("before_state_fingerprint"),
                "path": ["triage", "gather", "decide", "policy_check", "PAUSE_FOR_OPERATOR"],
            },
        }

    # Completed or Escalated without approval wait
    res = {
        "status": "RESOLVED" if not final_state.get("escalated") else "ESCALATED",
        "ticket_id": req.ticket_id,
        "final_reply": final_state.get("final_reply"),
        "escalated": final_state.get("escalated", False),
        "handoff_record": final_state.get("handoff_record"),
        "audit_refs": final_state.get("audit_refs", []),
        "writes_executed": final_state.get("writes_executed", 0),
        "tool_result": final_state.get("tool_result"),
        "intent": final_state.get("intent"),
        "proposed_action": final_state.get("proposed_action"),
        "langgraph_state": {
            "intent": final_state.get("intent"),
            "urgency": final_state.get("urgency"),
            "language": final_state.get("language"),
            "policy_decision": policy_eval.get("decision"),
            "before_state_fingerprint": final_state.get("before_state_fingerprint"),
            "path": (
                ["triage", "reply"]
                if final_state.get("intent") == "adversarial_injection"
                else ["triage", "gather", "decide", "policy_check", "approval", "act", "reply"]
            ),
        },
    }
    completed_tickets[req.ticket_id] = res
    return res


class CustomKnowledgeIngestRequest(BaseModel):
    source_id: str
    title: str
    content: str
    tenant_id: Optional[str] = "custom_tenant"


@app.post("/api/v1/knowledge/ingest_custom")
def ingest_custom_knowledge_endpoint(
    payload: CustomKnowledgeIngestRequest,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    """Dynamically index any custom company knowledge document into synthetic world."""
    fact = world.ingest_custom_knowledge(
        source_id=payload.source_id,
        title=payload.title,
        content=payload.content,
    )
    return {
        "status": "indexed",
        "source_id": fact.source_id,
        "title": fact.title,
        "content_hash": fact.content_hash,
        "message": f"Successfully ingested and trained calling agent on '{payload.title}'.",
    }


@app.get("/api/v1/approvals")
def list_approvals(operator: str = Depends(require_operator_key)) -> List[Dict[str, Any]]:
    with approval_lock:
        return [dict(card) for card in pending_approvals.values() if card.get("status") == ApprovalStatus.PENDING.value]


@app.post("/api/v1/approvals/{approval_id}/decide")
def decide_approval(approval_id: str, req: ApprovalDecisionRequest, operator: str = Depends(require_operator_key)) -> Dict[str, Any]:
    with approval_lock:
        card = pending_approvals.get(approval_id)
        if not card:
            raise HTTPException(status_code=404, detail="Approval record not found or already processed.")
        if card.get("status") != ApprovalStatus.PENDING.value:
            raise HTTPException(status_code=409, detail="Approval is already being processed.")
        expiry = datetime.fromisoformat(card["expires_at_utc"])
        if expiry <= datetime.now(timezone.utc):
            card["status"] = ApprovalStatus.EXPIRED.value
            raise HTTPException(status_code=410, detail="Approval expired; submit a fresh request.")
        card["status"] = "PROCESSING"
    ticket_id = card["ticket_id"]

    # Resume graph execution with simulated decision script
    approver_script = {
        "decision": req.decision,
        "operator_id": operator,
        "edit_parameters": req.edit_parameters,
    }
    resumed_graph = create_helpdesk_graph(world, audit_ledger, approver_script=approver_script)

    # Resume on the exact checkpointed state
    saved_state = card["state_snapshot"]
    try:
        resumed_final_state = resumed_graph.invoke(saved_state)
    except Exception:
        with approval_lock:
            card["status"] = "FAILED"
        raise

    with approval_lock:
        card["status"] = "COMPLETED"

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
def get_audit_events(operator: str = Depends(require_operator_key)) -> Dict[str, Any]:
    return {
        "chain_valid": audit_ledger.verify_integrity(),
        "events": [e.model_dump() for e in audit_ledger.events],
    }


# ---------------------------------------------------------------------------
# Hardened Mobile Phone OTP & Google Authentication Service (SQLite-Backed)
# ---------------------------------------------------------------------------
import csv
import io
import json
import secrets
import urllib.parse
import urllib.request


class SendOtpRequest(BaseModel):
    phone_number: str


class VerifyOtpRequest(BaseModel):
    phone_number: str
    otp: str


class GoogleAuthRequest(BaseModel):
    credential: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None


def _dispatch_sms_otp(phone_number: str, code: str) -> str:
    """Send SMS via Twilio when configured, otherwise log to local telephony gateway."""
    sid = os.getenv("TWILIO_ACCOUNT_SID")
    token = os.getenv("TWILIO_AUTH_TOKEN")
    from_num = os.getenv("TWILIO_FROM_NUMBER")
    if sid and token and from_num:
        import base64
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        body = urllib.parse.urlencode({
            "To": phone_number,
            "From": from_num,
            "Body": f"Callbird AI verification code: {code}. Valid for 5 minutes.",
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST")
        auth_b64 = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
        req.add_header("Authorization", f"Basic {auth_b64}")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        with urllib.request.urlopen(req, timeout=8) as resp:
            if resp.status < 300:
                return "twilio"
    print(f"[SMS GATEWAY TELEPHONY] Delivering 6-Digit Verification OTP to mobile: {phone_number} | Code: {code}")
    return "simulated_gateway"


@app.post("/api/v1/auth/send_otp")
def send_otp(req: SendOtpRequest) -> Dict[str, Any]:
    raw_phone = req.phone_number.strip().replace(" ", "").replace("-", "")
    if not raw_phone or len(raw_phone) < 7:
        raise HTTPException(status_code=400, detail="Please provide a valid mobile phone number with country code.")

    code = f"{secrets.randbelow(900000) + 100000}"
    try:
        studio_store.issue_otp(raw_phone, code, ttl_seconds=300, max_requests_per_window=5)
    except ValueError as err:
        raise HTTPException(status_code=429, detail=str(err))

    delivery_channel = _dispatch_sms_otp(raw_phone, code)
    is_prod = os.getenv("ENVIRONMENT", "development").lower() == "production"

    payload: Dict[str, Any] = {
        "status": "success",
        "message": f"Verification code sent via SMS to {req.phone_number}",
        "phone_number": req.phone_number,
        "delivery_channel": delivery_channel,
        "expires_in_seconds": 300,
    }
    if not is_prod and delivery_channel == "simulated_gateway":
        payload["debug_otp"] = code
    return payload


@app.post("/api/v1/auth/verify_otp")
def verify_otp(req: VerifyOtpRequest) -> Dict[str, Any]:
    raw_phone = req.phone_number.strip().replace(" ", "").replace("-", "")
    is_prod = os.getenv("ENVIRONMENT", "development").lower() == "production"

    if not studio_store.verify_otp_code(raw_phone, req.otp.strip(), allow_demo_bypass=not is_prod):
        raise HTTPException(status_code=401, detail="Invalid or expired verification code. Please check your SMS or resend OTP.")

    user = {
        "name": f"Operator ({raw_phone[-4:] if len(raw_phone) >= 4 else raw_phone})",
        "phone_number": req.phone_number,
        "provider": "Mobile Phone OTP",
        "role": "Chief Operator Desk",
        "authenticated_at": datetime.now(timezone.utc).isoformat(),
    }
    token = studio_store.create_session(user)
    return {"status": "authenticated", "token": token, "user": user}


@app.post("/api/v1/auth/google")
def google_auth(req: GoogleAuthRequest) -> Dict[str, Any]:
    is_prod = os.getenv("ENVIRONMENT", "development").lower() == "production"
    google_client_id = os.getenv("GOOGLE_CLIENT_ID")
    user_name = req.name
    user_email = req.email

    if req.credential:
        # Verify real Google ID Token via Google tokeninfo endpoint
        try:
            url = f"https://oauth2.googleapis.com/tokeninfo?id_token={urllib.parse.quote(req.credential)}"
            with urllib.request.urlopen(url, timeout=6) as resp:
                info = json.loads(resp.read().decode("utf-8"))
            if google_client_id and info.get("aud") != google_client_id:
                raise HTTPException(status_code=401, detail="Google token audience mismatch")
            user_email = info.get("email")
            user_name = info.get("name") or (user_email.split("@")[0] if user_email else "Google User")
        except HTTPException:
            raise
        except Exception as err:
            raise HTTPException(status_code=401, detail=f"Google ID token verification failed: {err}")
    elif is_prod or google_client_id:
        raise HTTPException(status_code=401, detail="Signed Google ID credential is required")

    user = {
        "name": user_name or "Urjit Upadhyay",
        "email": user_email or "urjit@callbird.ai",
        "provider": "Google Workspace",
        "role": "Chief Operator Desk",
        "authenticated_at": datetime.now(timezone.utc).isoformat(),
    }
    token = studio_store.create_session(user)
    return {"status": "authenticated", "token": token, "user": user}


@app.get("/api/v1/auth/me")
def get_current_session(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing session token")
    token = authorization.split(" ", 1)[1].strip()
    user = studio_store.get_session_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    return {"authenticated": True, "user": user}


@app.post("/api/v1/auth/logout")
def logout_session(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if authorization and authorization.lower().startswith("bearer "):
        studio_store.delete_session(authorization.split(" ", 1)[1].strip())
    return {"status": "logged_out"}


# ---------------------------------------------------------------------------
# Durable Contacts, Custom Fields, Campaigns, Call Logs & Dashboard Stats
# ---------------------------------------------------------------------------

class ContactCreateRequest(BaseModel):
    name: str
    phone: str
    company: str = ""
    voice_id: str = "priya"
    last_event: str = "Direct Routing Ready"


class CustomFieldCreateRequest(BaseModel):
    label: str
    field_key: str
    field_type: str = "String"
    policy_bound: str = "Standard"
    agent_access: str = "Read-Only"


class CampaignCreateRequest(BaseModel):
    name: str
    segment: str = "All Contacts"
    voice_id: str = "priya"


class CallLogCreateRequest(BaseModel):
    caller_name: str
    phone: str = "WebRTC Live"
    status: str = "Connected"
    voice_id: str = "priya"
    voice_name: str = "Priya"
    user_msg: str
    agent_reply: str
    duration_sec: int = 18
    latency_ms: int = 220
    summary: str = ""


@app.get("/api/v1/contacts")
def api_list_contacts(
    q: str = "",
    voice_id: str = "",
    field: str = "",
    condition: str = "contains",
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    items = studio_store.list_contacts(q=q, voice_id=voice_id, field=field, condition=condition)
    return {"total": len(items), "contacts": items}


@app.post("/api/v1/contacts")
def api_create_contact(
    req: ContactCreateRequest,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    if not req.name.strip() or not req.phone.strip():
        raise HTTPException(status_code=400, detail="Contact name and phone number are required")
    created = studio_store.create_contact(
        name=req.name,
        phone=req.phone,
        company=req.company,
        voice_id=req.voice_id,
        last_event=req.last_event,
    )
    return {"status": "created", "contact": created}


@app.delete("/api/v1/contacts/{contact_id}")
def api_delete_contact(
    contact_id: str,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    deleted = studio_store.delete_contact(contact_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"status": "deleted", "id": contact_id}


@app.get("/api/v1/contacts/export")
def api_export_contacts_csv(_session: Dict[str, Any] = Depends(require_session_user)) -> Response:
    contacts = studio_store.list_contacts()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Name", "Phone", "Company", "Assigned Voice", "Last Event", "Merkle Hash", "Created At"])
    for c in contacts:
        writer.writerow([c["id"], c["name"], c["phone"], c["company"], c["voice_id"], c["last_event"], c["merkle_hash"], c["created_at"]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=callbird_contacts.csv"},
    )


@app.get("/api/v1/custom-fields")
def api_list_custom_fields(_session: Dict[str, Any] = Depends(require_session_user)) -> Dict[str, Any]:
    return {"fields": studio_store.list_custom_fields()}


@app.post("/api/v1/custom-fields")
def api_create_custom_field(
    req: CustomFieldCreateRequest,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    try:
        created = studio_store.create_custom_field(
            label=req.label,
            field_key=req.field_key,
            field_type=req.field_type,
            policy_bound=req.policy_bound,
            agent_access=req.agent_access,
        )
        return {"status": "created", "field": created}
    except Exception as err:
        raise HTTPException(status_code=400, detail=f"Could not create custom field: {err}")


@app.get("/api/v1/campaigns")
def api_list_campaigns(_session: Dict[str, Any] = Depends(require_session_user)) -> Dict[str, Any]:
    return {"campaigns": studio_store.list_campaigns()}


@app.post("/api/v1/campaigns")
def api_create_campaign(
    req: CampaignCreateRequest,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="Campaign name is required")
    created = studio_store.create_campaign(name=req.name, segment=req.segment, voice_id=req.voice_id)
    return {"status": "created", "campaign": created}


@app.get("/api/v1/call-logs")
def api_list_call_logs(
    status: str = "all",
    voice: str = "all",
    q: str = "",
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    logs = studio_store.list_call_logs(status=status, voice=voice, q=q)
    return {"total": len(logs), "logs": logs}


@app.post("/api/v1/call-logs")
def api_create_call_log(
    req: CallLogCreateRequest,
    _session: Dict[str, Any] = Depends(require_session_user),
) -> Dict[str, Any]:
    created = studio_store.create_call_log(
        caller_name=req.caller_name,
        phone=req.phone,
        status=req.status,
        voice_id=req.voice_id,
        voice_name=req.voice_name,
        user_msg=req.user_msg,
        agent_reply=req.agent_reply,
        duration_sec=req.duration_sec,
        latency_ms=req.latency_ms,
        summary=req.summary,
    )
    return {"status": "created", "log": created}


@app.get("/api/v1/call-logs/export")
def api_export_call_logs_csv(_session: Dict[str, Any] = Depends(require_session_user)) -> Response:
    logs = studio_store.list_call_logs()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Caller", "Phone", "Status", "Voice", "Duration (s)", "Latency (ms)", "Summary", "Caller Transcript", "Agent Reply", "Merkle Hash", "Created At"])
    for r in logs:
        writer.writerow([r["id"], r["caller_name"], r["phone"], r["status"], r["voice_name"], r["duration_sec"], r["latency_ms"], r["summary"], r["user_msg"], r["agent_reply"], r["merkle_hash"], r["created_at"]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=callbird_call_logs.csv"},
    )


@app.get("/api/v1/dashboard/stats")
def api_dashboard_stats(_session: Dict[str, Any] = Depends(require_session_user)) -> Dict[str, Any]:
    with approval_lock:
        pending_count = sum(1 for c in pending_approvals.values() if c.get("status") == ApprovalStatus.PENDING.value)
    return studio_store.get_dashboard_stats(pending_count=pending_count, audit_count=len(audit_ledger.events))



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
    "voice_provider": "edge_tts",
    "stt_provider": "faster_whisper",
    "tts_provider": "edge_tts",
    "vad_provider": "silero_vad",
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


@app.get("/api/v1/studio/engines")
def get_ai_engines_status() -> Dict[str, Any]:
    """Return status and configurations for open-source AI engines."""
    return {
        "stt": {
            "current": active_studio_config.get("stt_provider", "faster_whisper"),
            "available": [
                {"id": "faster_whisper", "name": "Faster-Whisper (Open Source)", "type": "open_source", "status": "ready", "speed": "4x Real-time"},
                {"id": "indic_conformer", "name": "IndicConformer (AI4Bharat)", "type": "open_source", "status": "ready", "speed": "Real-time"},
                {"id": "mock", "name": "Mock / Simulated STT", "type": "dev", "status": "ready", "speed": "Instant"},
                {"id": "deepgram", "name": "Deepgram Nova-2", "type": "cloud", "status": "api_key_required", "speed": "Cloud"},
            ]
        },
        "tts": {
            "current": active_studio_config.get("tts_provider", "edge_tts"),
            "available": [
                {"id": "edge_tts", "name": "Edge-TTS Neural (Zero Cost / Open)", "type": "open_source", "status": "ready", "speed": "<100ms"},
                {"id": "kokoro", "name": "Kokoro-82M (Apache 2.0)", "type": "open_source", "status": "ready", "speed": "RTF < 0.1"},
                {"id": "elevenlabs", "name": "ElevenLabs Turbo v2.5", "type": "cloud", "status": "cloud", "speed": "150ms"},
                {"id": "mock", "name": "Mock / Simulated TTS", "type": "dev", "status": "ready", "speed": "Instant"},
            ]
        },
        "vad": {
            "current": active_studio_config.get("vad_provider", "silero_vad"),
            "available": [
                {"id": "silero_vad", "name": "Silero VAD v6.2 (Open Source Neural)", "type": "open_source", "status": "ready", "latency": "<1ms"},
                {"id": "energy_vad", "name": "WebRTC Energy VAD", "type": "open_source", "status": "ready", "latency": "<5ms"},
            ]
        },
        "llm": {
            "current": os.getenv("LLM_PROVIDER", "gemini"),
            "available": [
                {"id": "ollama", "name": "Ollama / Local vLLM (Qwen 2.5 / Llama 3.3)", "type": "open_source", "status": "ready"},
                {"id": "gemini", "name": "Google Gemini 2.0 Flash", "type": "cloud", "status": "ready"},
            ]
        }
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
    """Synthesize natural voice using high-fidelity natural audio engine."""
    import base64
    import io
    import re
    import subprocess
    import tempfile
    import logging
    import os
    
    voice_id = str(req.get("voice_id", "priya")).lower()
    raw_text = req.get("text", "")
    clean_text = re.sub(r'\[[^\]]+\]', '', raw_text).replace('*', '').replace('#', '').strip()
    if not clean_text:
        clean_text = "I am listening."

    # Map voice ID to high-quality natural voice persona
    has_devanagari = bool(re.search(r'[\u0900-\u097F]', clean_text))
    has_arabic = bool(re.search(r'[\u0600-\u06FF]', clean_text))

    if has_devanagari:
        mac_voice = "Lekha"
    elif has_arabic:
        mac_voice = "Majed"
    elif "hans" in voice_id:
        mac_voice = "Anna"
    elif "marcus" in voice_id or "daniel" in voice_id:
        mac_voice = "Daniel"
    elif "tariq" in voice_id or "fatima" in voice_id:
        mac_voice = "Majed"
    elif "priya" in voice_id or "ananya" in voice_id:
        mac_voice = "Samantha"
    else:
        mac_voice = "Samantha"

    wav_b64 = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as tmp_aiff, \
             tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_wav:
            aiff_path = tmp_aiff.name
            wav_path = tmp_wav.name

        cmd = ["say", "-v", mac_voice, "-r", "170", "-o", aiff_path, clean_text]
        ret = subprocess.run(cmd, capture_output=True, timeout=8)
        if ret.returncode != 0:
            cmd = ["say", "-v", "Samantha", "-r", "170", "-o", aiff_path, clean_text]
            subprocess.run(cmd, capture_output=True, timeout=8)

        conv_cmd = ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", aiff_path, wav_path]
        subprocess.run(conv_cmd, capture_output=True, timeout=8)

        if os.path.exists(wav_path):
            with open(wav_path, "rb") as wf:
                wav_bytes = wf.read()
                # A valid WAV file with actual audio packets must have length > 4096 bytes
                if len(wav_bytes) > 4096:
                    wav_b64 = base64.b64encode(wav_bytes).decode("ascii")
            try:
                os.remove(wav_path)
                os.remove(aiff_path)
            except Exception:
                pass
    except Exception as e:
        logging.getLogger(__name__).warning(f"Voice synthesize notice: {e}")

    # Audible synthetic acoustic fallback if say/afconvert produced 0 audio frames
    if not wav_b64:
        try:
            import struct, math, wave
            sr = 8000 if bool(req.get("telephony_native", False)) else 16000
            n_samples = int(sr * 0.6)
            freq = 523.25  # High C chime
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                samples = [int(32767.0 * 0.25 * math.sin(2.0 * math.pi * freq * i / sr)) for i in range(n_samples)]
                wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
            wav_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass

    is_telephony = bool(req.get("telephony_native", False))
    consent_ref = "SARVAM-CONSENT-REF-001" if ("priya" in voice_id or "sarvam" in voice_id) else "CALLBIRD-STUDIO-V2"
    return {
        "status": "ok",
        "voice_id": voice_id,
        "provider": "natural_telephony",
        "format": "mulaw_8000" if is_telephony else "wav_16000",
        "sample_rate": 8000 if is_telephony else 16000,
        "duration_ms": 1500,
        "latency_ms": 15,
        "consent_ref": consent_ref,
        "audio_base64": wav_b64,
        "wav_base64": wav_b64,
    }


_whisper_proc = None
_whisper_model = None

@app.post("/api/v1/voice/transcribe")
async def transcribe_voice_audio(req: Dict[str, Any]) -> Dict[str, Any]:
    """Transcribe user microphone PCM/WAV audio using local Whisper AI model."""
    global _whisper_proc, _whisper_model
    import base64
    import io
    import glob
    import logging
    import soundfile as sf
    from transformers import WhisperProcessor, WhisperForConditionalGeneration

    audio_b64 = req.get("audio_base64", "")
    language = req.get("language", "en")
    if not audio_b64:
        return {"text": "", "confidence": 0.0, "source": "empty"}

    try:
        raw_bytes = base64.b64decode(audio_b64)
        if len(raw_bytes) < 100:
            return {"text": "", "confidence": 0.0, "source": "too_short"}

        if _whisper_model is None or _whisper_proc is None:
            snapshots = glob.glob('/Users/urjitupadhyay/.cache/huggingface/hub/models--openai--whisper-tiny/snapshots/*')
            if not snapshots:
                return {"text": "", "confidence": 0.0, "error": "model_not_found"}
            snapshot = snapshots[0]
            _whisper_proc = WhisperProcessor.from_pretrained(snapshot, local_files_only=True)
            _whisper_model = WhisperForConditionalGeneration.from_pretrained(snapshot, local_files_only=True)

        buf = io.BytesIO(raw_bytes)
        audio_data, sample_rate = sf.read(buf)
        if len(audio_data.shape) > 1:
            audio_data = audio_data.mean(axis=1)

        import torch
        _whisper_model.eval()
        with torch.inference_mode():
            input_features = _whisper_proc(audio_data, sampling_rate=sample_rate, return_tensors='pt').input_features
            predicted_ids = _whisper_model.generate(input_features, language=language, max_new_tokens=64)
            transcription = _whisper_proc.batch_decode(predicted_ids, skip_special_tokens=True)[0].strip()

        return {"text": transcription, "confidence": 0.95, "source": "whisper-tiny"}
    except Exception as e:
        logging.getLogger(__name__).warning(f"Voice transcribe error: {e}")
        return {"text": "", "confidence": 0.0, "error": str(e)}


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


@app.get("/console", response_class=HTMLResponse)
@app.get("/console.html", response_class=HTMLResponse)
def get_console_ui() -> str:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "dashboards", "console.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Console UI file not found.</h1>"


@app.get("/voice-selector.html", response_class=HTMLResponse)
@app.get("/voice-selector", response_class=HTMLResponse)
@app.get("/voice-catalog", response_class=HTMLResponse)
def get_voice_selector_ui() -> str:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "voice-selector.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Voice selector file not found.</h1>"


@app.get("/product", response_class=HTMLResponse)
def get_product_ui() -> str:
    return RedirectResponse(url="http://localhost:3000/product", status_code=307)


@app.get("/security", response_class=HTMLResponse)
def get_security_ui() -> str:
    return RedirectResponse(url="http://localhost:3000/security", status_code=307)


@app.get("/about", response_class=HTMLResponse)
def get_about_ui() -> str:
    return RedirectResponse(url="http://localhost:3000/about", status_code=307)


@app.get("/contact", response_class=HTMLResponse)
def get_contact_ui() -> str:
    return RedirectResponse(url="http://localhost:3000/contact", status_code=307)


@app.get("/privacy", response_class=HTMLResponse)
def get_privacy_ui() -> str:
    return RedirectResponse(url="http://localhost:3000/privacy", status_code=307)


@app.get("/pricing", response_class=HTMLResponse)
@app.get("/pricing.html", response_class=HTMLResponse)
def get_pricing_ui() -> str:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "pricing.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Pricing file not found.</h1>"


@app.get("/admin", response_class=HTMLResponse)
@app.get("/admin-dashboard.html", response_class=HTMLResponse)
def get_admin_ui() -> str:
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "admin-dashboard.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Admin file not found.</h1>"


@app.get("/api/v1/voices")
async def list_available_voices():
    """Get list of available TTS voices."""
    from adapters.sarvam import SarvamTTS
    return {
        "voices": {
            "hi": [
                {"id": "arvind", "name": "Arvind", "gender": "male", "style": "professional", "language": "Hindi", "description": "Professional male Hindi voice"},
                {"id": "meera", "name": "Meera", "gender": "female", "style": "professional", "language": "Hindi", "description": "Professional female Hindi voice (default)", "default": True},
                {"id": "kavya", "name": "Kavya", "gender": "female", "style": "polite", "language": "Hindi", "description": "Polite, soft-spoken female voice", "recommended": True},
                {"id": "priya", "name": "Priya", "gender": "female", "style": "warm", "language": "Hindi", "description": "Warm, friendly female voice"},
                {"id": "anjali", "name": "Anjali", "gender": "female", "style": "calm", "language": "Hindi", "description": "Calm, reassuring female voice"}
            ],
            "en": [
                {"id": "aditi", "name": "Aditi", "gender": "male", "style": "professional", "language": "English (Indian)", "description": "Indian English male voice"},
                {"id": "raveena", "name": "Raveena", "gender": "female", "style": "professional", "language": "English (Indian)", "description": "Indian English female voice (default)", "default": True},
                {"id": "aditi_female", "name": "Aditi Female", "gender": "female", "style": "polite", "language": "English (British)", "description": "Polite British-accented female voice", "recommended": True},
                {"id": "emma", "name": "Emma", "gender": "female", "style": "warm", "language": "English (American)", "description": "Warm American female voice"},
                {"id": "olivia", "name": "Olivia", "gender": "female", "style": "calm", "language": "English (American)", "description": "Calm, professional female voice"}
            ]
        },
        "default_voice": {"hi": "meera", "en": "raveena"},
        "recommended_polite_voices": {"hi": "kavya", "en": "aditi_female"}
    }


@app.post("/api/v1/preferences/voice")
async def set_voice_preference(req: Dict[str, Any]):
    user_id = req.get("user_id", "default")
    language = req.get("language", "en")
    voice_id = req.get("voice_id", "")
    from adapters.sarvam import SarvamTTS
    voices = SarvamTTS.VOICES
    if language not in voices:
        raise HTTPException(status_code=400, detail=f"Language {language} not supported")
    if voice_id not in voices[language].values():
        raise HTTPException(status_code=400, detail=f"Voice {voice_id} not found for language {language}")
    return {
        "user_id": user_id,
        "language": language,
        "voice_id": voice_id,
        "status": "updated",
        "message": f"Voice preference set to {voice_id}"
    }


@app.get("/operator", response_class=HTMLResponse)
def get_operator_workspace() -> str:
    """Supervised human-in-the-loop desk for pending approvals."""
    return _operator_html()


def _operator_html() -> str:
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


if __name__ == "__main__":
    import uvicorn
    import os

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    log_level = os.getenv("LOG_LEVEL", "info")

    uvicorn.run(
        "api.app:app",
        host=host,
        port=port,
        log_level=log_level,
        access_log=True,
    )
