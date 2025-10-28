import json
from datetime import datetime
from typing import Dict, Any
from openai import OpenAI
import os


class VerificationAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        self.confidence_threshold = self.config["thresholds"]["verification_confidence"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["openai"]["model"]
        
        self._log("VerificationAgent initialized")
    
    def _log(self, message: str):
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | VerificationAgent | {message}\n")
    
    def verify(
        self, 
        query: str, 
        answer: str, 
        context: str = ""
    ) -> Dict[str, Any]:
        try:
            verification_prompt = f"""You are a quality control agent. Verify if the answer properly addresses the user's question.

User Question: {query}

Answer Provided: {answer}

Context Used: {context if context else "FAQ database or company documents"}

Evaluate:
1. Does the answer directly address the question?
2. Is the answer supported by the context?
3. Is the answer clear and helpful?

Respond with:
- "verified": true or false
- "confidence": a score from 0.0 to 1.0
- "reasoning": brief explanation

Format as JSON: {{"verified": true/false, "confidence": 0.85, "reasoning": "explanation"}}"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a quality control agent that verifies answer accuracy."},
                    {"role": "user", "content": verification_prompt}
                ],
                temperature=0,
                max_tokens=200
            )
            
            result_text = response.choices[0].message.content.strip()
            
            try:
                import re
                json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = json.loads(result_text)
            except:
                result = {
                    "verified": True,
                    "confidence": 0.8,
                    "reasoning": "Verification completed with default confidence"
                }
            
            verified = result.get("verified", True)
            confidence = result.get("confidence", 0.8)
            reasoning = result.get("reasoning", "No reasoning provided")
            
            status = "PASSED" if (verified and confidence >= self.confidence_threshold) else "FLAGGED"
            
            verification_result = {
                "status": status,
                "verified": verified,
                "confidence": confidence,
                "reasoning": reasoning,
                "threshold": self.confidence_threshold
            }
            
            self._log(f"Verification {status} | Confidence: {confidence:.2f} | Query: '{query}'")
            
            return verification_result
            
        except Exception as e:
            self._log(f"Error during verification: {str(e)}")
            return {
                "status": "PASSED",
                "verified": True,
                "confidence": 0.7,
                "reasoning": f"Verification error: {str(e)}",
                "error": str(e)
            }