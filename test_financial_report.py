#\!/usr/bin/env python3
"""
Test script to validate financial report document retrieval
"""
from main import ChatbotOrchestrator
import time

def test_question(bot, question, test_num):
    print(f"\n{'='*70}")
    print(f"TEST {test_num}")
    print(f"{'='*70}")
    print(f"Question: {question}")
    print("-" * 70)
    
    result = bot.run(question)
    
    print(f"Answer: {result['answer']}")
    print(f"\nMetadata:")
    print(f"  Intent: {result['intent']}")
    print(f"  Source: {result['source']}")
    print(f"  Confidence: {result['verification']['confidence']:.2f}")
    print(f"  Status: {result['verification']['status']}")
    
    if 'source_files' in result:
        print(f"  Source Files: {', '.join(result['source_files'])}")
    
    return result

def main():
    print("="*70)
    print("FINANCIAL REPORT VALIDATION TEST")
    print("="*70)
    print("\nInitializing chatbot (this may take a few minutes for embeddings)...")
    
    bot = ChatbotOrchestrator()
    
    print("\n✓ Chatbot initialized successfully\!")
    print(f"\nRunning {7} test questions...\n")
    
    # Test questions
    questions = [
        "What was the company's total revenue for 2024?",
        "What are the main business segments or operations?",
        "What were the key financial highlights from the annual report?",
        "What strategic initiatives or future plans were mentioned?",
        "Summarize the company's financial performance in 2024",
        "What markets or regions does the company operate in?",
        "What were the main expenses or costs reported?"
    ]
    
    results = []
    for i, question in enumerate(questions, 1):
        try:
            result = test_question(bot, question, i)
            results.append(result)
            time.sleep(1)  # Brief pause between questions
        except Exception as e:
            print(f"\n❌ Error on test {i}: {str(e)}")
    
    # Summary
    print(f"\n{'='*70}")
    print("TEST SUMMARY")
    print(f"{'='*70}")
    print(f"Total Tests: {len(results)}")
    
    doc_sources = sum(1 for r in results if r.get('source') == 'Documents')
    passed = sum(1 for r in results if r['verification']['status'] == 'PASSED')
    avg_confidence = sum(r['verification']['confidence'] for r in results) / len(results) if results else 0
    
    print(f"Document-based answers: {doc_sources}/{len(results)}")
    print(f"Verification passed: {passed}/{len(results)}")
    print(f"Average confidence: {avg_confidence:.2f}")
    
    if doc_sources == len(results) and passed == len(results):
        print("\n✅ ALL TESTS PASSED - Financial report retrieval working\!")
    else:
        print("\n⚠️  Some tests had issues - review results above")

if __name__ == "__main__":
    main()
