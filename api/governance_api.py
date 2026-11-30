from fastapi import APIRouter, WebSocket
from typing import List, Dict
import asyncio
from datetime import datetime
import hashlib

router = APIRouter(prefix="/api/v1/governance")
policy_checks: List[Dict] = []

@router.get("/checks")
async def get_policy_checks():
    return {"checks": policy_checks[-50:]}

@router.websocket("/ws")
async def governance_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            if policy_checks:
                await websocket.send_json(policy_checks[-1])
            await asyncio.sleep(0.1)
    except:
        pass

def log_policy_check(command: str, allowed: bool, reason: str, policy: str):
    policy_checks.append({
        "timestamp": datetime.now().isoformat(),
        "command": command,
        "allowed": allowed,
        "reason": reason,
        "policy": policy,
        "hash": hashlib.sha256(command.encode()).hexdigest()[:16]
    })
