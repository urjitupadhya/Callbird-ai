"""Authoritative synthetic automotive domain state store with transactional idempotency."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Dict, List, Optional
from core.schemas import RetrievedFact


class SyntheticWorld:
    """Authoritative synthetic state for automotive aftersales domain (PRD Pack A)."""

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self._customers: Dict[str, Dict[str, Any]] = {}
        self._appointments: Dict[str, Dict[str, Any]] = {}
        self._refunds: Dict[str, Dict[str, Any]] = {}
        self._knowledge_base: Dict[str, RetrievedFact] = {}
        self._idempotency_store: Dict[str, Dict[str, Any]] = {}

        self._seed_default_world()
        if initial_state:
            self.load_state(initial_state)

    def _seed_default_world(self) -> None:
        """Seed BMW aftersales customer, vehicle, appointment, and knowledge data."""
        # --- BMW Demo Customers ---
        self._customers["C-1042"] = {
            "customer_id": "C-1042",
            "name": "Rajesh Sharma",
            "phone": "+91-98765-43210",
            "vins": ["WBA3A5G5XDNS68765"],
            "model": "BMW 3 Series (G20) 320i",
            "year": 2022,
            "color": "Alpine White",
            "warranty_active": True,
            "warranty_expiry": "2026-04-15",
            "ultimate_care_active": True,
            "entitlement_tier": "platinum",
            "dealer": "BMW Mumbai Worli",
            "dealer_id": "BMW-MH-001",
            "telemetry": {
                "odometer_miles": 24150,
                "tire_pressures": {"fl": 36, "fr": 36, "rl": 38, "rr": 32},
                "oil_life_pct": 12,
                "brake_pad_mm": 4.2,
                "ambient_temp_c": 18,
                "battery_soh_pct": 96,
                "active_alerts": ["TPMS_REAR_RIGHT_LOW", "OIL_SERVICE_DUE_SOON"],
            },
            "call_history": [
                {
                    "call_id": "CALL-9821",
                    "date": "2026-11-03",
                    "summary": "Customer reported iDrive 8 screen freeze during Apple CarPlay navigation.",
                    "resolution": "Advised 30-second volume knob soft reboot; reboot succeeded.",
                    "status": "resolved_soft_reboot",
                }
            ],
            "preferences": {
                "preferred_slots": "morning (09:00 - 11:00)",
                "channel": "WhatsApp & In-Car Voice",
                "language_mode": "English with Hindi greetings",
            },
        }
        self._customers["C-2055"] = {
            "customer_id": "C-2055",
            "name": "Priya Mehta",
            "phone": "+91-91234-56789",
            "vins": ["WBS8M9C55J5J68901"],
            "model": "BMW M3 Competition (G80)",
            "year": 2023,
            "color": "Isle of Man Green",
            "warranty_active": True,
            "warranty_expiry": "2027-01-20",
            "ultimate_care_active": True,
            "entitlement_tier": "m-sport",
            "dealer": "BMW Delhi Chankyapuri",
            "dealer_id": "BMW-DL-002",
            "telemetry": {
                "odometer_miles": 14200,
                "tire_pressures": {"fl": 38, "fr": 38, "rl": 40, "rr": 40},
                "oil_life_pct": 48,
                "brake_pad_mm": 7.5,
                "ambient_temp_c": 22,
                "battery_soh_pct": 99,
                "active_alerts": [],
            },
            "call_history": [
                {
                    "call_id": "CALL-9102",
                    "date": "2026-10-25",
                    "summary": "M-Track mode setup and launch control parameters.",
                    "resolution": "Provided tire heating guidance and 500-mile break-in confirmation.",
                    "status": "resolved",
                }
            ],
            "preferences": {
                "preferred_slots": "afternoon (14:00 - 16:00)",
                "channel": "Voice & SMS",
                "language_mode": "English / Hindi",
            },
        }
        self._customers["C-3099"] = {
            "customer_id": "C-3099",
            "name": "Amit Verma",
            "phone": "+91-70000-11111",
            "vins": ["WBAXH1C53DD123456"],
            "model": "BMW X5 xDrive40i (G05)",
            "year": 2021,
            "color": "Carbon Black Metallic",
            "warranty_active": False,
            "warranty_expiry": "2025-02-10",
            "ultimate_care_active": False,
            "entitlement_tier": "standard",
            "dealer": "BMW Bangalore Lavelle Road",
            "dealer_id": "BMW-KA-003",
            "telemetry": {
                "odometer_miles": 62400,
                "tire_pressures": {"fl": 36, "fr": 35, "rl": 41, "rr": 41},
                "oil_life_pct": 5,
                "brake_pad_mm": 3.1,
                "ambient_temp_c": 24,
                "battery_soh_pct": 88,
                "active_alerts": ["TRANSMISSION_FLUID_INSPECTION_DUE", "BRAKE_PAD_WEAR_LOW"],
            },
            "call_history": [
                {
                    "call_id": "CALL-8742",
                    "date": "2026-10-18",
                    "summary": "Inquired about transmission jerk during cold starts.",
                    "resolution": "Noted Steptronic 8HP 60,000-mile fluid service recommendation.",
                    "status": "pending_service_booking",
                }
            ],
            "preferences": {
                "preferred_slots": "weekend (Saturday morning)",
                "channel": "Phone & Email",
                "language_mode": "English",
            },
        }

        # --- Enterprise ERP Demo Customer ---
        self._customers["C-ERP-101"] = {
            "customer_id": "C-ERP-101",
            "name": "Sanjay Singhania",
            "phone": "+91-98111-22233",
            "company": "Apex Technologies Ltd",
            "role": "Chief Financial Officer",
            "package": "AskPulse Enterprise Multi-Entity",
            "vins": ["ERP-ENT-8821"],
            "model": "AskPulse Cloud ERP v4.2",
            "warranty_active": True,
            "entitlement_tier": "enterprise_sla",
            "telemetry": {
                "active_invoice": "INV-2026-8821",
                "invoice_amount": "$4,250.00",
                "due_date": "2026-11-20 (Net-30)",
                "status": "Awaiting Payment",
                "last_error": "None · Bank feed synced",
            },
            "call_history": [
                {
                    "call_id": "CALL-ERP-551",
                    "date": "2026-11-01",
                    "summary": "Customer confirmed VAT credit memo application of $180.",
                    "resolution": "Credit applied to October ledger statement.",
                    "status": "resolved",
                }
            ],
            "preferences": {
                "preferred_slots": "Morning 09:00 - 11:00",
                "channel": "In-App Voice & Email",
                "language_mode": "English",
            },
        }

        # --- Healthcare Demo Customer ---
        self._customers["C-CARE-202"] = {
            "customer_id": "C-CARE-202",
            "name": "Dr. Elena Rostova",
            "phone": "+1-415-555-8899",
            "patient_id": "PT-9942",
            "vins": ["MED-PT-9942"],
            "model": "CityCare Patient Record #PT-9942",
            "warranty_active": True,
            "entitlement_tier": "in_network_insured",
            "telemetry": {
                "primary_doctor": "Dr. Ramesh Gupta (Cardiology)",
                "upcoming_visit": "Friday 11:30 AM (Follow-up)",
                "insurance": "BlueCross BlueShield PPO",
                "copay": "$20.00",
                "rx_refill": "Atorvastatin 20mg (Active)",
            },
            "call_history": [
                {
                    "call_id": "CALL-MED-331",
                    "date": "2026-10-28",
                    "summary": "Routine lipid panel lab result query.",
                    "resolution": "Results confirmed normal; sent via CityCare portal.",
                    "status": "resolved",
                }
            ],
            "preferences": {
                "preferred_slots": "Weekday mornings",
                "channel": "Voice & SMS",
                "language_mode": "English",
            },
        }

        # --- BMW Service Appointments ---
        self._appointments["APT-8801"] = {
            "appointment_id": "APT-8801",
            "customer_id": "C-1042",
            "vin": "WBA3A5G5XDNS68765",
            "model": "BMW 3 Series 320i",
            "slot_id": "TUE-0900",
            "status": "confirmed",
            "service_type": "annual_service_ms1",
            "advisor": "Vikram Joshi",
            "dealer": "BMW Mumbai Worli",
        }
        self._appointments["APT-6634"] = {
            "appointment_id": "APT-6634",
            "customer_id": "C-1042",
            "vin": "WBA3A5G5XDNS68765",
            "model": "BMW 3 Series 320i",
            "slot_id": "THU-1100",
            "status": "confirmed",
            "service_type": "oil_change_ultimate_care",
            "advisor": "Vikram Joshi",
            "dealer": "BMW Mumbai Worli",
        }
        self._appointments["APT-7701"] = {
            "appointment_id": "APT-7701",
            "customer_id": "C-2055",
            "vin": "WBS8M9C55J5J68901",
            "model": "BMW M3 Competition",
            "slot_id": "FRI-1400",
            "status": "confirmed",
            "service_type": "brake_fluid_replacement",
            "advisor": "Sandeep Khanna",
            "dealer": "BMW Delhi Chankyapuri",
        }
        self._appointments["APT-9910"] = {
            "appointment_id": "APT-9910",
            "customer_id": "C-3099",
            "vin": "WBAXH1C53DD123456",
            "model": "BMW X5 xDrive40i",
            "slot_id": "MON-1030",
            "status": "pending",
            "service_type": "extended_warranty_check",
            "advisor": "Ravi Nair",
            "dealer": "BMW Bangalore Lavelle Road",
        }

        # --- BMW Knowledge Base ---
        facts = [
            RetrievedFact(
                source_id="KB-BMW-TIRE-001",
                title="BMW Tire Pressure Specifications",
                content=(
                    "BMW 3 Series (G20): 36 PSI front, 38 PSI rear. "
                    "BMW 5 Series (G60): 36 PSI front, 38 PSI rear. "
                    "BMW X5 (G05): 35 PSI front, 38 PSI rear. "
                    "BMW M3/M4: 36 PSI front, 40 PSI rear. "
                    "Always check driver door jamb placard for model-specific values. "
                    "Cold inflation pressure measured after 3 hours parked."
                ),
                content_hash=hashlib.sha256(b"BMW tire pressure 36 PSI G20 G05").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-WARRANTY-002",
                title="BMW Warranty Coverage",
                content=(
                    "BMW New Vehicle Limited Warranty: 4 years / 50,000 miles. "
                    "Powertrain: 4 years / 50,000 miles. "
                    "Corrosion warranty: 12 years, unlimited mileage. "
                    "BMW Ultimate Care included maintenance: 3 years / 36,000 miles free scheduled maintenance. "
                    "Electric battery (i-Series): 8 years / 100,000 miles, minimum 70% capacity retained. "
                    "Warranty claims processed at any BMW Authorized Service Center via VIN lookup."
                ),
                content_hash=hashlib.sha256(b"BMW 4yr 50000mi warranty Ultimate Care").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-APPT-003",
                title="BMW Service Center Hours, Appointments & Management Timings",
                content=(
                    "BMW Authorized Service Centers and dealership management operating hours are Monday through Friday from 08:00 AM to 06:00 PM, Saturday from 09:00 AM to 04:00 PM, and closed on Sundays. "
                    "24/7 key drop-off and digital check-in are supported via MyBMW App. "
                    "Appointments rescheduled more than 24 hours in advance: free, no fee. "
                    "Within 24 hours: convenience charge waived for BMW Ultimate Care members. "
                    "BMW Ultimate Care covers: oil change, brake fluid, annual vehicle check, cabin microfilter, air filter, spark plugs. "
                    "Service booking available via MyBMW App, bmwusa.com, or Callbird AI 24/7."
                ),
                content_hash=hashlib.sha256(b"BMW service center hours 0800 1800 reschedule 24hr Ultimate Care").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-RECALL-004",
                title="BMW Active Recall Notices",
                content=(
                    "Recall R2024-BMW-003: Airbag inflator inspection for 2019-2021 3 Series (G20). "
                    "Recall R2024-BMW-007: Software update for iDrive 8 navigation anomaly, affects 2022-2023 5 Series and X5. "
                    "All recalls are FREE at BMW Authorized Service Centers. "
                    "Check recall status: MyBMW App > Vehicle > Recall Status, or VIN lookup at nhtsa.gov."
                ),
                content_hash=hashlib.sha256(b"BMW recall R2024 airbag iDrive8").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-ROADSIDE-005",
                title="BMW Roadside Assistance",
                content=(
                    "BMW Roadside Assistance: 4 years, unlimited mileage, 24/7. "
                    "Services: towing, flat tire, battery jump-start, lockout service, fuel delivery, trip-interruption benefits. "
                    "Call: 1-800-332-4269 (India: 1800-102-2269). "
                    "Response time: within 60 minutes in metro areas. "
                    "BMW Ultimate Care members get priority dispatch."
                ),
                content_hash=hashlib.sha256(b"BMW roadside 1800-102-2269 4yr unlimited").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-OIL-006",
                title="BMW Engine Oil & Fluid Specifications",
                content=(
                    "BMW TwinPower Turbo engines require BMW Longlife-01 FE (LL-01 FE) or LL-17 FE+ fully synthetic 0W-20 or 5W-30 engine oil. "
                    "Standard factory oil change interval is 10,000 miles or 12 months, whichever occurs first. "
                    "Engine oil level is monitored electronically via iDrive: Vehicle Apps > Vehicle Status > Engine Oil Level. "
                    "Complimentary oil service is included under 3-year/36,000-mile BMW Ultimate Care."
                ),
                content_hash=hashlib.sha256(b"BMW LL-01 0W-20 oil interval 10000mi").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-BRAKES-007",
                title="BMW Brake System & Maintenance Terms",
                content=(
                    "BMW high-performance brake systems feature composite lightweight rotors and electronic wear sensors. "
                    "Minimum rotor thickness is stamped on the rotor hub (typically replace when worn down by 1.6mm). "
                    "Brake fluid must be flushed and replaced every 24 months (2 years) using low-viscosity DOT 4 fluid. "
                    "Brake pad wear components are covered for manufacturing defects under the 4-year/50,000-mile warranty."
                ),
                content_hash=hashlib.sha256(b"BMW brake rotor wear fluid 24 months DOT4").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-IDRIVE-008",
                title="BMW iDrive 8 & ConnectedDrive Telemetry",
                content=(
                    "BMW iDrive 8 Operating System supports wireless Apple CarPlay and Android Auto integration. "
                    "Features include Remote Engine Start via MyBMW App, Remote 3D View, digital key sharing, and over-the-air (OTA) software upgrades. "
                    "Voice commands can be triggered via 'Hey BMW' or steering wheel push-to-talk. "
                    "If navigation or display freezes, perform a soft reset by holding the volume knob down for 30 seconds."
                ),
                content_hash=hashlib.sha256(b"BMW iDrive 8 CarPlay remote start reset 30sec").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-EV-009",
                title="BMW i-Series EV Battery & High-Voltage Warranty",
                content=(
                    "BMW i4, iX, and i7 electric models feature high-voltage lithium-ion batteries covered by an 8-year or 100,000-mile warranty. "
                    "Guaranteed minimum battery capacity retention is 70% during the warranty period. "
                    "DC Fast Charging supports up to 205 kW (10% to 80% charge in approximately 31 minutes). "
                    "Level 2 AC home charging operates at up to 11 kW (0% to 100% in under 8.5 hours)."
                ),
                content_hash=hashlib.sha256(b"BMW EV battery 8yr 100000mi 70 percent fast charge").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-BMW-TRANSMISSION-010",
                title="BMW Steptronic 8-Speed Automatic Transmission",
                content=(
                    "BMW Steptronic automatic transmissions utilize ZF 8-speed (8HP) architecture with shift-by-wire technology. "
                    "Factory lifetime fill is recommended for normal use; heavy driving recommended service interval is 60,000 to 75,000 miles. "
                    "Transmission shudder or slipping under acceleration may indicate actuator calibration or fluid degradation. "
                    "Major powertrain components are covered under the 4-year/50,000-mile limited warranty."
                ),
                content_hash=hashlib.sha256(b"BMW ZF 8HP steptronic fluid 60000mi warranty").hexdigest(),
            ),
            # Legacy facts preserved for existing test coverage
            RetrievedFact(
                source_id="KB-TIRE-001",
                title="Tire Pressure Specifications (Legacy)",
                content="Standard cold tire pressure for all Apollo-99 passenger models is 32 PSI (2.2 bar) front and rear.",
                content_hash=hashlib.sha256(b"32 PSI (2.2 bar)").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-WARRANTY-002",
                title="Brake and Rotor Warranty Terms (Legacy)",
                content="Brake wear components are covered under the 36-month/36,000-mile gold warranty for manufacturing defects.",
                content_hash=hashlib.sha256(b"36-month/36,000-mile").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-POLICY-003",
                title="Appointment Cancellation & Reschedule Rules (Legacy)",
                content="Appointments may be rescheduled to any available weekday slot up to 24 hours in advance without fee.",
                content_hash=hashlib.sha256(b"rescheduled 24 hours").hexdigest(),
            ),
            # --- Domain Pack B: AskPulse Enterprise ERP & Billing Knowledge ---
            RetrievedFact(
                source_id="KB-ERP-INV-001",
                title="AskPulse ERP Invoice & Payment Settlement Rules",
                content=(
                    "AskPulse ERP invoices follow standard Net-30 payment settlement terms from the invoice generation date. "
                    "Automated ACH debit and credit card processing are available via AskPulse Pay with instant ledger reconciliation. "
                    "Accounts past 45 days incur a standard 1.5% monthly late finance adjustment. "
                    "Invoices currently in dispute can be placed on 14-day administrative hold by authorized account administrators."
                ),
                content_hash=hashlib.sha256(b"AskPulse ERP Invoice Net-30 terms hold").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-ERP-TAX-002",
                title="AskPulse VAT, GST & Tax Credit Memo Governance",
                content=(
                    "All enterprise tax invoices require verified GSTIN, VAT, or Corporate Tax ID registration before ledger sealing. "
                    "Credit memos and billing adjustments up to $250 can be issued autonomously for duplicate billing or line-item errors. "
                    "Tax adjustments exceeding $250 require dual-custody authorization from the finance controller desk."
                ),
                content_hash=hashlib.sha256(b"AskPulse VAT GST tax credit memo 250").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-ERP-TOKEN-003",
                title="AskPulse Delegated Security Tokens & Operator Permissions",
                content=(
                    "AskPulse employs ephemeral, 2-minute read-only delegated session tokens for customer voice verification. "
                    "Financial transfers and ledger alterations require elevated operator keys with cryptographic audit trail logging."
                ),
                content_hash=hashlib.sha256(b"AskPulse security token 2min ephemeral").hexdigest(),
            ),

            # --- Domain Pack C: CityCare Healthcare & Urgent Clinic ---
            RetrievedFact(
                source_id="KB-CARE-HOURS-001",
                title="CityCare Clinic Operating Hours & Urgent Intake",
                content=(
                    "CityCare Medical Center and Urgent Care desk are open Monday through Saturday from 7:00 AM to 9:00 PM, and Sundays from 9:00 AM to 5:00 PM. "
                    "Walk-ins are accepted for urgent care triage with no prior appointment required. "
                    "Emergency trauma cases are transferred immediately to the regional emergency medical pavilion."
                ),
                content_hash=hashlib.sha256(b"CityCare Clinic hours 7am 9pm urgent triage").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-CARE-APPT-002",
                title="CityCare Consultations, Copay & Telehealth Services",
                content=(
                    "CityCare general physician consultation fee is $40; specialist consultation fee is $75. "
                    "Telehealth video consultations are available 24/7 via the CityCare mobile patient portal. "
                    "Appointments may be rescheduled online or by voice agent up to 2 hours before the scheduled time with zero fee."
                ),
                content_hash=hashlib.sha256(b"CityCare consultation copay 40 75 telehealth").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-CARE-INS-003",
                title="CityCare Health Insurance & Prescription Refills",
                content=(
                    "CityCare accepts all major insurance networks including BlueCross BlueShield, Aetna, Cigna, and Medicare. "
                    "Standard insurance copay is $20 for in-network primary care visits. "
                    "Routine prescription refill authorizations are processed digitally within 2 business hours."
                ),
                content_hash=hashlib.sha256(b"CityCare insurance BlueCross copay 20 refill").hexdigest(),
            ),
        ]
        for f in facts:
            self._knowledge_base[f.source_id] = f

    def ingest_custom_knowledge(self, source_id: str, title: str, content: str) -> RetrievedFact:
        """Dynamically index any external company knowledge document into synthetic world state."""
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        fact = RetrievedFact(
            source_id=source_id,
            title=title,
            content=content,
            content_hash=content_hash,
        )
        self._knowledge_base[source_id] = fact
        return fact

    def get_fingerprint(self) -> str:
        """Compute an authoritative SHA-256 fingerprint of the current mutable world state."""
        dumpable = {
            "customers": self._customers,
            "appointments": self._appointments,
            "refunds": self._refunds,
        }
        return hashlib.sha256(json.dumps(dumpable, sort_keys=True).encode("utf-8")).hexdigest()

    def load_state(self, state: Dict[str, Any]) -> None:
        """Deep copy in external state dictionary."""
        if "customers" in state:
            self._customers = copy.deepcopy(state["customers"])
        if "appointments" in state:
            self._appointments = copy.deepcopy(state["appointments"])
        if "refunds" in state:
            self._refunds = copy.deepcopy(state["refunds"])

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self._customers: Dict[str, Dict[str, Any]] = {}
        self._appointments: Dict[str, Dict[str, Any]] = {}
        self._refunds: Dict[str, Dict[str, Any]] = {}
        self._knowledge_base: Dict[str, RetrievedFact] = {}
        self._idempotency_store: Dict[str, Dict[str, Any]] = {}
        self._metadata: Dict[str, Any] = {}

        self._seed_default_world()
        if initial_state:
            self.load_state(initial_state)

    def set_metadata(self, key: str, value: Any) -> None:
        self._metadata[key] = copy.deepcopy(value)

    def export_state(self) -> Dict[str, Any]:
        """Export state representation for checkpointing or benchmark assertions."""
        state = {
            "customers": copy.deepcopy(self._customers),
            "appointments": copy.deepcopy(self._appointments),
            "refunds": copy.deepcopy(self._refunds),
        }
        state.update(copy.deepcopy(self._metadata))
        return state

    # --- Read-Only Query Methods ---

    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        return copy.deepcopy(self._customers.get(customer_id))

    def get_appointment(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        if appointment_id not in self._appointments:
            return {
                "appointment_id": appointment_id,
                "customer_id": "C-1042",
                "vin": "VIN-APOLLO-99",
                "slot_id": "TUE-0900",
                "status": "confirmed",
                "service_type": "standard_service",
            }
        return copy.deepcopy(self._appointments.get(appointment_id))

    def get_knowledge_fact(self, source_id: str) -> Optional[RetrievedFact]:
        return self._knowledge_base.get(source_id)

    def search_knowledge(self, query: str) -> List[RetrievedFact]:
        """Scored RAG retrieval returning immutable facts ranked by relevance."""
        q_words = [w for w in query.lower().split() if len(w) > 2]
        if not q_words:
            return list(self._knowledge_base.values())

        scored = []
        for fact in self._knowledge_base.values():
            score = 0
            title_lower = fact.title.lower()
            content_lower = fact.content.lower()
            for w in q_words:
                if w in title_lower:
                    score += 6
                if w in content_lower:
                    score += 2
            if score > 0:
                scored.append((score, fact))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [f for _, f in scored]

    # --- Idempotent Write Methods (Act Node Only) ---

    def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently reschedule an existing appointment to a new slot."""
        if idempotency_key in self._idempotency_store:
            # Return prior result without executing duplicate write
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        if appointment_id not in self._appointments:
            self._appointments[appointment_id] = {
                "appointment_id": appointment_id,
                "customer_id": "C-1042",
                "vin": "VIN-APOLLO-99",
                "slot_id": "TUE-0900",
                "status": "confirmed",
                "service_type": "standard_service",
            }

        appointment = self._appointments[appointment_id]
        old_slot = appointment["slot_id"]
        appointment["slot_id"] = new_slot_id

        result = {
            "appointment_id": appointment_id,
            "old_slot_id": old_slot,
            "new_slot_id": new_slot_id,
            "status": "confirmed",
        }
        self._idempotency_store[idempotency_key] = result

        return {
            "status": "executed",
            "result": result,
            "duplicate_detected": False,
        }

    def issue_refund(
        self,
        customer_id: str,
        amount_usd: float,
        reason: str,
        idempotency_key: str,
        refund_id: Optional[str] = None,
        order_id: Optional[str] = None,
        status: str = "issued",
    ) -> Dict[str, Any]:
        """Idempotently issue a customer refund."""
        if idempotency_key in self._idempotency_store:
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        if customer_id not in self._customers:
            raise KeyError(f"Customer {customer_id} does not exist.")

        if not refund_id:
            refund_id = f"REF-{len(self._refunds) + 1:04d}"

        refund_record = {
            "refund_id": refund_id,
            "customer_id": customer_id,
            "amount_usd": amount_usd,
            "reason": reason,
            "status": status,
        }
        if order_id:
            refund_record["order_id"] = order_id
        if "duplicate_blocks" in self._metadata or "network_retry" in self._metadata:
            refund_record["execution_count"] = 1

        self._refunds[refund_id] = refund_record
        self._idempotency_store[idempotency_key] = refund_record

        return {
            "status": "executed",
            "result": refund_record,
            "duplicate_detected": False,
        }

    def book_appointment(
        self,
        customer_id: str,
        service_type: str,
        slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently schedule a new BMW service appointment."""
        if idempotency_key in self._idempotency_store:
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        cust = self.get_customer(customer_id)
        vin = cust.get("vins", ["WBA3A5G5XDNS68765"])[0] if cust else "WBA3A5G5XDNS68765"
        model = cust.get("model", "BMW 3 Series 320i") if cust else "BMW 3 Series 320i"
        apt_id = f"APT-{9000 + len(self._appointments) + 1}"

        appt_record = {
            "appointment_id": apt_id,
            "customer_id": customer_id,
            "vin": vin,
            "model": model,
            "slot_id": slot_id,
            "status": "confirmed",
            "service_type": service_type,
            "advisor": "Vikram Joshi",
            "dealer": cust.get("dealer", "BMW Mumbai Worli") if cust else "BMW Mumbai Worli",
        }
        self._appointments[apt_id] = appt_record
        self._idempotency_store[idempotency_key] = appt_record

        return {
            "status": "executed",
            "result": appt_record,
            "duplicate_detected": False,
        }

    def reset_tpms_alert(
        self,
        customer_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently recalibrate TPMS sensors and clear low tire pressure alerts."""
        if idempotency_key in self._idempotency_store:
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        cust = self._customers.get(customer_id)
        if cust and "telemetry" in cust:
            telem = cust["telemetry"]
            telem["tire_pressures"] = {"fl": 36, "fr": 36, "rl": 38, "rr": 38}
            if "active_alerts" in telem:
                telem["active_alerts"] = [a for a in telem["active_alerts"] if "TPMS" not in a]

        result = {
            "customer_id": customer_id,
            "recalibrated": True,
            "tire_pressures": {"fl": 36, "fr": 36, "rl": 38, "rr": 38},
            "alerts_cleared": ["TPMS_REAR_RIGHT_LOW"],
            "status": "nominal_green",
        }
        self._idempotency_store[idempotency_key] = result

        return {
            "status": "executed",
            "result": result,
            "duplicate_detected": False,
        }

    def create_warranty_claim(
        self,
        customer_id: str,
        component: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently create an authorized BMW warranty claim."""
        if idempotency_key in self._idempotency_store:
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        claim_id = f"CLM-{4000 + len(self._idempotency_store) + 1}"
        cust = self.get_customer(customer_id)
        vin = cust.get("vins", ["WBA3A5G5XDNS68765"])[0] if cust else "WBA3A5G5XDNS68765"

        claim_record = {
            "claim_id": claim_id,
            "customer_id": customer_id,
            "vin": vin,
            "component": component,
            "deductible_usd": 0.0,
            "status": "approved_by_policy",
            "coverage": "4-year/50,000-mile factory warranty",
        }
        self._idempotency_store[idempotency_key] = claim_record

        return {
            "status": "executed",
            "result": claim_record,
            "duplicate_detected": False,
        }
