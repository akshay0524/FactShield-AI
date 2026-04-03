import json
import os
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class Archiver:
    def __init__(self, storage_path="data/audit_log.json"):
        self.storage_path = storage_path
        self._ensure_storage_exists()

    def _ensure_storage_exists(self):
        directory = os.path.dirname(self.storage_path)
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        
        if not os.path.exists(self.storage_path):
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump([], f)

    def archive_report(self, report_data):
        """
        Archive the analysis report strictly following the schema.
        Input `report_data` fits the FactCheckPipeline output structure.
        """
        try:
            # Determine primary issue and cause for the summary
            # Priority: Dataset Case -> Logical Contradiction -> Factual Error -> Fake Citation -> Verified -> Opinion
            detected_issue = "verified"
            cause = "None"
            analysis_mode = "ai_reasoning"
            matched_dataset_case = None
            explanation = "Verification passed."
            
            # Check for Dataset Mode
            score_breakdown = report_data.get("score_breakdown", [])
            for item in score_breakdown:
                if "Dataset Case" in item:
                    analysis_mode = "dataset_oracle"
                    matched_dataset_case = item.split(": ")[1].strip(")")
                    break

            # Analyze Sentence Reports to find worst offender
            sentence_reports = report_data.get("sentence_analysis", [])
            issues_found = []
            
            for sentence in sentence_reports:
                status = sentence.get("status", "")
                h_type = sentence.get("hallucination_type", "")
                
                if status == "❌":
                    issues_found.append(sentence)
            
            if issues_found:
                # Pick the first major issue as the summary head
                primary = issues_found[0]
                detected_issue = primary.get("hallucination_type", "issue_detected")
                # Extract cause if possible or use type
                # In current pipeline, explanation might look like "Hallucination: <Cause> | Explanation..."
                expl_text = primary.get("explanation", "")
                if "Hallucination:" in expl_text:
                    parts = expl_text.split("Hallucination:")
                    if len(parts) > 1:
                        cause_part = parts[1].split("\n")[0].split("|")[0].strip()
                        cause = cause_part
                else:
                    cause = detected_issue 
                
                explanation = primary.get("explanation", "")

            # If Dataset Oracle, override cause logic explicitly from report if available
            if analysis_mode == "dataset_oracle":
                # In pipeline, we set specific structure for dataset cases
                # detected_issue is usually set in issues list
                if report_data.get("issues"):
                    detected_issue = report_data["issues"][0]["type"]
                    # Explanation usually has "Hallucination: <cause>"
                    full_expl = report_data["issues"][0]["explanation"]
                    if "Hallucination:" in full_expl:
                         cause = full_expl.split("Hallucination:")[1].split("\n")[0].strip()

            # Construct Immutable Record
            # IMPORTANT: Do NOT store risk level string. Store only score.
            record = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now().isoformat(),
                "input_text": report_data.get("text", ""),
                "detected_issue": detected_issue,
                "cause": cause,
                "explanation": explanation,
                "reliability_score": report_data.get("truth_score", 0),
                "matched_dataset_case": matched_dataset_case,
                "analysis_mode": analysis_mode,
                "sentence_level_breakdown": sentence_reports
            }
            
            # Atomic Append (Read-Modify-Write)
            # For MVP file-based storage, this is acceptable.
            with open(self.storage_path, "r", encoding="utf-8") as f:
                try:
                    history = json.load(f)
                except json.JSONDecodeError:
                    history = []
            
            # Prepend to keep latest first logic in storage or UI? Prompt says chronological timeline (latest first).
            # Let's prepend here for easier reading.
            history.insert(0, record)
            
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
                
            logger.info(f"Archived record {record['id']}")
            return record

        except Exception as e:
            logger.error(f"Failed to archive report: {e}")
            return None

    def get_records(self):
        if not os.path.exists(self.storage_path):
            return []
        with open(self.storage_path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except:
                return []
