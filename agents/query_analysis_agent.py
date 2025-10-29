import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any
from collections import defaultdict, Counter
import numpy as np
from openai import OpenAI
from sklearn.metrics.pairwise import cosine_similarity


class QueryAnalysisAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        self.faqs_path = self.config["paths"]["faqs"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = self.config["openai"]["embedding_model"]
        
        self.min_frequency = self.config.get("faq_generation", {}).get("min_query_frequency", 3)
        self.analysis_window_days = self.config.get("faq_generation", {}).get("analysis_window_days", 30)
        
        self._log("QueryAnalysisAgent initialized")
    
    def _log(self, message: str):
        log_file = self.config["paths"].get("generation_logs", "logs/faq_generation.txt")
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, "a") as f:
            f.write(f"{datetime.now()} | QueryAnalysisAgent | {message}\n")
    
    def _get_embedding(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def _parse_logs(self, days: int = None) -> List[Dict]:
        if days is None:
            days = self.analysis_window_days
        
        cutoff_date = datetime.now() - timedelta(days=days)
        queries = []
        
        try:
            with open(self.log_path, "r") as f:
                for line in f:
                    if "Query:" not in line or "Intent:" not in line:
                        continue
                    
                    parts = line.strip().split("|")
                    if len(parts) < 3:
                        continue
                    
                    timestamp_str = parts[0].strip()
                    message = parts[2].strip()
                    
                    try:
                        timestamp = datetime.strptime(timestamp_str.split('.')[0], "%Y-%m-%d %H:%M:%S")
                    except:
                        continue
                    
                    if timestamp < cutoff_date:
                        continue
                    
                    if "Query:" in message and "Intent:" in message:
                        query_text = message.split("Query:")[1].split("|")[0].strip().strip("'\"")
                        intent = message.split("Intent:")[1].strip()
                        
                        queries.append({
                            "query": query_text,
                            "intent": intent,
                            "timestamp": timestamp
                        })
        
        except FileNotFoundError:
            self._log("Log file not found")
            return []
        
        self._log(f"Parsed {len(queries)} queries from last {days} days")
        return queries
    
    def _load_existing_faqs(self) -> List[Dict]:
        try:
            with open(self.faqs_path, "r") as f:
                return json.load(f)
        except:
            return []
    
    def _find_confidence_scores(self) -> Dict[str, float]:
        confidence_map = {}
        
        try:
            with open(self.log_path, "r") as f:
                current_query = None
                for line in f:
                    if "Query:" in line and "Intent:" in line:
                        parts = line.strip().split("|")
                        if len(parts) >= 3:
                            message = parts[2].strip()
                            current_query = message.split("Query:")[1].split("|")[0].strip().strip("'\"")
                    
                    if current_query and "Confidence:" in line:
                        try:
                            conf_str = line.split("Confidence:")[1].split("|")[0].strip()
                            confidence = float(conf_str)
                            confidence_map[current_query] = confidence
                            current_query = None
                        except:
                            pass
        except:
            pass
        
        return confidence_map
    
    def analyze_logs(self, days: int = None) -> Dict[str, Any]:
        queries = self._parse_logs(days)
        existing_faqs = self._load_existing_faqs()
        confidence_scores = self._find_confidence_scores()
        
        if not queries:
            return {
                "gap_queries": [],
                "metrics": {
                    "total_queries": 0,
                    "unique_queries": 0,
                    "faq_gaps": 0,
                    "by_function": {}
                }
            }
        
        query_freq = Counter([q["query"] for q in queries])
        
        gap_queries = []
        faq_fallbacks = []
        low_confidence = []
        
        for query_text, freq in query_freq.items():
            query_data = [q for q in queries if q["query"] == query_text]
            intent = query_data[0]["intent"]
            first_seen = min(q["timestamp"] for q in query_data)
            last_seen = max(q["timestamp"] for q in query_data)
            
            avg_confidence = confidence_scores.get(query_text, 0.0)
            
            is_gap = False
            gap_reason = []
            
            if freq >= self.min_frequency:
                is_gap = True
                gap_reason.append(f"high_frequency_{freq}")
            
            if intent == "faq":
                matched = self._check_faq_match(query_text, existing_faqs)
                if not matched:
                    is_gap = True
                    gap_reason.append("faq_intent_no_match")
                    faq_fallbacks.append(query_text)
            
            if avg_confidence > 0 and avg_confidence < 0.85:
                is_gap = True
                gap_reason.append(f"low_confidence_{avg_confidence:.2f}")
                low_confidence.append(query_text)
            
            if is_gap:
                gap_queries.append({
                    "query": query_text,
                    "frequency": freq,
                    "avg_confidence": avg_confidence,
                    "suggested_function": self._suggest_function(query_text),
                    "first_seen": first_seen.strftime("%Y-%m-%d"),
                    "last_seen": last_seen.strftime("%Y-%m-%d"),
                    "intent_classification": intent,
                    "gap_reasons": gap_reason,
                    "current_source": "document_fallback" if intent == "faq" and not self._check_faq_match(query_text, existing_faqs) else "document"
                })
        
        gap_queries.sort(key=lambda x: (x["frequency"], -x["avg_confidence"]), reverse=True)
        
        function_counts = Counter([g["suggested_function"] for g in gap_queries])
        
        metrics = {
            "total_queries": len(queries),
            "unique_queries": len(query_freq),
            "faq_gaps": len(gap_queries),
            "faq_fallbacks": len(faq_fallbacks),
            "low_confidence_queries": len(low_confidence),
            "by_function": dict(function_counts),
            "analysis_period_days": days or self.analysis_window_days
        }
        
        self._log(f"Analysis complete: {len(gap_queries)} gap queries identified")
        
        return {
            "gap_queries": gap_queries,
            "metrics": metrics
        }
    
    def _check_faq_match(self, query: str, faqs: List[Dict]) -> bool:
        if not faqs:
            return False
        
        try:
            query_emb = self._get_embedding(query)
            for faq in faqs:
                faq_emb = self._get_embedding(faq["question"])
                similarity = cosine_similarity([query_emb], [faq_emb])[0][0]
                if similarity >= 0.85:
                    return True
        except:
            pass
        
        return False
    
    def _suggest_function(self, query: str) -> str:
        query_lower = query.lower()
        
        hr_keywords = ["leave", "parental", "benefits", "hr", "vacation", "time off", "remote work", "wfh"]
        finance_keywords = ["payroll", "expense", "travel", "reimbursement", "budget", "invoice"]
        it_keywords = ["password", "software", "vpn", "laptop", "access", "it", "technical", "system"]
        legal_keywords = ["contract", "nda", "legal", "compliance", "agreement", "policy"]
        
        if any(kw in query_lower for kw in hr_keywords):
            return "HR"
        elif any(kw in query_lower for kw in finance_keywords):
            return "Finance"
        elif any(kw in query_lower for kw in it_keywords):
            return "IT"
        elif any(kw in query_lower for kw in legal_keywords):
            return "Legal"
        else:
            return "General"
    
    def get_query_clusters(self, queries: List[str], threshold: float = 0.85) -> List[List[str]]:
        if not queries:
            return []
        
        embeddings = [self._get_embedding(q) for q in queries]
        similarity_matrix = cosine_similarity(embeddings)
        
        clusters = []
        used = set()
        
        for i, query in enumerate(queries):
            if i in used:
                continue
            
            cluster = [query]
            used.add(i)
            
            for j in range(i + 1, len(queries)):
                if j not in used and similarity_matrix[i][j] >= threshold:
                    cluster.append(queries[j])
                    used.add(j)
            
            clusters.append(cluster)
        
        self._log(f"Created {len(clusters)} query clusters from {len(queries)} queries")
        return clusters
