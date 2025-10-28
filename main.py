import os
import json
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

from agents.intent_agent import IntentAgent
from agents.faq_agent import FAQAgent
from agents.document_retrieval_agent import DocumentRetrievalAgent
from agents.answer_synthesis_agent import AnswerSynthesisAgent
from agents.verification_agent import VerificationAgent

load_dotenv()


class ChatbotOrchestrator:
    def __init__(self, config_path="config.json"):
        self.config_path = config_path
        
        print("Initializing agents...")
        self.intent_agent = IntentAgent(config_path)
        self.faq_agent = FAQAgent(config_path)
        self.doc_agent = DocumentRetrievalAgent(config_path)
        self.synthesis_agent = AnswerSynthesisAgent(config_path)
        self.verification_agent = VerificationAgent(config_path)
        print("All agents initialized successfully!")
    
    def run(self, query: str) -> Dict[str, Any]:
        intent = self.intent_agent.classify_intent(query)
        
        if intent == "faq":
            faq_result = self.faq_agent.find_answer(query)
            
            if faq_result:
                synthesized = self.synthesis_agent.synthesize_from_faq(query, faq_result)
                answer = synthesized["answer"]
                context = f"FAQ: {faq_result['matched_question']}"
            else:
                doc_results = self.doc_agent.retrieve(query)
                synthesized = self.synthesis_agent.synthesize_from_documents(query, doc_results)
                answer = synthesized["answer"]
                context = "Documents"
        else:
            doc_results = self.doc_agent.retrieve(query)
            synthesized = self.synthesis_agent.synthesize_from_documents(query, doc_results)
            answer = synthesized["answer"]
            context = "Documents"
        
        verification = self.verification_agent.verify(query, answer, context)
        
        final_result = {
            "query": query,
            "answer": answer,
            "intent": intent,
            "source": synthesized.get("source", "Unknown"),
            "verification": verification,
            **synthesized
        }
        
        return final_result


app = FastAPI(title="Multi-Agent Company Chatbot")
bot = None


@app.on_event("startup")
async def startup_event():
    global bot
    bot = ChatbotOrchestrator()


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    query: str
    answer: str
    intent: str
    source: str
    confidence: float
    verification_status: str


@app.post("/ask", response_model=None)
async def ask_question(request: QueryRequest):
    if not bot:
        raise HTTPException(status_code=500, detail="Chatbot not initialized")
    
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    try:
        result = bot.run(request.question)
        
        response = {
            "query": result["query"],
            "answer": result["answer"],
            "intent": result["intent"],
            "source": result["source"],
            "confidence": result["verification"]["confidence"],
            "verification_status": result["verification"]["status"],
            "details": result
        }
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")


@app.get("/")
async def root():
    return {
        "message": "Multi-Agent Company Chatbot API",
        "endpoints": {
            "/ask": "POST - Ask a question",
            "/health": "GET - Health check"
        }
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "agents_loaded": bot is not None}


def cli_mode():
    print("=" * 50)
    print("Multi-Agent Company Chatbot - CLI Mode")
    print("=" * 50)
    
    bot = ChatbotOrchestrator()
    
    print("\nType your question (or 'exit' to quit)\n")
    
    while True:
        try:
            query = input("You: ").strip()
            
            if query.lower() in ["exit", "quit", "q"]:
                print("Goodbye!")
                break
            
            if not query:
                continue
            
            result = bot.run(query)
            
            print(f"\nBot: {result['answer']}")
            print(f"Source: {result['source']}")
            print(f"Confidence: {result['verification']['confidence']:.2f}")
            print(f"Status: {result['verification']['status']}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {str(e)}\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        cli_mode()
    else:
        print("Starting API server...")
        print("Access the API at http://localhost:8000")
        print("API docs at http://localhost:8000/docs")
        uvicorn.run(app, host="0.0.0.0", port=8000)