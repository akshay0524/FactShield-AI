import os
import re
from dotenv import load_dotenv
from groq import Groq
import logging

load_dotenv()
logger = logging.getLogger(__name__)

class GroqFactChecker:
    def __init__(self):
        self.api_key = os.getenv('GROQ_API_KEY')
        self.client = None
        self.is_available = False
        self.enabled = False
        
        if not self.api_key:
            logger.warning("⚠️ GROQ_API_KEY not found in .env file")
            return
        
        try:
            self.client = Groq(api_key=self.api_key)
            
            # Test the connection
            self.client.chat.completions.create(
                messages=[{"role": "user", "content": "test"}],
                model="llama-3.3-70b-versatile",
                max_tokens=10
            )
            
            self.is_available = True
            self.enabled = True
            logger.info("✅ Groq API initialized successfully")
            logger.info("✅ Using model: llama-3.3-70b-versatile")
            
        except Exception as e:
            logger.error(f"❌ Groq initialization failed: {e}")
            self.is_available = False
            self.enabled = False
    
    def verify_claim(self, claim: str) -> dict:
        """
        Verify a claim using Groq AI (Llama 3.1)
        """
        if not self.is_available or not self.client:
            return {
                'status': 'unavailable',
                'verdict': 'UNCHECKED',
                'explanation': 'Groq API not available. Please check your API key.',
                'confidence': 0.0,
                'sources': []
            }
        
        try:
            logger.info(f"🤖 Calling Groq API for fact-checking...")
            
            prompt = f"""You are a strict scientific verification engine. Analyze this claim based on FUNDAMENTAL SCIENTIFIC LAWS and CONSENSUS.

CLAIM: "{claim}"

Your First Priority: Check if the claim violates any fundamental laws of physics, astronomy, biology, or logic.
- If it violates science (e.g., "The sun revolves around the Earth"), it is FALSE, regardless of any text sources.
- If it is a common misconception, debunk it.

Provide your analysis in this EXACT format:

VERDICT: [TRUE / FALSE / PARTIALLY_TRUE / UNCERTAIN]
CONFIDENCE: [0.0 - 1.0]
EXPLANATION: [Focus on scientific validity. If FALSE, state which scientific principle is violated.]
SOURCES: [List scientific principles or standard references]

Rules:
1. Scientific Facts > Historical/Textual Citations.
2. If a claim is scientifically impossible, Verdict MUST be FALSE.
3. Be direct and concise.
"""
            
            response = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a scientific fact-checker. You prioritize established scientific consensus, physical laws, and logic over unverified text."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=1000,
                top_p=0.9
            )
            
            response_text = response.choices[0].message.content
            logger.info(f"✅ Groq response received ({len(response_text)} chars)")
            
            # Parse the response
            verdict = 'UNCERTAIN'
            confidence = 0.5
            explanation = response_text
            sources = ['Groq AI (Llama 3.3)']
            
            lines = response_text.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                
                if line.startswith('VERDICT:'):
                    verdict_text = line.split('VERDICT:')[1].strip()
                    verdict = verdict_text.split()[0].upper() if verdict_text else 'UNCERTAIN'
                    verdict = verdict.replace(',', '').replace('.', '')
                    # Map to internal expected values if needed
                    
                elif line.startswith('CONFIDENCE:'):
                    try:
                        conf_text = line.split('CONFIDENCE:')[1].strip()
                        match = re.search(r'[0-9]+(?:\.[0-9]+)?', conf_text)
                        confidence = float(match.group()) if match else 0.7
                        if confidence > 1.0:
                            confidence /= 100.0
                        confidence = max(0.0, min(1.0, confidence))
                    except (ValueError, IndexError):
                        confidence = 0.7
                        
                elif line.startswith('EXPLANATION:'):
                    explanation = response_text.split('EXPLANATION:')[1]
                    if 'SOURCES:' in explanation:
                        explanation = explanation.split('SOURCES:')[0]
                    explanation = explanation.strip()
                    
                elif line.startswith('SOURCES:'):
                    parts = response_text.split('SOURCES:')
                    if len(parts) > 1:
                        sources_text = parts[1].strip()
                        if ',' in sources_text:
                            sources = [s.strip() for s in sources_text.split(',') if s.strip()]
                        else:
                            sources = [s.strip() for s in sources_text.split('\n') if s.strip()]
                        sources = sources[:5]
            
            status = 'verified' if 'TRUE' in verdict else 'error'
            if verdict == 'PARTIALLY_TRUE': status = 'verified'
            
            result = {
                'status': status,
                'verdict': verdict,
                'confidence': confidence,
                'explanation': explanation,
                'sources': sources,
                'raw_response': response_text
            }
            
            logger.info(f"✅ Analysis complete: {verdict} (confidence: {confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Groq API error: {e}")
            return {
                'status': 'error',
                'verdict': 'ERROR',
                'explanation': f'Fact-checking failed: {str(e)}',
                'confidence': 0.0,
                'sources': [],
                'error': str(e)
            }
    
    def refine_explanation(self, text: str, issue_type: str = None, **kwargs) -> str:
        """Refine an explanation to make it clearer"""
        if not self.is_available or not self.client:
            return text
        
        try:
            prompt = f"Improve and clarify this explanation while keeping it concise:\n\n{text}"
            
            response = self.client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                temperature=0.5,
                max_tokens=500
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"❌ Refinement error: {e}")
            return text

# Create global instance
groq_checker = GroqFactChecker()
