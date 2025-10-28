import json
import numpy as np
from datetime import datetime
from typing import Optional, Dict, Any
from openai import OpenAI
from sklearn.metrics.pairwise import cosine_similarity
import os


class FAQAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        self.faq_path = self.config["paths"]["faqs"]
        self.similarity_threshold = self.config["thresholds"]["faq_similarity"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = self.config["openai"]["embedding_model"]
        
        self.faqs = self._load_faqs()
        self.faq_embeddings = self._embed_faqs()
        
        self._log("FAQAgent initialized with {} FAQs".format(len(self.faqs)))
    
    def _log(self, message: str):
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | FAQAgent | {message}\n")
    
    def _load_faqs(self) -> list:
        with open(self.faq_path, "r") as f:
            return json.load(f)
    
    def _get_embedding(self, text: str) -> list:
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def _embed_faqs(self) -> np.ndarray:
        embeddings = []
        for faq in self.faqs:
            embedding = self._get_embedding(faq["question"])
            embeddings.append(embedding)
        return np.array(embeddings)
    
    def find_answer(self, query: str) -> Optional[Dict[str, Any]]:
        try:
            query_embedding = self._get_embedding(query)
            query_embedding = np.array(query_embedding).reshape(1, -1)
            
            similarities = cosine_similarity(query_embedding, self.faq_embeddings)[0]
            
            best_idx = np.argmax(similarities)
            best_similarity = similarities[best_idx]
            
            self._log(f"Query: '{query}' | Best match similarity: {best_similarity:.3f}")
            
            if best_similarity >= self.similarity_threshold:
                matched_faq = self.faqs[best_idx]
                result = {
                    "answer": matched_faq["answer"],
                    "function": matched_faq["function"],
                    "matched_question": matched_faq["question"],
                    "similarity": float(best_similarity),
                    "source": "FAQ"
                }
                self._log(f"Match found: {matched_faq['question']}")
                return result
            else:
                self._log(f"No match found (threshold: {self.similarity_threshold})")
                return None
                
        except Exception as e:
            self._log(f"Error finding answer: {str(e)}")
            return None