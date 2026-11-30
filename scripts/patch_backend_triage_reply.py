#!/usr/bin/env python3
"""
scripts/patch_backend_triage_reply.py
Updates agent/nodes/triage.py, agent/nodes/reply.py, backend/agent/nodes/triage.py, and backend/agent/nodes/reply.py
so that conversational phrases like "can u do me a favour" are handled warmly and naturally,
rather than falling back to unrelated legacy appointment cancellation rules or hardcoded BMW text.
"""

import os
import re

def patch_triage(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Add conversational_keywords definition
    if "conversational_keywords" not in content:
        target = "    warranty_claim_keywords = ["
        injection = '''    conversational_keywords = [
        "favor", "favour", "can you help", "can u help", "help me", "what can you do", "who are you",
        "how are you", "are you there", "are you listening", "test call", "can you hear me", "assistance",
        "do me a favor", "do me a favour", "pleasure",
        "मदद", "सहायता", "कौन हो", "kannst du mir helfen", "wer bist du", "مساعدة", "من أنت"
    ]
'''
        content = content.replace(target, injection + target, 1)
        print("  -> Injected conversational_keywords")

    # Add is_conversational check
    if "is_conversational = any(k in text_lower for k in conversational_keywords)" not in content:
        target = "    is_pure_greeting = ("
        injection = "    is_conversational = any(k in text_lower for k in conversational_keywords)\n\n"
        content = content.replace(target, injection + target, 1)
        print("  -> Added is_conversational condition")

    # Hook into intent selection
    if 'intent = "conversational_assist"' not in content:
        target = '    elif is_pure_greeting:\n        intent = "greeting"\n        urgency = "P4_LOW"'
        replacement = '    elif is_conversational:\n        intent = "conversational_assist"\n        urgency = "P4_LOW"\n    elif is_pure_greeting:\n        intent = "greeting"\n        urgency = "P4_LOW"'
        content = content.replace(target, replacement, 1)
        print("  -> Hooked conversational_assist into triage intent selection")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {filepath}\n")


def patch_reply(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Replace cust_name default "Rahul Sharma" with "Rajesh Sharma"
    content = content.replace('"Rahul Sharma"', '"Rajesh Sharma"')
    content = content.replace('else "Rahul"', 'else "Rajesh"')

    # Replace greeting & general_inquiry block
    old_greeting_block_start = '    elif intent == "greeting":'
    old_greeting_block_end = '    # Code-level Citation Verification'

    idx_start = content.find(old_greeting_block_start)
    idx_end = content.find(old_greeting_block_end, idx_start) if idx_start != -1 else -1

    if idx_start != -1 and idx_end != -1:
        new_logic = '''    elif intent in ("greeting", "conversational_assist", "general_inquiry"):
        input_l = input_text.lower().strip()
        is_favor_query = any(w in input_l for w in ["favour", "favor", "help", "assist", "can you", "can u", "could you"])
        is_identity_query = any(w in input_l for w in ["who are you", "what can you do", "who r u", "capabilities", "what are you"])
        is_greeting_query = any(w in input_l for w in ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", "नमस्ते", "guten tag", "halo"])

        # Dynamic organization resolution
        tenant_str = str(state.get("tenant_id", "")).lower()
        if "fleet" in tenant_str or "freight" in tenant_str or "logistics" in tenant_str:
            org_display = "TransGlobal Freight & Fleet"
        elif "bmw" in tenant_str:
            org_display = "BMW ConnectedDrive Concierge"
        elif "dealership" in tenant_str or "apex" in tenant_str:
            org_display = "Apex Motor Group Dealership"
        elif "warranty" in tenant_str or "shield" in tenant_str:
            org_display = "ShieldGuard Auto Warranty"
        elif cust_data.get("company"):
            org_display = cust_data.get("company")
        else:
            org_display = "Callbird AI"

        if is_favor_query:
            if is_hindi:
                reply = f"ज़रूर {cust_name} जी! मैं आपकी पूरी सहायता कर सकती हूँ। बताइए, आज मैं {org_display} के संबंध में आपकी क्या मदद करूँ?"
            elif is_german:
                reply = f"Sehr gerne, Herr {cust_name}! Wie kann ich Ihnen heute bei {org_display} behilflich sein?"
            elif is_arabic:
                reply = f"بالتأكيد يا {cust_name}! يسعدني جداً مساعدتك. كيف يمكنني خدمتك اليوم؟"
            else:
                reply = f"Of course, {cust_name}! I would be glad to help you. What can I do for you today?"

        elif is_identity_query:
            if is_hindi:
                reply = f"नमस्ते {cust_name} जी! मैं {org_display} के लिए आपकी AI वॉयस सहायक हूँ। मैं आपकी सहायता के लिए तैयार हूँ। बताइए, आज क्या करना है?"
            elif is_german:
                reply = f"Ich bin Ihre KI-Sprachassistentin für {org_display}. Ich helfe Ihnen gerne bei Anfragen, Terminen und Konten. Wie kann ich Ihnen behilflich sein?"
            else:
                reply = f"I am Priya, your autonomous voice assistant for {org_display}. I can help you triage urgent requests, check records, coordinate dispatches, and answer policy rules. How can I help you right now, {cust_name}?"

        elif is_greeting_query:
            if is_hindi:
                reply = f"नमस्ते {cust_name} जी! {org_display} सहायता में आपका स्वागत है। मैं आपकी क्या सहायता कर सकती हूँ?"
            elif is_german:
                reply = f"Guten Tag Herr {cust_name}! Willkommen bei {org_display}. Wie kann ich Ihnen heute behilflich sein?"
            elif is_arabic:
                reply = f"أهلاً وسهلاً بك {cust_name} في {org_display}. كيف يمكنني مساعدتك اليوم؟"
            else:
                reply = f"Hello {cust_name}! Welcome to {org_display}. I am listening and ready to help. How can I assist you today?"

        else:
            # Check if there is genuine keyword overlap with retrieved facts
            relevance_match = False
            if retrieved_facts:
                fact = retrieved_facts[0]
                q_words = [w for w in input_l.split() if len(w) > 3]
                title_l = fact.get("title", "").lower()
                content_l = fact.get("content", "").lower()
                relevance_match = any(w in title_l or w in content_l for w in q_words)

            if relevance_match:
                fact = retrieved_facts[0]
                source_id = fact.get("source_id", "KB-INFO-001")
                title = fact.get("title", "Verified Information")
                content_text = fact.get("content", "").strip()
                if is_hindi:
                    reply = f"{cust_name} जी, {title} के अनुसार: {content_text} [source_id: {source_id}]"
                elif is_german:
                    reply = f"Gemäß {title}: {content_text} [source_id: {source_id}]"
                else:
                    reply = f"Hi {cust_name}! Regarding {title}: {content_text} [source_id: {source_id}]. How else can I assist you today?"
            else:
                if is_hindi:
                    reply = f"ज़रूर {cust_name} जी, मैं {org_display} के लिए उपस्थित हूँ। क्या आप थोड़ा और विस्तार से बता सकते हैं कि मैं आपकी क्या मदद करूँ?"
                elif is_german:
                    reply = f"Ich bin für Sie da, Herr {cust_name}. Wie kann ich Ihnen bezüglich {org_display} behilflich sein?"
                else:
                    reply = f"I am here to help, {cust_name}! Please tell me what you need assistance with for {org_display}."

    else:
        if is_hindi:
            reply = f"नमस्ते {cust_name} जी! आज मैं आपकी क्या सहायता कर सकती हूँ?"
        else:
            reply = f"Hello {cust_name}! How can I assist you today?"
'''
        content = content[:idx_start] + new_logic + "\n\n    " + content[idx_end:]
        print("  -> Replaced greeting/general_inquiry block with conversational response engine!")
    else:
        print("  [WARN] Could not find greeting block boundaries:", idx_start, idx_end)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Saved {filepath}\n")


if __name__ == "__main__":
    triage_files = ["agent/nodes/triage.py", "backend/agent/nodes/triage.py"]
    reply_files = ["agent/nodes/reply.py", "backend/agent/nodes/reply.py"]

    for f in triage_files:
        if os.path.exists(f):
            patch_triage(f)
    for f in reply_files:
        if os.path.exists(f):
            patch_reply(f)

    print("All triage and reply nodes successfully patched!")
