import json
import os
from datetime import datetime
from typing import Dict, List, Any
from openai import OpenAI
from sklearn.metrics.pairwise import cosine_similarity


class FAQValidationAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.faqs_path = self.config["paths"]["faqs"]
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = self.config["openai"]["embedding_model"]
        
        self.duplicate_threshold = self.config.get("faq_generation", {}).get("duplicate_similarity_threshold", 0.90)
        self.auto_reject_threshold = self.config.get("faq_generation", {}).get("auto_reject_below_score", 0.60)
        
        self._log("FAQValidationAgent initialized")
    
    def _log(self, message: str):
        log_file = self.config["paths"].get("generation_logs", "logs/faq_generation.txt")
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        with open(log_file, "a") as f:
            f.write(f"{datetime.now()} | FAQValidationAgent | {message}\n")
    
    def _load_existing_faqs(self) -> List[Dict]:
        try:
            with open(self.faqs_path, "r") as f:
                return json.load(f)
        except:
            return []
    
    def _get_embedding(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def validate_candidate(self, candidate: Dict) -> Dict[str, Any]:
        validation_result = {
            "id": candidate["id"],
            "validation_status": "approved_for_review",
            "duplicate_check": "pass",
            "quality_score": 0.0,
            "priority_score": 0.0,
            "validation_notes": []
        }
        
        duplicate_result = self._detect_duplicates(candidate["question"])
        if duplicate_result["is_duplicate"]:
            validation_result["validation_status"] = "rejected"
            validation_result["duplicate_check"] = "fail"
            validation_result["validation_notes"].append(
                f"Duplicate of existing FAQ: '{duplicate_result['similar_to']}' (similarity: {duplicate_result['similarity']:.2f})"
            )
            self._log(f"Rejected candidate {candidate['id']} - duplicate")
            return validation_result
        elif duplicate_result.get("near_duplicate"):
            validation_result["validation_notes"].append(
                f"Near-duplicate warning: Similar to '{duplicate_result['similar_to']}' (similarity: {duplicate_result['similarity']:.2f})"
            )
        
        quality_checks = self._check_quality(candidate["question"], candidate["answer"])
        validation_result["quality_score"] = quality_checks["score"]
        validation_result["validation_notes"].extend(quality_checks["notes"])
        
        if quality_checks["score"] < self.auto_reject_threshold:
            validation_result["validation_status"] = "rejected"
            validation_result["validation_notes"].append(
                f"Auto-rejected: Quality score {quality_checks['score']:.2f} below threshold {self.auto_reject_threshold}"
            )
            self._log(f"Rejected candidate {candidate['id']} - low quality")
            return validation_result
        
        priority = self._calculate_priority(candidate)
        validation_result["priority_score"] = priority
        
        category_check = self._verify_category(candidate["question"], candidate["suggested_function"])
        if not category_check["confident"]:
            validation_result["validation_notes"].append(
                f"Category suggestion uncertain: {candidate['suggested_function']} (consider: {category_check['alternatives']})"
            )
        
        self._log(f"Validated candidate {candidate['id']}: {validation_result['validation_status']} (quality: {quality_checks['score']:.2f}, priority: {priority:.2f})")
        
        return validation_result
    
    def _detect_duplicates(self, question: str) -> Dict[str, Any]:
        existing_faqs = self._load_existing_faqs()
        
        if not existing_faqs:
            return {"is_duplicate": False}
        
        try:
            q_emb = self._get_embedding(question)
            
            for faq in existing_faqs:
                faq_emb = self._get_embedding(faq["question"])
                similarity = cosine_similarity([q_emb], [faq_emb])[0][0]
                
                if similarity >= self.duplicate_threshold:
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
            self._log(f"Error in duplicate detection: {str(e)}")
            return {"is_duplicate": False, "error": str(e)}
    
    def _check_quality(self, question: str, answer: str) -> Dict[str, Any]:
        score = 1.0
        notes = []
        
        if len(question) < 10:
            score -= 0.2
            notes.append("Question too short (< 10 chars)")
        elif len(question) > 150:
            score -= 0.15
            notes.append("Question too long (> 150 chars)")
        
        if len(answer) < 20:
            score -= 0.25
            notes.append("Answer too short (< 20 chars)")
        elif len(answer) > 400:
            score -= 0.15
            notes.append("Answer too long (> 400 chars)")
        
        question_starters = ["how", "what", "when", "where", "can", "do", "is", "are", "who", "why"]
        if not any(question.lower().startswith(starter) for starter in question_starters):
            score -= 0.15
            notes.append("Question doesn't start with typical question word")
        
        if not question.strip().endswith("?"):
            score -= 0.1
            notes.append("Question missing question mark")
        
        if not answer.strip().endswith((".", "!", "?")):
            score -= 0.1
            notes.append("Answer missing punctuation")
        
        if not any(char.isupper() for char in answer):
            score -= 0.1
            notes.append("Answer has no capital letters")
        
        actionable_words = ["go to", "click", "submit", "contact", "use", "visit", "email", "call", "download", "install"]
        if not any(word in answer.lower() for word in actionable_words):
            score -= 0.05
            notes.append("Answer might lack actionable steps")
        
        score = max(0.0, min(1.0, score))
        
        if score >= 0.85:
            notes.append("✅ High quality")
        elif score >= 0.70:
            notes.append("⚠️ Moderate quality - review recommended")
        else:
            notes.append("❌ Low quality - needs improvement")
        
        return {"score": score, "notes": notes}
    
    def _calculate_priority(self, candidate: Dict) -> float:
        confidence = candidate.get("confidence_score", 0.5)
        frequency = candidate.get("query_frequency", 1)
        
        frequency_score = min(frequency / 10.0, 1.0)
        
        created_at = datetime.fromisoformat(candidate.get("created_at", datetime.now().isoformat()))
        days_old = (datetime.now() - created_at).days
        recency_score = max(0, 1.0 - (days_old / 30.0))
        
        priority = (confidence * 0.4) + (frequency_score * 0.4) + (recency_score * 0.2)
        
        return round(priority * 10, 2)
    
    def _verify_category(self, question: str, suggested_function: str) -> Dict[str, Any]:
        question_lower = question.lower()
        
        categories = {
            "HR": ["leave", "parental", "benefits", "hr", "vacation", "time off", "remote work", "wfh", "employee"],
            "Finance": ["payroll", "expense", "travel", "reimbursement", "budget", "invoice", "payment"],
            "IT": ["password", "software", "vpn", "laptop", "access", "it", "technical", "system", "computer"],
            "Legal": ["contract", "nda", "legal", "compliance", "agreement", "policy", "terms"]
        }
        
        scores = {}
        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in question_lower)
            scores[category] = score
        
        if scores[suggested_function] >= 1:
            return {"confident": True, "alternatives": []}
        
        sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [cat for cat, score in sorted_cats[:2] if score > 0 and cat != suggested_function]
        
        return {
            "confident": False,
            "alternatives": alternatives if alternatives else ["General"]
        }
    
    def validate_batch(self, candidates: List[Dict]) -> Dict[str, Any]:
        validated = []
        rejected = []
        
        for candidate in candidates:
            result = self.validate_candidate(candidate)
            
            validated_candidate = {**candidate, **result}
            
            if result["validation_status"] == "rejected":
                rejected.append({
                    "id": candidate["id"],
                    "question": candidate["question"],
                    "reason": "; ".join(result["validation_notes"])
                })
            else:
                validated.append(validated_candidate)
        
        validated.sort(key=lambda x: x["priority_score"], reverse=True)
        
        self._log(f"Batch validation: {len(validated)} approved, {len(rejected)} rejected")
        
        return {
            "validated_candidates": validated,
            "rejected": rejected,
            "summary": {
                "total": len(candidates),
                "approved_for_review": len(validated),
                "auto_rejected": len(rejected)
            }
        }
