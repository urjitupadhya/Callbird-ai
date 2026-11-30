"""
Citation Integrity Checker - Automated Hallucination Detection

Validates all reply citations against retrieved facts to catch
hallucinated source IDs before production deployment.

Owner: KIRO (Evaluation Lead)
Version: v1.0
"""

import re
from typing import List, Dict, Set
from core.schemas import RetrievedFact


class CitationIntegrityChecker:
    """
    Real-time citation validator catching hallucinated source IDs.
    
    Validates that every [source_id: KB-XXX] citation in the reply
    corresponds to an actual fact retrieved by the Gather node.
    """
    
    # Citation regex matches both formats:
    # [source_id: KB-XXX] and [KB-XXX]
    CITATION_PATTERN = re.compile(
        r'\[(?:source_id:\s*)?(KB-[A-Z0-9\-]+|CRM-[A-Z0-9\-]+|CAL-[A-Z0-9\-]+)\]',
        re.IGNORECASE
    )
    
    def __init__(self):
        self.last_validation_report = None
    
    def validate_reply(
        self,
        reply_text: str,
        retrieved_facts: List[RetrievedFact]
    ) -> Dict[str, any]:
        """
        Validates all citations in reply against retrieved facts.
        
        Args:
            reply_text: Customer-facing reply text
            retrieved_facts: List of RetrievedFact objects from Gather node
        
        Returns:
            Dictionary with:
            - valid_citations: List of correctly cited source IDs
            - hallucinated_citations: List of invented source IDs
            - uncited_facts: Facts retrieved but not cited in reply
            - citation_coverage_pct: % of retrieved facts actually cited
            - integrity_pass: Boolean (True if zero hallucinations)
        """
        # Extract valid source IDs from retrieved facts
        valid_source_ids = {
            fact.source_id.upper() for fact in retrieved_facts
        }
        
        # Find all citations in reply text
        found_citations = self.CITATION_PATTERN.findall(reply_text)
        found_citations_upper = [cite.upper() for cite in found_citations]
        
        # Classify citations
        hallucinated = [
            cite for cite in found_citations_upper
            if cite not in valid_source_ids
        ]
        
        valid = [
            cite for cite in found_citations_upper
            if cite in valid_source_ids
        ]
        
        # Identify uncited facts
        cited_sources = set(valid)
        uncited = valid_source_ids - cited_sources
        
        # Calculate coverage
        coverage = (
            len(cited_sources) / len(valid_source_ids)
            if valid_source_ids else 0.0
        )
        
        report = {
            "valid_citations": list(set(valid)),  # Deduplicate
            "hallucinated_citations": hallucinated,
            "uncited_facts": list(uncited),
            "citation_coverage_pct": coverage * 100,
            "integrity_pass": len(hallucinated) == 0,
            "total_citations_found": len(found_citations),
            "total_unique_citations": len(set(found_citations_upper)),
            "total_facts_available": len(valid_source_ids)
        }
        
        self.last_validation_report = report
        return report
    
    def get_hallucination_details(
        self,
        reply_text: str,
        hallucinated_ids: List[str]
    ) -> List[Dict[str, str]]:
        """
        Extract context around each hallucinated citation for debugging.
        
        Args:
            reply_text: Full reply text
            hallucinated_ids: List of invalid source IDs
        
        Returns:
            List of dicts with {source_id, context, position}
        """
        details = []
        
        for hallucinated_id in hallucinated_ids:
            # Find all occurrences of this hallucinated ID
            pattern = re.compile(
                rf'\[(?:source_id:\s*)?{re.escape(hallucinated_id)}\]',
                re.IGNORECASE
            )
            
            for match in pattern.finditer(reply_text):
                start = max(0, match.start() - 50)
                end = min(len(reply_text), match.end() + 50)
                context = reply_text[start:end]
                
                details.append({
                    "source_id": hallucinated_id,
                    "context": f"...{context}...",
                    "position": match.start()
                })
        
        return details
    
    def validate_semantic_entailment(
        self,
        claim: str,
        cited_source_id: str,
        retrieved_facts: List[RetrievedFact]
    ) -> bool:
        """
        FUTURE FEATURE: Verify that citation actually supports the claim.
        
        Currently a placeholder. v0.2 will add semantic entailment checking
        using embedding similarity or NLI model.
        
        Args:
            claim: The factual claim made in the reply
            cited_source_id: The source ID cited for this claim
            retrieved_facts: Available facts
        
        Returns:
            True if citation supports claim, False otherwise
        """
        # v0.1: Not implemented - requires semantic model
        # v0.2: Add embedding-based similarity check
        raise NotImplementedError(
            "Semantic entailment checking planned for v0.2. "
            "v0.1 only validates source ID existence."
        )
    
    def generate_integrity_report(self) -> str:
        """
        Generate human-readable integrity report from last validation.
        
        Returns:
            Formatted string report
        """
        if not self.last_validation_report:
            return "No validation performed yet."
        
        report = self.last_validation_report
        
        status = "✅ PASS" if report["integrity_pass"] else "❌ FAIL"
        
        output = f"""
Citation Integrity Report
========================

Status: {status}

Citations Found: {report["total_citations_found"]}
Unique Citations: {report["total_unique_citations"]}
Facts Available: {report["total_facts_available"]}

Valid Citations: {len(report["valid_citations"])}
  {", ".join(report["valid_citations"]) if report["valid_citations"] else "None"}

Hallucinated Citations: {len(report["hallucinated_citations"])}
  {", ".join(report["hallucinated_citations"]) if report["hallucinated_citations"] else "None"}

Uncited Facts: {len(report["uncited_facts"])}
  {", ".join(report["uncited_facts"]) if report["uncited_facts"] else "None"}

Citation Coverage: {report["citation_coverage_pct"]:.1f}%
"""
        
        return output.strip()


