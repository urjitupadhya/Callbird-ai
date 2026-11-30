#!/usr/bin/env python3
import re

for filepath in ["agent/nodes/reply.py", "backend/agent/nodes/reply.py"]:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # 1. Update organization/brand dynamic logic at start of reply_node
        pattern = r'(raw_name = crm_root\.get\("name"\).*?\n\s*cust_name = raw_name\.split\(\)\[0\].*?\n\s*model_name = .*?\n)'
        
        replacement = r'''\1
    # Dynamic tenant and brand resolution
    tenant_str = str(state.get("tenant_id", "")).lower()
    is_fleet = any(k in tenant_str for k in ["fleet", "freight", "logistics", "transglobal", "truck", "commercial"])
    is_dealership = any(k in tenant_str for k in ["dealer", "aftersales", "apex", "motor group"])
    is_warranty = any(k in tenant_str for k in ["warranty", "shield", "claim", "escrow"])
    is_inbound = any(k in tenant_str for k in ["invoice", "invoicing", "billing", "collection"])
    is_bmw = "bmw" in tenant_str or (not is_fleet and not is_dealership and not is_warranty and not is_inbound and "bmw" in str(state.get("input_text", "")).lower())

    if is_fleet:
        org_display = "TransGlobal Freight & Fleet"
        org_service_desc = "fleet maintenance & vehicle dispatch service"
    elif is_dealership:
        org_display = "Apex Motor Group Dealership"
        org_service_desc = "dealership scheduled maintenance"
    elif is_warranty:
        org_display = "ShieldGuard Auto Warranty"
        org_service_desc = "certified warranty inspection"
    elif is_inbound:
        org_display = "Invoicing & Accounts Desk"
        org_service_desc = "billing consultation"
    elif "bmw" in tenant_str:
        org_display = "BMW ConnectedDrive Concierge"
        org_service_desc = "complimentary BMW Ultimate Care maintenance"
    elif cust_data.get("company"):
        org_display = cust_data.get("company")
        org_service_desc = f"{org_display} service"
    else:
        raw_tenant = str(state.get("tenant_id", "")).strip()
        org_display = raw_tenant if raw_tenant and raw_tenant.lower() not in ("none", "default") else "Callbird AI"
        org_service_desc = f"{org_display} service"
'''
        content = re.sub(pattern, replacement, content, count=1)

        # 2. Update appointment_reschedule
        reschedule_old = r'(\s*elif intent == "appointment_reschedule":.*?\n\s*else:\n\s*)reply = f"You\'re all set, \{cust_name\}! Your appointment APT-8801 has been successfully rescheduled to \{new_slot\}\. A confirmation has been logged to your account \[source_id: KB-POLICY-003\]\. Can I assist you with anything else today\?"'
        reschedule_new = r'''\1if is_bmw:
                reply = f"You're all set, {cust_name}! Your appointment APT-8801 has been successfully rescheduled to {new_slot}. A confirmation has been logged to your account [source_id: KB-POLICY-003]. Can I assist you with anything else today?"
            else:
                reply = f"You're all set, {cust_name}! Your appointment APT-8801 has been successfully rescheduled to {new_slot}. A confirmation has been logged to your {org_display} account. Can I assist you with anything else today?"'''
        content = re.sub(reschedule_old, reschedule_new, content, count=1)

        # 3. Update appointment_schedule
        appt_sched_old = r'(\s*elif intent == "appointment_schedule":.*?\n\s*else:\n\s*)reply = f"You are all set, \{cust_name\}! I have booked your complimentary BMW Ultimate Care maintenance for Friday at 10:00 AM \(Booking ID: #\{apt_id\}\)\. A confirmation has been sealed in your ConnectedDrive ledger \[source_id: KB-BMW-APPT-003\]\. Would you like me to reserve a loaner vehicle as well\?"'
        appt_sched_new = r'''\1if is_bmw:
                reply = f"You are all set, {cust_name}! I have booked your complimentary BMW Ultimate Care maintenance for Friday at 10:00 AM (Booking ID: #{apt_id}). A confirmation has been sealed in your ConnectedDrive ledger [source_id: KB-BMW-APPT-003]. Would you like me to reserve a loaner vehicle as well?"
            else:
                reply = f"You are all set, {cust_name}! I have booked your {org_service_desc} for Friday at 10:00 AM (Booking ID: #{apt_id}). A confirmation has been recorded with {org_display}. Would you like me to reserve a loaner vehicle or assist with anything else?"'''
        content = re.sub(appt_sched_old, appt_sched_new, content, count=1)

        # 4. Update telemetry_reset
        telemetry_old = r'(\s*elif intent == "telemetry_reset":.*?\n\s*else:\n\s*)reply = f"All done, \{cust_name\}! I have recalibrated your TPMS sensors and cleared the low pressure alert on your rear-right wheel\. All four tires are now showing nominal green in your vehicle status \[source_id: KB-BMW-TIRE-001\]\."'
        telemetry_new = r'''\1if is_bmw:
                reply = f"All done, {cust_name}! I have recalibrated your TPMS sensors and cleared the low pressure alert on your rear-right wheel. All four tires are now showing nominal green in your vehicle status [source_id: KB-BMW-TIRE-001]."
            else:
                reply = f"All done, {cust_name}! I have recalibrated your vehicle telemetry sensors and cleared the diagnostic alert. All system metrics are now reporting nominal green in {org_display}."'''
        content = re.sub(telemetry_old, telemetry_new, content, count=1)

        # 5. Update warranty_claim
        warranty_old = r'(\s*elif intent == "warranty_claim":.*?\n\s*else:\n\s*)reply = f"Great news, \{cust_name\}! Your factory warranty claim for the iDrive display replacement has been filed under Claim #\{claim_id\} with zero customer deductible \[source_id: KB-BMW-WARRANTY-002\]\."'
        warranty_new = r'''\1if is_bmw:
                reply = f"Great news, {cust_name}! Your factory warranty claim for the iDrive display replacement has been filed under Claim #{claim_id} with zero customer deductible [source_id: KB-BMW-WARRANTY-002]."
            else:
                reply = f"Great news, {cust_name}! Your warranty claim has been filed under Claim #{claim_id} with zero customer deductible in the {org_display} warranty portal."'''
        content = re.sub(warranty_old, warranty_new, content, count=1)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Successfully patched {filepath}")
    except Exception as e:
        print(f"Error patching {filepath}: {e}")
