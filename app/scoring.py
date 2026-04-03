class TruthScoreEngine:
    def __init__(self):
        # Strict Penalties (No min floor logic anymore)
        self.penalties = {
            "factual_error": 25,
            "fake_citation": 30,
            "logical_contradiction": 35,
            "unverified": 25,
            "uncertainty": 20
        }

    def compute_score(self, issues: list) -> dict:
        """
        Severe Scoring Logic for Hackathon Standards.
        Base Score: 100
        Deductions: Aggregate sum of all errors.
        """
        score = 100
        breakdown = []
        
        # 1. Base Deductions
        for issue in issues:
            penalty = self.penalties.get(issue.get("type"), 10)
            score -= penalty
            breakdown.append(f"-{penalty} ({issue.get('type')})")
            
        # 2. Multi-Hallucination Penalty
        if len(issues) >= 2:
            score -= 10
            breakdown.append("-10 (Multiple Errors)")
            
        # 3. Final Floor at 0 (but no artificial floor like 60)
        score = max(0, int(score))
        
        # 4. Level Determination (Strict)
        if score >= 85:
            level = "Trustworthy (🟢)"
        elif score >= 60 and score < 85:
            level = "Caution (🟡)"
        else:
            level = "High Hallucination Risk (🔴)"
            
        return {
            "score": score,
            "level": level,
            "breakdown": breakdown
        }