def integrate_into_runner():
    """
    Example integration into eval/runner.py
    
    Add this code to BenchmarkRunner.run_single():
    
    ```python
    from eval.citation_validator import CitationIntegrityChecker
    
    # After graph execution, before scoring
    validator = CitationIntegrityChecker()
    citation_report = validator.validate_reply(
        reply_text=final_state.get("final_reply", ""),
        retrieved_facts=final_state.get("retrieved_facts", [])
    )
    
    if not citation_report["integrity_pass"]:
        failures.append(
            f"CITATION INTEGRITY BREACH: {len(citation_report['hallucinated_citations'])} "
            f"hallucinated source IDs: {citation_report['hallucinated_citations']}"
        )
    
    # Add to scorecard
    scorecard.hallucinated_citations = len(citation_report["hallucinated_citations"])
    scorecard.citation_coverage_pct = citation_report["citation_coverage_pct"]
    ```
    """
    pass


# CLI usage example
if __name__ == "__main__":
    # Example usage
    validator = CitationIntegrityChecker()
    
    # Simulated retrieved facts
    facts = [
        RetrievedFact(
            source_id="KB-TIRE-PRESSURE-APOLLO-99",
            title="Tire Pressure",
            content="32 PSI front, 35 PSI rear",
            content_hash="sha256:abc123"
        ),
        RetrievedFact(
            source_id="CRM-CUSTOMER-C-1042",
            title="Customer Account",
            content="Balance: $450",
            content_hash="sha256:def456"
        )
    ]
    
    # Test reply with valid citation
    reply_valid = (
        "The recommended tire pressure is 32 PSI front and 35 PSI rear "
        "[source_id: KB-TIRE-PRESSURE-APOLLO-99]. Your account balance is $450 "
        "[source_id: CRM-CUSTOMER-C-1042]."
    )
    
    result = validator.validate_reply(reply_valid, facts)
    print("Test 1: Valid Citations")
    print(validator.generate_integrity_report())
    print()
    
    # Test reply with hallucinated citation
    reply_invalid = (
        "The tire pressure is 32 PSI [source_id: KB-TIRE-PRESSURE-APOLLO-99]. "
        "Service interval is 10,000 miles [source_id: KB-SERVICE-INTERVAL-999]. "
        "Account balance is $450 [CRM-CUSTOMER-C-1042]."
    )
    
    result = validator.validate_reply(reply_invalid, facts)
    print("Test 2: Hallucinated Citation (KB-SERVICE-INTERVAL-999)")
    print(validator.generate_integrity_report())
    print()
    
    # Get hallucination details
    if result["hallucinated_citations"]:
        details = validator.get_hallucination_details(
            reply_invalid,
            result["hallucinated_citations"]
        )
        print("Hallucination Details:")
        for detail in details:
            print(f"  - {detail['source_id']} at position {detail['position']}")
            print(f"    Context: {detail['context']}")
