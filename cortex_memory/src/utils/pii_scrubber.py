import re
from typing import str

class PIIScrubber:
    """
    Sanitizes sensitive patterns from text before ingestion.
    """
    def __init__(self):
        # Compiled Regex Patterns
        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.phone_pattern = re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b')
        self.ssn_pattern = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
        # Detect potential API keys (sk-...)
        self.apikey_pattern = re.compile(r'sk-[a-zA-Z0-9]{32,}')

    def scrub(self, text: str) -> str:
        if not text:
            return ""
            
        cleaned = text
        cleaned = self.email_pattern.sub('[EMAIL_REDACTED]', cleaned)
        cleaned = self.phone_pattern.sub('[PHONE_REDACTED]', cleaned)
        cleaned = self.ssn_pattern.sub('[SSN_REDACTED]', cleaned)
        cleaned = self.apikey_pattern.sub('[API_KEY_REDACTED]', cleaned)
        
        return cleaned