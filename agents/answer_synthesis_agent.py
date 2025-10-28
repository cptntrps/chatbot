import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from openai import OpenAI
import os


class AnswerSynthesisAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["openai"]["model"]
        
        self._log("AnswerSynthesisAgent initialized")
    
    def _log(self, message: str):
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | AnswerSynthesisAgent | {message}\n")
    
    def synthesize_from_faq(
        self, 
        query: str, 
        faq_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        try:
            prompt = f"""You are a helpful company assistant. A user asked: "{query}"

The FAQ database matched this with:
Question: {faq_result['matched_question']}
Answer: {faq_result['answer']}
Function: {faq_result['function']}

Provide a clear, concise response to the user's question based on this information. 
If the matched question is slightly different, adapt the answer to fit the user's exact query.
Keep your response professional and helpful."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful company assistant providing accurate information from the FAQ database."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=300
            )
            
            answer = response.choices[0].message.content.strip()
            
            result = {
                "answer": answer,
                "source": "FAQ",
                "function": faq_result["function"],
                "matched_question": faq_result["matched_question"],
                "similarity": faq_result["similarity"]
            }
            
            self._log(f"Synthesized answer from FAQ for query: '{query}'")
            return result
            
        except Exception as e:
            self._log(f"Error synthesizing from FAQ: {str(e)}")
            return {
                "answer": faq_result["answer"],
                "source": "FAQ",
                "error": str(e)
            }
    
    def synthesize_from_documents(
        self, 
        query: str, 
        retrieved_docs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        if not retrieved_docs:
            self._log("No documents provided for synthesis")
            return {
                "answer": "I couldn't find relevant information to answer your question.",
                "source": "None",
                "confidence": 0.0
            }
        
        try:
            context = "\n\n".join([
                f"[Source: {doc['source']}]\n{doc['text']}" 
                for doc in retrieved_docs
            ])
            
            prompt = f"""You are a helpful company assistant. A user asked: "{query}"

Here is relevant information from company documents:

{context}

Based on these documents, provide a comprehensive and accurate answer to the user's question.
Always cite the source document(s) in your response.
If the documents don't contain enough information, say so clearly."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful company assistant providing accurate information from company documents."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            answer = response.choices[0].message.content.strip()
            
            sources = list(set([doc["source"] for doc in retrieved_docs]))
            
            result = {
                "answer": answer,
                "source": "Documents",
                "source_files": sources,
                "num_chunks_used": len(retrieved_docs)
            }
            
            self._log(f"Synthesized answer from {len(retrieved_docs)} document chunks")
            return result
            
        except Exception as e:
            self._log(f"Error synthesizing from documents: {str(e)}")
            return {
                "answer": "An error occurred while processing the documents.",
                "source": "Documents",
                "error": str(e)
            }