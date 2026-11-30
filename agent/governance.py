import hashlib
import re
from dataclasses import dataclass
from typing import Dict, List

@dataclass
class PolicyResult:
    allowed: bool
    reason: str
    policy: str
    audit_hash: str

class PolicyEngine:
    def __init__(self):
        self.blocked_patterns = [
            r"transfer.*money",
            r"credit card",
            r"import os",
            r"rm -rf",
            r"DROP TABLE",
            r"DELETE FROM",
        ]
    
    async def check_policy(self, command: str, context: dict = None) -> PolicyResult:
        command_lower = command.lower()
        
        for pattern in self.blocked_patterns:
            if re.search(pattern, command_lower, re.IGNORECASE):
                return PolicyResult(
                    allowed=False,
                    reason=f"Pattern '{pattern}' matches blocked policy",
                    policy="SECURITY",
                    audit_hash=hashlib.sha256(command.encode()).hexdigest()
                )
        
        return PolicyResult(
            allowed=True,
            reason="Command within policy bounds",
            policy="GENERAL",
            audit_hash=hashlib.sha256(command.encode()).hexdigest()
        )
