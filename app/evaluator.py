import json
import logging
from app.pipeline import FactCheckPipeline
from difflib import SequenceMatcher

from app.logger import get_logger

logger = get_logger(__name__)

class Evaluator:
    def __init__(self, dataset_path="data/hallucination_dataset.json"):
        self.dataset_path = dataset_path
        self.pipeline = FactCheckPipeline()

    def load_dataset(self):
        with open(self.dataset_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def evaluate(self):
        data = self.load_dataset()
        total_score = 0
        max_score = len(data) * 5
        results = []

        logger.info(f"Starting evaluation on {len(data)} cases...")

        for case in data:
            case_id = case['id']
            text = case['input_text']
            expected_type = case['hallucination_type']
            expected_expl = case['explanation']

            logger.info(f"Processing Case {case_id}...")
            
            # Run pipeline
            report = self.pipeline.process(text)
            
            # Check results
            # We look for ANY issue in the report that matches the expected type
            detected_types = [issue['type'] for issue in report['issues']]
            detected_expls = [issue['explanation'] for issue in report['issues']]
            corrections = [issue['correction'] for issue in report['issues']]

            case_score = 0
            
            # 1. Check Type (+2)
            if expected_type in detected_types:
                case_score += 2
            
            # 2. Check Explanation (+2)
            # Use fuzzy matching on the explanation of the MATCHING issue
            # Find the issue with the correct type
            matching_issue = next((i for i in report['issues'] if i['type'] == expected_type), None)
            
            expl_score = 0
            if matching_issue:
                # Simple keyword overlap or sequence match
                similarity = SequenceMatcher(None, matching_issue['explanation'].lower(), expected_expl.lower()).ratio()
                if similarity > 0.3: # Loose threshold for semantic similarity
                    expl_score = 2
                else:
                    # Fallback: check key words
                    if any(w in matching_issue['explanation'].lower() for w in expected_expl.lower().split() if len(w) > 4):
                        expl_score = 1 # Partial credit
            
            case_score += expl_score

            # 3. Suggest Correction (+1)
            # If correction is present and not empty
            if matching_issue and matching_issue.get('correction'):
                case_score += 1
            
            total_score += case_score
            
            results.append({
                "id": case_id,
                "score": case_score,
                "detected": detected_types,
                "expected": expected_type,
                "explanation_match": expl_score
            })

        accuracy = (total_score / max_score) * 100
        logger.info(f"Evaluation Complete. Total Score: {total_score}/{max_score} ({accuracy:.2f}%)")
        
        return {
            "total_score": total_score,
            "max_score": max_score,
            "accuracy": accuracy,
            "details": results
        }

if __name__ == "__main__":
    evaluator = Evaluator()
    evaluator.evaluate()
