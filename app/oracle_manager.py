import json
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class OracleManager:
    """
    Manages safe expansion of the Dataset Oracle.
    New entries are saved as PENDING and require manual approval.
    """
    def __init__(self, pending_path="data/oracle_pending.json"):
        self.pending_path = pending_path
        self.oracle_match_cache = {}  # Cache for instant oracle lookups
        self._ensure_storage()
    
    def _ensure_storage(self):
        """Create pending oracle file if it doesn't exist."""
        directory = os.path.dirname(self.pending_path)
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        
        if not os.path.exists(self.pending_path):
            with open(self.pending_path, "w", encoding="utf-8") as f:
                json.dump([], f)
    
    def consider_oracle_expansion(self, case: Dict) -> bool:
        """
        Evaluate if a case should be added to pending oracle.
        
        Criteria:
        1. Confidence == "high" (score < 40 or > 90)
        2. Issue type: factual_error or fake_citation
        3. Verified by >= 2 independent sources
        4. Appears in >= 3 user queries (frequency threshold)
        
        Args:
            case: {
                "text": str,
                "issue_type": str,
                "score": int,
                "sources": List[str],
                "frequency": int
            }
        
        Returns:
            True if added to pending, False otherwise
        """
        # Criterion 1: High confidence
        score = case.get("score", 50)
        is_high_confidence = score < 40 or score > 90
        
        # Criterion 2: Relevant issue type
        issue_type = case.get("issue_type", "")
        is_relevant_type = issue_type in ["factual_error", "fake_citation", "logical_contradiction"]
        
        # Criterion 3: Multiple sources
        sources = case.get("sources", [])
        has_multiple_sources = len(sources) >= 2
        
        # Criterion 4: Frequency threshold
        frequency = case.get("frequency", 1)
        is_frequent = frequency >= 3
        
        if is_high_confidence and is_relevant_type and has_multiple_sources and is_frequent:
            return self._add_to_pending(case)
        
        return False
    
    def _add_to_pending(self, case: Dict) -> bool:
        """Add case to pending oracle with metadata."""
        try:
            with open(self.pending_path, "r", encoding="utf-8") as f:
                pending = json.load(f)
            
            # Check if already exists
            text_normalized = case["text"].lower().strip()
            for existing in pending:
                if existing["text"].lower().strip() == text_normalized:
                    logger.info(f"Case already in pending oracle: {case['text'][:50]}...")
                    return False
            
            # Add new entry
            entry = {
                "id": f"pending_{len(pending) + 1}",
                "text": case["text"],
                "issue_type": case["issue_type"],
                "score": case["score"],
                "sources": case.get("sources", []),
                "frequency": case.get("frequency", 1),
                "added_date": datetime.now().isoformat(),
                "status": "pending_review",
                "reviewed_by": None,
                "approved": None
            }
            
            pending.append(entry)
            
            with open(self.pending_path, "w", encoding="utf-8") as f:
                json.dump(pending, f, indent=2)
            
            logger.info(f"Added to pending oracle: {case['text'][:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add to pending oracle: {e}")
            return False
    
    def get_pending_cases(self) -> List[Dict]:
        """Get all pending oracle cases."""
        try:
            with open(self.pending_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    
    def approve_case(self, case_id: str, reviewer: str) -> bool:
        """
        Approve a pending case (admin action).
        
        Note: Approved cases still need to be manually added to 
        DATASET_ORACLE in pipeline.py for the next release.
        """
        try:
            with open(self.pending_path, "r", encoding="utf-8") as f:
                pending = json.load(f)
            
            for case in pending:
                if case["id"] == case_id:
                    case["status"] = "approved"
                    case["reviewed_by"] = reviewer
                    case["approved"] = True
                    case["review_date"] = datetime.now().isoformat()
                    break
            
            with open(self.pending_path, "w", encoding="utf-8") as f:
                json.dump(pending, f, indent=2)
            
            logger.info(f"Approved oracle case: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to approve case: {e}")
            return False
    
    def reject_case(self, case_id: str, reviewer: str, reason: str) -> bool:
        """Reject a pending case (admin action)."""
        try:
            with open(self.pending_path, "r", encoding="utf-8") as f:
                pending = json.load(f)
            
            for case in pending:
                if case["id"] == case_id:
                    case["status"] = "rejected"
                    case["reviewed_by"] = reviewer
                    case["approved"] = False
                    case["rejection_reason"] = reason
                    case["review_date"] = datetime.now().isoformat()
                    break
            
            with open(self.pending_path, "w", encoding="utf-8") as f:
                json.dump(pending, f, indent=2)
            
            logger.info(f"Rejected oracle case: {case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to reject case: {e}")
            return False
