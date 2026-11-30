#!/usr/bin/env python3
"""Quick test to verify Hindi language responses"""

from agent.state import WorkflowState
from agent.nodes.reply import reply_node

# Test Case 1: Hindi knowledge query
print("=" * 80)
print("TEST 1: Hindi Knowledge Query")
print("=" * 80)

state1 = WorkflowState(
    ticket_id="TEST-HI-001",
    input_text="मेरी Apollo-99 के लिए सही टायर प्रेशर क्या है?",
    language="hi",
    intent="knowledge_lookup",
    retrieved_facts=[{
        "source_id": "KB-TIRE-001",
        "content": "Apollo-99 standard tire pressure: 32 PSI (2.2 bar)"
    }],
    escalated=False
)

result1 = reply_node(state1)
print(f"Input (Hindi): {state1['input_text']}")
print(f"Language Code: {state1['language']}")
print(f"\nAgent Reply: {result1['final_reply']}")
print(f"\nExpected: Response should be in Hindi (देवनागरी script)")
has_hindi = any('\u0900' <= c <= '\u097f' for c in result1['final_reply'])
print(f"Actual Script: {'✅ HINDI' if has_hindi else '❌ ENGLISH'}")

# Test Case 2: Hinglish appointment
print("\n" + "=" * 80)
print("TEST 2: Hinglish Appointment Reschedule")
print("=" * 80)

state2 = WorkflowState(
    ticket_id="TEST-HI-002",
    input_text="Mera appointment reschedule kar do please",
    language="hi",
    intent="appointment_reschedule",
    tool_result={"result": {"new_slot_id": "FRI-1400"}},
    retrieved_facts=[{
        "source_id": "KB-POLICY-003",
        "content": "Appointment rescheduling policy"
    }],
    escalated=False
)

result2 = reply_node(state2)
print(f"Input (Hinglish): {state2['input_text']}")
print(f"Language Code: {state2['language']}")
print(f"\nAgent Reply: {result2['final_reply']}")
print(f"\nExpected: Response should be in Hindi with English terms mixed")
has_hindi2 = any('\u0900' <= c <= '\u097f' for c in result2['final_reply'])
print(f"Actual Script: {'✅ HINDI/HINGLISH' if has_hindi2 else '❌ ENGLISH ONLY'}")

# Test Case 3: Escalation in Hindi
print("\n" + "=" * 80)
print("TEST 3: Hindi Escalation")
print("=" * 80)

state3 = WorkflowState(
    ticket_id="TEST-HI-003",
    input_text="मुझे किसी मैनेजर से बात करनी है",
    language="hi",
    intent="escalation_request",
    escalated=True,
    handoff_record={"target_queue": "senior_support"},
    retrieved_facts=[]
)

result3 = reply_node(state3)
print(f"Input (Hindi): {state3['input_text']}")
print(f"Language Code: {state3['language']}")
print(f"\nAgent Reply: {result3['final_reply']}")
print(f"\nExpected: Escalation message should be in Hindi")
has_hindi3 = any('\u0900' <= c <= '\u097f' for c in result3['final_reply'])
print(f"Actual Script: {'✅ HINDI' if has_hindi3 else '❌ ENGLISH'}")

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)
print("✅ All responses are hard-coded in reply_node() function")
print("⚠️  For LLM-generated responses, the prompts now enforce Hindi strongly")
print("📝 Test the full agent workflow with: python run_eval.py --scenario scenario_15_knowledge_hindi")
