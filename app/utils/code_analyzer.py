import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class CodeAnalyzer:
    def __init__(self):
        pass

    def is_code(self, text: str) -> bool:
        if not text or len(text.strip()) < 5:
            return False

        indicators = ["def ", "class ", "return ", "import ", "{", "}", ";", "print(", "console.log", "=>"]
        count = sum(1 for ind in indicators if ind in text)

        lines = text.split('\n')
        if len(lines) > 5 and count >= 2:
            return True

        return count >= 3

    def detect_language(self, code: str) -> str:
        if "#include" in code or "std::" in code:
            return "C/C++"
        if "public static void main" in code or "System.out.println" in code:
            return "Java"
        if "SELECT " in code and "FROM " in code:
            return "SQL"
        if "<html>" in code or "</div>" in code:
            return "HTML"
        if "console.log" in code or ("function " in code and ";" in code) or ("=>" in code and ";" in code):
            return "JavaScript"
        if "def " in code or "import pandas" in code or ("print(" in code and ";" not in code):
            return "Python"
        if "function " in code or "=>" in code or "const " in code:
            return "JavaScript"
        return "Unknown / Pseudocode"

    def analyze(self, code: str) -> Dict[str, object]:
        language = self.detect_language(code)
        issues: List[str] = []
        suggestions: List[str] = []

        score = 80

        if ("def " in code or "function " in code) and "return" not in code and "print" not in code:
            issues.append("Function may be missing return statement or output")
            score -= 10

        if "while(true)" in code.lower() or "while True" in code:
            issues.append("Potential infinite loop detected")
            score -= 20

        if "try" in code and ("except" in code or "catch" in code):
            suggestions.append("Good error handling structure")
            score += 5

        if "#" in code or "//" in code:
            suggestions.append("Code includes comments")
            score += 5

        if "eval(" in code:
            issues.append("Use of 'eval()' is a security risk")
            score -= 30

        if "password" in code.lower() and "=" in code:
            issues.append("Hardcoded credentials detected")
            score -= 40

        score = max(30, min(100, score))

        if score >= 80:
            correctness = "Correct"
            risk_level = "Safe"
        elif score >= 60:
            correctness = "Partially Correct"
            risk_level = "Caution"
        else:
            correctness = "Incorrect / Risky"
            risk_level = "Risky"

        summary = f"This appears to be a {language} code snippet."
        if issues:
            summary += f" It contains {len(issues)} potential issues."
        else:
            summary += " It appears structurally sound."

        status_icon = "✅" if risk_level == "Safe" else "⚠️" if risk_level == "Caution" else "❌"
        level_icon = "🟢" if risk_level == "Safe" else "🟡" if risk_level == "Caution" else "🔴"
        code_label = f"{language} code" if language != "Unknown / Pseudocode" else "Code snippet"

        if issues:
            sentence_items = []
            for idx, issue in enumerate(issues):
                suggestion = suggestions[idx] if idx < len(suggestions) else "None"
                sentence_items.append({
                    "sentence": code_label,
                    "status": status_icon,
                    "hallucination_type": "Code Issue",
                    "explanation": issue,
                    "correction": suggestion
                })
        else:
            sentence_items = [{
                "sentence": code_label,
                "status": "✅",
                "hallucination_type": "None",
                "explanation": "Code structure looks valid.",
                "correction": "None"
            }]

        return {
            "text": code,
            "input_type": "code",
            "language": language,
            "analysis": {
                "summary": summary,
                "correctness": correctness,
                "issues": issues,
                "suggestions": suggestions
            },
            "truth_score": score,
            "reliability_score": score,
            "risk_level": risk_level,
            "level": f"{risk_level} ({level_icon})",
            "score_breakdown": issues + suggestions,
            "issues": [{"type": "code_issue", "explanation": i} for i in issues],
            "sentence_analysis": sentence_items
        }
