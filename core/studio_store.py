"""SQLite persistence layer for Callbird Studio modules.

Provides durable storage for Contacts, Call Logs, Custom Fields, Campaigns,
OTP challenges, and User Sessions so state survives page reloads and server restarts.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


DEFAULT_STUDIO_DB = os.getenv("CALLBIRD_STUDIO_DB", "./data/callbird_studio.db")


class StudioStore:
    """Thread-safe SQLite store for Callbird dashboard entities."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or DEFAULT_STUDIO_DB
        self._lock = threading.Lock()
        parent = os.path.dirname(os.path.abspath(self.db_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS contacts (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    company TEXT NOT NULL DEFAULT '',
                    voice_id TEXT NOT NULL DEFAULT 'priya',
                    last_event TEXT NOT NULL DEFAULT 'Registered',
                    merkle_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS call_logs (
                    id TEXT PRIMARY KEY,
                    caller_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    status TEXT NOT NULL,
                    voice_id TEXT NOT NULL,
                    voice_name TEXT NOT NULL,
                    duration_sec INTEGER NOT NULL DEFAULT 0,
                    latency_ms INTEGER NOT NULL DEFAULT 220,
                    summary TEXT NOT NULL,
                    user_msg TEXT NOT NULL,
                    agent_reply TEXT NOT NULL,
                    merkle_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS custom_fields (
                    id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    field_key TEXT UNIQUE NOT NULL,
                    field_type TEXT NOT NULL,
                    policy_bound TEXT NOT NULL DEFAULT 'Standard',
                    agent_access TEXT NOT NULL DEFAULT 'Read-Only',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    segment TEXT NOT NULL,
                    voice_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Scheduled',
                    contacts_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS otp_challenges (
                    phone_key TEXT PRIMARY KEY,
                    otp_hash TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    request_count INTEGER NOT NULL DEFAULT 1,
                    window_start REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS user_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_json TEXT NOT NULL,
                    expires_at REAL NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _seed_defaults(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            c_count = conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
            if c_count == 0:
                seed_contacts = [
                    ("cnt_1", "Rajesh Sharma", "+1 (555) 019-2834", "Acme Fleet Services", "priya", "Battery Warranty Check", "0x9b4f...a17c", now),
                    ("cnt_2", "Sarah Connor", "+1 (555) 382-9912", "Cyberdyne Systems", "rachel", "Appointment Rescheduled", "0x4a12...88df", now),
                    ("cnt_3", "Khalid Al-Mansoor", "+966 50 123 4567", "Gulf Hub Logistics", "tariq", "Net-30 Invoice Settlement", "0x7c99...e201", now),
                ]
                conn.executemany(
                    "INSERT INTO contacts (id, name, phone, company, voice_id, last_event, merkle_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    seed_contacts,
                )

            l_count = conn.execute("SELECT COUNT(*) FROM call_logs").fetchone()[0]
            if l_count == 0:
                seed_logs = [
                    ("log_1", "Rajesh Sharma", "+1 (555) 019-2834", "Connected", "priya", "Priya (Sarvam Bulbul v3)", 24, 260, "Battery Warranty Verified", "Hi, I need to verify my 2024 battery warranty.", "Your 2024 battery warranty is verified active through 2026 [source_id: KB-104].", "0x9b4f...a17c", now),
                    ("log_2", "Sarah Connor", "+1 (555) 382-9912", "Escalated", "rachel", "Rachel (ElevenLabs)", 72, 240, "$450 Refund Policy Intercept", "I need a $450 refund for fleet overhaul.", "Requested refund ($450.00) exceeds deterministic $250.00 autonomous limit. Escalated to Human Operator Desk.", "0x4a12...88df", now),
                    ("log_3", "Khalid Al-Mansoor", "+966 50 123 4567", "Voicemail", "tariq", "Tariq (Gulf Arabic)", 18, 190, "After-Hours Voicemail Transcribed", "[Voicemail]: Please update delivery window for container 402.", "Voicemail automatically transcribed and queued for dispatch advisor.", "0x7c99...e201", now),
                    ("log_4", "Amit Patel", "+91 98765 43210", "Missed", "priya", "Priya (Sarvam Bulbul v3)", 0, 0, "Dropped before greeting", "Caller disconnected prior to IVR greeting.", "Auto-SMS follow-up triggered.", "0x3e11...90bc", now),
                ]
                conn.executemany(
                    "INSERT INTO call_logs (id, caller_name, phone, status, voice_id, voice_name, duration_sec, latency_ms, summary, user_msg, agent_reply, merkle_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    seed_logs,
                )

            f_count = conn.execute("SELECT COUNT(*) FROM custom_fields").fetchone()[0]
            if f_count == 0:
                seed_fields = [
                    ("cf_1", "Vehicle VIN Number", "vin_number", "String (17 chars)", "PII Masked", "Read/Write (RAG Lookup)", now),
                    ("cf_2", "Battery Warranty Expiration", "battery_warranty_expiry", "Date", "Read-Only", "Grounding Citation KB-104", now),
                    ("cf_3", "Max Refund Limit", "refund_ceiling_usd", "Currency ($)", "Deterministic $250.00 Limit", "AST Coded Ceiling", now),
                ]
                conn.executemany(
                    "INSERT INTO custom_fields (id, label, field_key, field_type, policy_bound, agent_access, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    seed_fields,
                )

    # --- Contacts ---
    def list_contacts(self, q: str = "", voice_id: str = "", field: str = "", condition: str = "contains") -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM contacts ORDER BY created_at DESC").fetchall()]

        if voice_id and voice_id != "all":
            rows = [r for r in rows if r["voice_id"].lower() == voice_id.lower()]

        if q:
            q_low = q.lower().strip()
            filtered = []
            for r in rows:
                target = " ".join([r["name"], r["phone"], r["company"], r["voice_id"], r["last_event"]]).lower()
                if field and field in ("name", "phone", "company", "voice_id", "last_event"):
                    target = str(r.get(field, "")).lower()
                elif field == "agent":
                    target = r["voice_id"].lower()
                elif field == "status":
                    target = r["last_event"].lower()

                if condition == "equals" and target == q_low:
                    filtered.append(r)
                elif condition == "starts" and target.startswith(q_low):
                    filtered.append(r)
                elif q_low in target:
                    filtered.append(r)
            rows = filtered
        return rows

    def create_contact(self, name: str, phone: str, company: str = "", voice_id: str = "priya", last_event: str = "Registered") -> Dict[str, Any]:
        cid = f"cnt_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        digest = "0x" + hashlib.sha256(f"{cid}:{name}:{phone}:{now}".encode()).hexdigest()[:10]
        record = {
            "id": cid,
            "name": name.strip(),
            "phone": phone.strip(),
            "company": company.strip() or "Enterprise Client",
            "voice_id": voice_id.strip() or "priya",
            "last_event": last_event.strip() or "Direct Routing Ready",
            "merkle_hash": digest,
            "created_at": now,
        }
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO contacts (id, name, phone, company, voice_id, last_event, merkle_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (record["id"], record["name"], record["phone"], record["company"], record["voice_id"], record["last_event"], record["merkle_hash"], record["created_at"]),
            )
        return record

    def delete_contact(self, contact_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
            return cur.rowcount > 0

    # --- Custom Fields & Campaigns ---
    def list_custom_fields(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM custom_fields ORDER BY created_at ASC").fetchall()]

    def create_custom_field(self, label: str, field_key: str, field_type: str, policy_bound: str = "Standard", agent_access: str = "Read-Only") -> Dict[str, Any]:
        fid = f"cf_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        clean_key = field_key.strip().lower().replace(" ", "_")
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO custom_fields (id, label, field_key, field_type, policy_bound, agent_access, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (fid, label.strip(), clean_key, field_type.strip(), policy_bound.strip(), agent_access.strip(), now),
            )
        return {
            "id": fid,
            "label": label.strip(),
            "field_key": clean_key,
            "field_type": field_type.strip(),
            "policy_bound": policy_bound.strip(),
            "agent_access": agent_access.strip(),
            "created_at": now,
        }

    def list_campaigns(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM campaigns ORDER BY created_at DESC").fetchall()]

    def create_campaign(self, name: str, segment: str, voice_id: str) -> Dict[str, Any]:
        camp_id = f"cmp_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            contacts_count = conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
            conn.execute(
                "INSERT INTO campaigns (id, name, segment, voice_id, status, contacts_count, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (camp_id, name.strip(), segment.strip(), voice_id.strip(), "Active", contacts_count, now),
            )
        return {
            "id": camp_id,
            "name": name.strip(),
            "segment": segment.strip(),
            "voice_id": voice_id.strip(),
            "status": "Active",
            "contacts_count": contacts_count,
            "created_at": now,
        }

    # --- Call Logs ---
    def list_call_logs(self, status: str = "all", voice: str = "all", q: str = "") -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = [dict(r) for r in conn.execute("SELECT * FROM call_logs ORDER BY created_at DESC").fetchall()]

        if status and status != "all":
            rows = [r for r in rows if r["status"].lower() == status.lower()]
        if voice and voice != "all":
            v_low = voice.lower()
            rows = [r for r in rows if v_low in r["voice_id"].lower() or v_low in r["voice_name"].lower()]
        if q:
            q_low = q.lower().strip()
            rows = [
                r for r in rows
                if q_low in " ".join([r["caller_name"], r["phone"], r["voice_name"], r["summary"], r["user_msg"], r["agent_reply"]]).lower()
            ]
        return rows

    def create_call_log(
        self,
        caller_name: str,
        phone: str,
        status: str,
        voice_id: str,
        voice_name: str,
        user_msg: str,
        agent_reply: str,
        duration_sec: int = 18,
        latency_ms: int = 220,
        summary: str = "",
        merkle_hash: str = "",
    ) -> Dict[str, Any]:
        lid = f"log_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc).isoformat()
        digest = merkle_hash or ("0x" + hashlib.sha256(f"{lid}:{caller_name}:{user_msg}:{now}".encode()).hexdigest()[:10])
        clean_summary = summary or (user_msg[:48] + ("..." if len(user_msg) > 48 else ""))
        record = {
            "id": lid,
            "caller_name": caller_name,
            "phone": phone,
            "status": status,
            "voice_id": voice_id,
            "voice_name": voice_name,
            "duration_sec": duration_sec,
            "latency_ms": latency_ms,
            "summary": clean_summary,
            "user_msg": user_msg,
            "agent_reply": agent_reply,
            "merkle_hash": digest,
            "created_at": now,
        }
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO call_logs (id, caller_name, phone, status, voice_id, voice_name, duration_sec, latency_ms, summary, user_msg, agent_reply, merkle_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    record["id"],
                    record["caller_name"],
                    record["phone"],
                    record["status"],
                    record["voice_id"],
                    record["voice_name"],
                    record["duration_sec"],
                    record["latency_ms"],
                    record["summary"],
                    record["user_msg"],
                    record["agent_reply"],
                    record["merkle_hash"],
                    record["created_at"],
                ),
            )
        return record

    # --- OTP & Sessions ---
    @staticmethod
    def _hash_secret(value: str) -> str:
        salt = os.getenv("AUTH_SECRET_SALT", "callbird-studio-local-salt")
        return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()

    def issue_otp(self, phone_key: str, code: str, ttl_seconds: int = 300, max_requests_per_window: int = 5) -> None:
        now = time.time()
        iso_now = datetime.now(timezone.utc).isoformat()
        otp_hash = self._hash_secret(f"{phone_key}:{code}")
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT request_count, window_start FROM otp_challenges WHERE phone_key = ?", (phone_key,)).fetchone()
            req_count = 1
            win_start = now
            if row and (now - row["window_start"]) < 600:
                if row["request_count"] >= max_requests_per_window:
                    raise ValueError("Too many OTP requests for this phone number. Please wait 10 minutes.")
                req_count = row["request_count"] + 1
                win_start = row["window_start"]

            conn.execute(
                """
                INSERT INTO otp_challenges (phone_key, otp_hash, attempts, request_count, window_start, expires_at, created_at)
                VALUES (?, ?, 0, ?, ?, ?, ?)
                ON CONFLICT(phone_key) DO UPDATE SET
                    otp_hash = excluded.otp_hash,
                    attempts = 0,
                    request_count = excluded.request_count,
                    window_start = excluded.window_start,
                    expires_at = excluded.expires_at,
                    created_at = excluded.created_at
                """,
                (phone_key, otp_hash, req_count, win_start, now + ttl_seconds, iso_now),
            )

    def verify_otp_code(self, phone_key: str, code: str, allow_demo_bypass: bool = False) -> bool:
        now = time.time()
        with self._lock, self._connect() as conn:
            if allow_demo_bypass and code == "123456":
                return True
            row = conn.execute("SELECT * FROM otp_challenges WHERE phone_key = ?", (phone_key,)).fetchone()
            if not row:
                return False
            if now > row["expires_at"]:
                conn.execute("DELETE FROM otp_challenges WHERE phone_key = ?", (phone_key,))
                return False
            if row["attempts"] >= 5:
                return False

            expected_hash = row["otp_hash"]
            actual_hash = self._hash_secret(f"{phone_key}:{code}")
            if hmac.compare_digest(expected_hash, actual_hash):
                conn.execute("DELETE FROM otp_challenges WHERE phone_key = ?", (phone_key,))
                return True

            conn.execute("UPDATE otp_challenges SET attempts = attempts + 1 WHERE phone_key = ?", (phone_key,))
            return False

    def create_session(self, user: Dict[str, Any], ttl_seconds: int = 86400 * 7) -> str:
        raw_token = f"cb_sess_{uuid.uuid4().hex}"
        token_hash = self._hash_secret(raw_token)
        now = time.time()
        iso_now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO user_sessions (token_hash, user_json, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token_hash, json.dumps(user), now + ttl_seconds, iso_now),
            )
        return raw_token

    def get_session_user(self, raw_token: str) -> Optional[Dict[str, Any]]:
        if not raw_token:
            return None
        token_hash = self._hash_secret(raw_token)
        now = time.time()
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT user_json, expires_at FROM user_sessions WHERE token_hash = ?", (token_hash,)).fetchone()
            if not row:
                return None
            if now > row["expires_at"]:
                conn.execute("DELETE FROM user_sessions WHERE token_hash = ?", (token_hash,))
                return None
            return json.loads(row["user_json"])

    def delete_session(self, raw_token: str) -> None:
        if not raw_token:
            return
        token_hash = self._hash_secret(raw_token)
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM user_sessions WHERE token_hash = ?", (token_hash,))

    # --- Dashboard Aggregation ---
    def get_dashboard_stats(self, pending_count: int = 0, audit_count: int = 0) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            logs = [dict(r) for r in conn.execute("SELECT * FROM call_logs").fetchall()]
            contacts_count = conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
            campaigns_count = conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]

        total_calls = len(logs)
        connected = sum(1 for r in logs if r["status"] == "Connected")
        missed = sum(1 for r in logs if r["status"] == "Missed")
        voicemail = sum(1 for r in logs if r["status"] == "Voicemail")
        escalated = sum(1 for r in logs if r["status"] == "Escalated")

        latencies = [r["latency_ms"] for r in logs if r.get("latency_ms", 0) > 0]
        avg_latency = round(sum(latencies) / len(latencies)) if latencies else 220

        # Department breakdown derived from real call logs
        def pct(part: int) -> int:
            return min(100, round((part / total_calls) * 100)) if total_calls else 0

        departments = [
            {"name": "Support AI", "count": connected, "pct": pct(connected), "subtitle": "Resolved autonomously"},
            {"name": "Sales & Fleet", "count": voicemail + contacts_count, "pct": min(100, pct(voicemail + 1)), "subtitle": "Inbound & callbacks"},
            {"name": "Policy Escalation", "count": escalated + pending_count, "pct": pct(escalated + pending_count), "subtitle": "Guardrail intercepted"},
            {"name": "Missed / Retry", "count": missed, "pct": pct(missed), "subtitle": "SMS follow-up queued"},
        ]

        # Region breakdown by phone prefix
        region_counts = {"North America (+1)": 0, "India (+91)": 0, "Middle East (+966/+971)": 0, "WebRTC Direct": 0}
        for r in logs:
            ph = r.get("phone", "")
            if "+91" in ph:
                region_counts["India (+91)"] += 1
            elif "+966" in ph or "+971" in ph:
                region_counts["Middle East (+966/+971)"] += 1
            elif "+1" in ph:
                region_counts["North America (+1)"] += 1
            else:
                region_counts["WebRTC Direct"] += 1

        # Voice agent activity
        agent_counts: Dict[str, int] = {}
        for r in logs:
            vn = r.get("voice_name", r.get("voice_id", "Priya"))
            agent_counts[vn] = agent_counts.get(vn, 0) + 1

        return {
            "total_calls": total_calls,
            "connected_calls": connected,
            "missed_calls": missed,
            "voicemail_calls": voicemail,
            "escalated_calls": escalated,
            "pending_approvals": pending_count,
            "audit_events": audit_count,
            "total_contacts": contacts_count,
            "active_campaigns": campaigns_count,
            "avg_latency_ms": avg_latency,
            "departments": departments,
            "regions": [{"region": k, "calls": v} for k, v in region_counts.items() if v > 0],
            "active_agents": [{"name": k, "calls": v, "status": "Active"} for k, v in agent_counts.items()],
        }


studio_store = StudioStore()

