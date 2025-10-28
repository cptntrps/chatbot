import json
from datetime import datetime
from typing import Literal
from openai import OpenAI
import os


class IntentAgent:
    def __init__(self, config_path="config.json", log_path="logs/agent_logs.txt"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["openai"]["model"]
        
        self.faq_keywords = [
            "how do i", "how to", "what is", "when is", "where do",
            "apply", "submit", "request", "policy", "process"
        ]
        
        self._log("IntentAgent initialized")
    
    def _log(self, message: str):
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | IntentAgent | {message}\n")
    
    def classify_intent(self, query: str) -> Literal["faq", "document"]:
        query_lower = query.lower()
        
        keyword_match = any(keyword in query_lower for keyword in self.faq_keywords)
        
        if keyword_match and len(query.split()) < 20:
            intent = "faq"
        else:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an intent classifier. Determine if the query is asking for a quick answer to a specific question (classify as 'faq') or requires detailed information from documents (classify as 'document'). Respond with only 'faq' or 'document'."
                        },
                        {
                            "role": "user",
                            "content": f"Classify this query: {query}"
                        }
                    ],
                    temperature=0,
                    max_tokens=10
                )
                
                intent = response.choices[0].message.content.strip().lower()
                if intent not in ["faq", "document"]:
                    intent = "document"
                    
            except Exception as e:
                self._log(f"Error in GPT classification: {str(e)}")
                intent = "document"
        
        self._log(f"Query: '{query}' | Intent: {intent}")
        return intent