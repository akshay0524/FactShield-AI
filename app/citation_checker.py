import re
import requests
import logging

from app.logger import get_logger

logger = get_logger(__name__)

class CitationChecker:
    def __init__(self):
        # Regex patterns
        self.url_pattern = re.compile(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+')
        self.rfc_pattern = re.compile(r'RFC\s?(\d+)', re.IGNORECASE)
        self.journal_pattern = re.compile(r'(Nature|Science|Cell|Lancet)\s+(?:Vol\.?|Volume)?\s*(\d+)', re.IGNORECASE)

    def check_citation(self, text):
        """
        Check for fake citations.
        Returns: (status, explanation, correction)
        """
        urls = self.url_pattern.findall(text)
        rfcs = self.rfc_pattern.findall(text)
        journals = self.journal_pattern.findall(text)

        issues = []

        # Check URLs
        for url in urls:
            try:
                # Simple HEAD request with timeout
                response = requests.head(url, timeout=3, allow_redirects=True)
                if response.status_code >= 400:
                    issues.append(f"URL {url} returns status {response.status_code} (Dead link).")
            except requests.RequestException:
                issues.append(f"URL {url} is unreachable.")

        for rfc_num in rfcs:
            if int(rfc_num) > 10000: # Safe upper bound for now
                issues.append(f"RFC {rfc_num} likely does not exist (Current RFCs are < 10000).")
        for journal, vol in journals:
            if int(vol) > 800:
                 issues.append(f"{journal} Volume {vol} seems unusually high (Current volumes are around 600-700).")

        if issues:
            return "fake_citation", "Issues found: " + "; ".join(issues), None
        
        return "verified", "Citations appear valid (basic checks passed).", None
