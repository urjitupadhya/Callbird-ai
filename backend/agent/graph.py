"""Linear 7-node LangGraph state machine orchestrating governed workflow execution."""

from __future__ import annotations

from typing import Any, Dict, Optional
from langgraph.graph import StateGraph, END
from agent.nodes.act import create_act_node
from agent.nodes.approval import create_approval_node
from agent.nodes.decide import decide_node
from agent.nodes.gather import create_gather_node
from agent.nodes.policy_check import create_policy_check_node
from agent.nodes.reply import reply_node
from agent.nodes.triage import triage_node
from agent.state import WorkflowState
from domain.audit_ledger import AuditLedger
from domain.policy_engine import PolicyEngine
from domain.synthetic_world import SyntheticWorld


def create_helpdesk_graph(
    world: SyntheticWorld,
    audit_ledger: AuditLedger,
    approver_script: Optional[Dict[str, Any]] = None,
):
    """Factory compiling the canonical 7-node governed LangGraph workflow."""
    policy_engine = PolicyEngine()

    workflow = StateGraph(WorkflowState)

    # 1. Register Nodes
    workflow.add_node("triage", triage_node)
    workflow.add_node("gather", create_gather_node(world))
    workflow.add_node("decide", decide_node)
    workflow.add_node("policy_check", create_policy_check_node(policy_engine, world))
    workflow.add_node("approval", create_approval_node(world, simulated_script=approver_script))
    workflow.add_node("act", create_act_node(world, audit_ledger))
    workflow.add_node("reply", reply_node)

    # 2. Define Routing Logic
    def route_after_triage(state: WorkflowState) -> str:
        return "reply" if state.get("escalated") else "gather"

    def route_after_policy(state: WorkflowState) -> str:
        return "reply" if state.get("escalated") else "approval"

    # 3. Add Edges
    workflow.set_entry_point("triage")
    workflow.add_conditional_edges("triage", route_after_triage, {"reply": "reply", "gather": "gather"})
    workflow.add_edge("gather", "decide")
    workflow.add_edge("decide", "policy_check")
    workflow.add_conditional_edges("policy_check", route_after_policy, {"reply": "reply", "approval": "approval"})
    workflow.add_edge("approval", "act")
    workflow.add_edge("act", "reply")
    workflow.add_edge("reply", END)

    return workflow.compile()
