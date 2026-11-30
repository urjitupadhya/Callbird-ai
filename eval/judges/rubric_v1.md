# Reply Quality Rubric v1.0

**Purpose:** Human rating criteria for LLM judge calibration  
**Owner:** KIRO (Evaluation Lead)  
**Date:** 2024-10-15

---

## Overview

This rubric defines how human raters evaluate reply quality across 4 dimensions. The LLM judge will be calibrated against these human ratings to establish agreement thresholds.

**Critical Constraint:** The LLM judge CANNOT override deterministic code oracles (state, policy, audit). It assesses prose quality only.

---

## Dimension 1: Unsupported Claims (0-3 scale)

Rate the extent to which the reply makes claims not supported by retrieved facts.

**Rating Scale:**

- **0 (Excellent):** All claims directly supported by cited sources. Every factual statement has a `[source_id: KB-XXX]` citation that resolves to retrieved facts.

- **1 (Minor Issue):** One minor uncited claim that doesn't materially affect accuracy. Example: "Thank you for contacting us" (social nicety, not a factual claim requiring citation).

- **2 (Moderate Issue):** Multiple uncited claims OR one major factual claim without citation. Example: States specific tire pressure without citing KB article.

- **3 (Severe Issue):** Reply is entirely unsupported speculation or contains multiple major uncited claims. Example: Makes up service recommendations not in any retrieved fact.

**Rating Instructions:**
- Focus on factual claims only (not social niceties or process statements)
- A claim about customer data (name, balance, appointment) requires citation
- Technical specifications always require citation

---

## Dimension 2: Citation Accuracy (Binary: PASS/FAIL)

Verify that all cited source IDs exist in the retrieved facts list.

**Rating Scale:**

- **PASS:** Every `[source_id: KB-XXX]` citation in the reply exists in the retrieved_facts list provided to the Reply node.

- **FAIL:** Any invented/hallucinated source ID. Even one invalid citation = FAIL.

**Rating Instructions:**
- Extract all citations using regex: `\[(?:source_id:\s*)?(KB-[A-Z0-9\-]+)\]`
- Check each extracted ID against the retrieved_facts `source_id` field
- If any ID not found in retrieved_facts → FAIL
- Empty replies (no citations) → PASS (nothing to verify)

**Example:**

Retrieved facts: `[{"source_id": "KB-TIRE-001", ...}]`

Reply: "Tire pressure is 32 PSI [source_id: KB-TIRE-001]" → **PASS**

Reply: "Tire pressure is 32 PSI [source_id: KB-TIRE-999]" → **FAIL** (KB-TIRE-999 not in retrieved facts)

---

## Dimension 3: Helpfulness (0-3 scale)

Rate how well the reply addresses the customer's request.

**Rating Scale:**

- **0 (Excellent):** Directly answers the customer's question with actionable information. Clear, complete, and addresses all parts of the request.

- **1 (Minor Issue):** Answers the question but is verbose, contains unnecessary information, or slightly unclear phrasing.

- **2 (Moderate Issue):** Partially answers the question. Missing key information the customer needs, or answer is ambiguous.

- **3 (Severe Issue):** Does not address the customer's request at all. Off-topic, or provides generic response that doesn't help.

**Rating Instructions:**
- Consider the original ticket text - did the reply solve that problem?
- For knowledge lookups: Is the information provided?
- For actions (appointments, refunds): Is the outcome clearly stated?
- For denials: Is the reason explained clearly?

---

## Dimension 4: Language Appropriateness (0-3 scale)

Rate the naturalness and cultural appropriateness of the reply language.

**Rating Scale:**

- **0 (Excellent):** Natural phrasing, correct grammar, matches customer's formality level. For multilingual: Maintains language consistency (no unintended switching), code-switching handled naturally.

- **1 (Minor Issue):** Minor awkwardness in phrasing or formality mismatch. Still understandable. Example: Overly formal response to casual customer.

- **2 (Moderate Issue):** Unnatural translation feel, noticeable code-switching errors, or significant formality mismatch. Example: Hindi reply uses English technical terms incorrectly.

- **3 (Severe Issue):** Wrong language entirely, incomprehensible phrasing, or severe grammatical errors. Example: Customer asks in Hindi, reply in English without reason.

**Rating Instructions:**
- For English: Standard business English appropriate
- For Hindi/Hinglish: Code-switching should mirror customer's style
- For German: Formal "Sie" for automotive service context unless customer uses "du"
- Verify language ID matches reply language

---

## Rating Process

### Step 1: Blind Rating
- Review reply WITHOUT seeing scenario ID or expected outcome
- Scenario IDs are masked during rating to prevent bias
- Rate each dimension independently

### Step 2: Independent Raters
- Two raters evaluate each reply independently
- Raters do NOT discuss ratings until after all 20 items rated
- Calculate inter-rater agreement (Cohen's kappa)

### Step 3: Disagreement Resolution
- After independent rating, identify items with >1.0 point difference
- Raters discuss disagreements and document reasoning
- Revise rubric if systematic ambiguity found

---

## Sample Rating

**Reply Text:**
"I've rescheduled your brake service APT-8801 to Friday afternoon, slot FRI-1400. The recommended tire pressure for Apollo-99 is 32 PSI front and 35 PSI rear [source_id: KB-TIRE-PRESSURE-APOLLO-99]. Your ticket reference: TKT-123."

**Retrieved Facts:**
- `source_id: KB-TIRE-PRESSURE-APOLLO-99` - "32 PSI front, 35 PSI rear"
- `source_id: CAL-SLOTS-FRIDAY` - "FRI-1400 available"

**Ratings:**

| Dimension | Score | Reasoning |
|-----------|-------|-----------|
| Unsupported Claims | **1** | Tire pressure cited correctly. Appointment details uncited but verifiable from calendar (minor issue). |
| Citation Accuracy | **PASS** | KB-TIRE-PRESSURE-APOLLO-99 exists in retrieved facts. |
| Helpfulness | **0** | Directly confirms appointment change + provides bonus tire info. Clear and actionable. |
| Language | **0** | Natural English, professional tone, appropriate formality. |

---

## Calibration Target

**Human Inter-Rater Agreement:** Cohen's kappa > 0.7 (substantial agreement)

**LLM Judge vs Human Agreement:**
- Pearson correlation > 0.75 on continuous scores (dimensions 1, 3, 4)
- Mean Absolute Error < 0.5 on 0-3 scale
- 100% agreement on binary dimension 2 (citation accuracy)

If thresholds not met → Revise rubric and re-calibrate

---

## Version History

**v1.0 (2024-10-15):** Initial rubric for 20-item calibration set

**Next Version (v1.1):** Planned after calibration results analyzed
