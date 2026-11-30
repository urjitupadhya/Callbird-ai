# Legacy Backend Mirror - AI Agent + API

This directory is retained for evaluation compatibility. It duplicates older
modules and is not the deployable application. Start the canonical root app
from the repository root with `make backend` or `uvicorn api.app:app`.
Production startup from this legacy package is deliberately blocked.

Python-based AI agent with LangGraph state machine and FastAPI REST API.

## 🎯 What's Here

- **Agent Nodes** (`agent/nodes/`) - 7-node brain: triage → gather → decide → policy_check → approval → act → reply
- **Policy Engine** (`domain/policy_engine.py`) - Deterministic Python rules (A0-A3 ladder)
- **Audit Ledger** (`domain/audit_ledger.py`) - SHA-256 hash chain
- **Adapters** (`adapters/`) - CRM, Knowledge Base, Calendar integrations
- **API** (`api/app.py`) - FastAPI REST endpoints

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run API server
python api/app.py
# or
uvicorn api.app:app --reload

# Access:
# - API: http://localhost:8000
# - Docs: http://localhost:8000/docs
```

## 📁 Structure

```
backend/
├── adapters/           # External system integrations
│   ├── base.py
│   ├── zammad.py      # CRM adapter
│   └── fake.py        # Mock adapter for testing
├── agent/
│   ├── nodes/         # LangGraph nodes
│   │   ├── triage.py
│   │   ├── gather.py
│   │   ├── decide.py
│   │   ├── policy_check.py
│   │   ├── approval.py
│   │   ├── act.py
│   │   └── reply.py
│   ├── prompts/       # Jinja2 templates
│   ├── graph.py       # LangGraph workflow
│   └── state.py       # State schema
├── api/
│   └── app.py         # FastAPI application
├── core/
│   ├── config.py      # Configuration
│   └── schemas.py     # Pydantic models
├── domain/
│   ├── policy_engine.py    # Policy rules
│   ├── audit_ledger.py     # Hash chain
│   └── synthetic_world.py  # Tool mocks
├── voice/             # Voice telephony (future)
├── requirements.txt
└── pyproject.toml
```

## 🔧 Key Components

### The 7 Nodes

1. **triage** - Isolates untrusted input, detects language, blocks injection
2. **gather** - Reads CRM + knowledge base (read-only)
3. **decide** - Proposes typed actions (cannot execute)
4. **policy_check** - Runs deterministic Python checks
5. **approval** - Pauses for human review (high-risk actions)
6. **act** - Executes action with idempotency key
7. **reply** - Formats spoken response

### Policy Engine

```python
from domain.policy_engine import PolicyEngine

engine = PolicyEngine()
result = engine.check(action={
    "type": "refund",
    "amount": 900
})

# Returns: PolicyViolation("Exceeds $250 cap")
```

### Audit Ledger

```python
from domain.audit_ledger import AuditLedger

ledger = AuditLedger()
ledger.append(
    event_type="action_executed",
    data={"action": "refund", "amount": 180}
)

# Tamper-evident: changing one block breaks the chain
```

## 🧪 Testing

```bash
# Run all backend tests
pytest tests/ -v

# Run specific test
pytest tests/test_policy_engine.py -v

# With coverage
pytest tests/ --cov=. --cov-report=html
```

## 📡 API Endpoints

### POST /api/call
Execute a single ticket through the agent.

```bash
curl -X POST http://localhost:8000/api/call \
  -H "Content-Type: application/json" \
  -d '{
    "ticket_text": "My tire pressure light is on",
    "customer_id": "C-1042",
    "language": "en"
  }'
```

**Response:**
```json
{
  "final_reply": "Your tire pressure should be 32 PSI front, 35 PSI rear [KB-TIRE-001].",
  "actions_taken": [],
  "trace": [...],
  "audit_hash": "a3f9...c21d"
}
```

### POST /api/approval/respond
Respond to pending approval.

```bash
curl -X POST http://localhost:8000/api/approval/respond \
  -H "Content-Type: application/json" \
  -d '{
    "approval_id": "APV-123",
    "decision": "approve",
    "operator_id": "OP-001"
  }'
```

### GET /api/ledger
Retrieve audit ledger.

```bash
curl http://localhost:8000/api/ledger?ticket_id=T-001
```

## ⚙️ Configuration

### Environment Variables

Create `.env` file:

```env
# LLM APIs
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Voice
ELEVENLABS_API_KEY=...
DEEPGRAM_API_KEY=...

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/voive

# Adapters
ZAMMAD_URL=https://your-zammad.com
ZAMMAD_TOKEN=...

# Autonomy
MAX_REFUND_AMOUNT=250
APPROVAL_REQUIRED_THRESHOLD=200
```

### Policy Configuration

Edit `domain/policy_engine.py`:

```python
POLICIES = {
    "refund": {
        "max_amount": 250,
        "requires_approval_above": 100,
    },
    "appointment": {
        "max_reschedules_per_day": 3,
        "min_notice_hours": 24,
    }
}
```

## 🚀 Deployment

### Docker

```bash
cd backend
docker build -t voive-backend .
docker run -p 8000:8000 voive-backend
```

### AWS Lambda

```bash
# Install serverless framework
npm install -g serverless

# Deploy
serverless deploy --stage production
```

### Cloud Run

```bash
gcloud run deploy voive-backend \
  --source . \
  --platform managed \
  --region us-central1
```

## 📊 Performance

- **Latency:** ~2-3s per ticket (including LLM calls)
- **Throughput:** ~100 tickets/minute (single instance)
- **Cost:** ~$0.06 per ticket (Claude Sonnet 3.5)

## 🐛 Troubleshooting

### "ModuleNotFoundError"
```bash
pip install -r requirements.txt
```

### "Database connection failed"
```bash
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector
```

### "LLM API error"
Check your API keys in `.env`

---

**Owned by:** Antigravity (Execution Lead)  
**Status:** v0.1 Ready for Integration
