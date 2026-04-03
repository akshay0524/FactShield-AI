from itertools import combinations
import logging
from app.utils.model_loader import ModelLoader

from app.logger import get_logger

logger = get_logger(__name__)

class ContradictionChecker:
    def __init__(self):
        self.nli_pipeline = ModelLoader.get_nli_model()

    def check_contradictions(self, sentences):
        """
        Check for internal logical contradictions (pairwise only, strict threshold).
        Returns: list of issues found.
        """
        issues = []
        
        # SKIP Self-Contradiction Check (Too noisy/unreliable with zero-shot)
        # for s in sentences: ...
        
        if len(sentences) < 2:
            return issues

        # 2. Pairwise Check
        # Limit to adjacent sentences to reduce O(N^2) complexity and context errors?
        # Or keep global but VERY STRICT.
        
        # We will check global pairs but with high threshold.
        for s1, s2 in combinations(sentences, 2):
            try:
                # Combined context
                combined = f"{s1} {s2}"
                
                # Use a specific template for logic checking
                result = self.nli_pipeline(
                    combined, 
                    candidate_labels=["Consistent", "Contradictory"], 
                    hypothesis_template="The logic of these statements is {}."
                )
                
                # Strict Threshold: 0.95
                if result['labels'][0] == "Contradictory" and result['scores'][0] > 0.95:
                    issues.append({
                        "type": "logical_contradiction",
                        "text": f"'{s1}' vs '{s2}'",
                        "explanation": f"Potential logical inconsistency detected (Confidence: {result['scores'][0]:.2f})."
                    })

            except Exception as e:
                logger.error(f"Error checking contradiction pair: {e}")
                continue
        
        return issues
