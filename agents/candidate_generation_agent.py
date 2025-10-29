import json
import os
from datetime import datetime
from typing import Dict, List, Any
from openai import OpenAI
import uuid


class CandidateGenerationAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.faqs_path = self.config["paths"]["faqs"]
        self.documents_path = self.config["paths"]["documents"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["openai"]["model"]
        
        self.max_candidates = self.config.get("faq_generation", {}).get("max_candidates_per_run", 20)
        self.min_confidence = self.config.get("faq_generation", {}).get("min_confidence_threshold", 0.75)
        
        self._log("CandidateGenerationAgent initialized")
    
    def _log(self, message: str):
        log_file = self.config["paths"].get("generation_logs", "logs/faq_generation.txt")
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, "a") as f:
            f.write(f"{datetime.now()} | CandidateGenerationAgent | {message}\n")
    
    def _load_existing_faqs(self) -> List[Dict]:
        try:
            with open(self.faqs_path, "r") as f:
                return json.load(f)
        except:
            return []
    
    def generate_from_gaps(self, gap_queries: List[Dict], doc_agent=None) -> List[Dict]:
        candidates = []
        existing_faqs = self._load_existing_faqs()
        
        for gap in gap_queries[:self.max_candidates]:
            query = gap["query"]
            
            if doc_agent:
                doc_results = doc_agent.retrieve(query)
                context = "\n\n".join([f"[{doc['source']}]\n{doc['text']}" for doc in doc_results[:3]])
            else:
                context = "No document context available."
            
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": """You are an FAQ generator. Given a user query and relevant document context, create a clear FAQ question-answer pair.

Requirements:
- Question: Natural, concise, starts with How/What/When/Where/Can/Do
- Answer: 1-3 sentences, actionable, specific
- Use information from context only
- If context insufficient, respond with "INSUFFICIENT_CONTEXT"

Output JSON format:
{
  "question": "How do I...",
  "answer": "To... you should...",
  "confidence": 0.85
}"""
                        },
                        {
                            "role": "user",
                            "content": f"User query: {query}\n\nContext:\n{context}\n\nGenerate FAQ pair:"
                        }
                    ],
                    temperature=0.3,
                    max_tokens=300
                )
                
                result_text = response.choices[0].message.content.strip()
                
                if "INSUFFICIENT_CONTEXT" in result_text:
                    self._log(f"Skipped '{query}' - insufficient context")
                    continue
                
                result = json.loads(result_text)
                
                if result.get("confidence", 0) < self.min_confidence:
                    self._log(f"Skipped '{query}' - low confidence {result.get('confidence')}")
                    continue
                
                candidate = {
                    "id": f"cand_{uuid.uuid4().hex[:8]}",
                    "question": result["question"],
                    "answer": result["answer"],
                    "confidence_score": result.get("confidence", 0.8),
                    "source_documents": [doc["source"] for doc in doc_results[:3]] if doc_agent else [],
                    "suggested_function": gap["suggested_function"],
                    "generation_method": "query_driven",
                    "source_query": query,
                    "query_frequency": gap.get("frequency", 1),
                    "created_at": datetime.now().isoformat()
                }
                
                candidates.append(candidate)
                self._log(f"Generated candidate from query: '{query}'")
                
            except Exception as e:
                self._log(f"Error generating from query '{query}': {str(e)}")
                continue
        
        self._log(f"Generated {len(candidates)} candidates from gap queries")
        return candidates
    
    def generate_from_documents(self, doc_agent=None, top_n: int = 10) -> List[Dict]:
        candidates = []
        
        if not doc_agent or not doc_agent.chunks:
            self._log("No document agent or chunks available")
            return []
        
        high_value_chunks = doc_agent.chunks[:top_n]
        
        for chunk_data in high_value_chunks:
            chunk_text = chunk_data["text"]
            source = chunk_data["source"]
            
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": """You are an FAQ generator. Given a document section, generate 1-2 FAQ question-answer pairs that would be useful for employees.

Requirements:
- Questions: Clear, natural, actionable
- Answers: Concise (1-3 sentences), specific
- Only generate if document contains clear procedural/policy information
- Respond with "NO_FAQS" if document is not suitable

Output JSON format:
{
  "faqs": [
    {
      "question": "...",
      "answer": "...",
      "confidence": 0.85,
      "category": "HR/Finance/IT/Legal/General"
    }
  ]
}"""
                        },
                        {
                            "role": "user",
                            "content": f"Document section:\n{chunk_text}\n\nGenerate FAQ pairs:"
                        }
                    ],
                    temperature=0.4,
                    max_tokens=400
                )
                
                result_text = response.choices[0].message.content.strip()
                
                if "NO_FAQS" in result_text:
                    continue
                
                result = json.loads(result_text)
                
                for faq in result.get("faqs", []):
                    if faq.get("confidence", 0) < self.min_confidence:
                        continue
                    
                    candidate = {
                        "id": f"cand_{uuid.uuid4().hex[:8]}",
                        "question": faq["question"],
                        "answer": faq["answer"],
                        "confidence_score": faq.get("confidence", 0.8),
                        "source_documents": [source],
                        "suggested_function": faq.get("category", "General"),
                        "generation_method": "document_driven",
                        "source_query": None,
                        "query_frequency": 0,
                        "created_at": datetime.now().isoformat()
                    }
                    
                    candidates.append(candidate)
                    self._log(f"Generated candidate from document: {source}")
            
            except Exception as e:
                self._log(f"Error generating from document '{source}': {str(e)}")
                continue
            
            if len(candidates) >= self.max_candidates:
                break
        
        self._log(f"Generated {len(candidates)} candidates from documents")
        return candidates
    
    def score_candidate(self, question: str, answer: str) -> float:
        if not question or not answer:
            return 0.0
        
        score = 1.0
        
        if len(question) < 10 or len(question) > 150:
            score -= 0.2
        
        if len(answer) < 20 or len(answer) > 400:
            score -= 0.2
        
        question_starters = ["how", "what", "when", "where", "can", "do", "is", "are"]
        if not any(question.lower().startswith(starter) for starter in question_starters):
            score -= 0.15
        
        if not answer.strip().endswith((".", "!", "?")):
            score -= 0.1
        
        return max(0.0, min(1.0, score))
    
    def check_duplicate(self, question: str, existing_faqs: List[Dict] = None) -> Dict[str, Any]:
        if existing_faqs is None:
            existing_faqs = self._load_existing_faqs()
        
        if not existing_faqs:
            return {"is_duplicate": False}
        
        from sklearn.metrics.pairwise import cosine_similarity
        from openai import OpenAI
        
        try:
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"])
            embedding_model = self.config["openai"]["embedding_model"]
            
            q_emb_response = client.embeddings.create(model=embedding_model, input=question)
            q_emb = q_emb_response.data[0].embedding
            
            for faq in existing_faqs:
                faq_emb_response = client.embeddings.create(model=embedding_model, input=faq["question"])
                faq_emb = faq_emb_response.data[0].embedding
                
                similarity = cosine_similarity([q_emb], [faq_emb])[0][0]
                
                if similarity >= 0.90:
                    return {
                        "is_duplicate": True,
                        "similar_to": faq["question"],
                        "similarity": float(similarity)
                    }
                elif similarity >= 0.75:
                    return {
                        "is_duplicate": False,
                        "near_duplicate": True,
                        "similar_to": faq["question"],
                        "similarity": float(similarity)
                    }
            
            return {"is_duplicate": False}
        
        except Exception as e:
            self._log(f"Error in duplicate check: {str(e)}")
            return {"is_duplicate": False, "error": str(e)}
