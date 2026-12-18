"""
Quick Test Runner
Fast evaluation with minimal output
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from evaluation.run_evaluation import RAGEvaluator
from assistant import HybridAssistant


def quick_test():
    """Run quick evaluation test"""
    
    print("🚀 Quick RAG Evaluation Test")
    print("=" * 50)
    print()
    
    # Initialize
    print("Initializing assistant...")
    assistant = HybridAssistant()
    assistant.initialize()
    print()
    
    # Test questions
    test_questions = [
        {
            "q": "What is IoT?",
            "expected_in": True,
            "test": "Knowledge base query"
        },
        {
            "q": "What is the capital of France?",
            "expected_in": False,
            "test": "Non-knowledge base query"
        },
        {
            "q": "What are cybersecurity threats?",
            "expected_in": True,
            "test": "Domain-specific query"
        }
    ]
    
    evaluator = RAGEvaluator(assistant)
    
    print("Running quick tests...")
    print()
    
    for i, test in enumerate(test_questions, 1):
        print(f"Test {i}: {test['test']}")
        print(f"Question: {test['q']}")
        
        # Get answer
        response = assistant.ask(test['q'])
        answer = response.get('answer', '')
        source_type = response.get('source_type', '')
        sources = response.get('sources', [])
        
        # Quick metrics
        if sources:
            source_docs = [doc.page_content for doc in sources]
            groundedness = evaluator.metrics.groundedness_score(answer, source_docs)
            
            print(f"Answer: {answer[:100]}...")
            print(f"Source: {source_type}")
            print(f"Groundedness: {groundedness['groundedness']:.2f}")
            print(f"Hallucination Risk: {groundedness['hallucination_risk']:.2f}")
            
            # Check expectations
            if test['expected_in'] and groundedness['groundedness'] > 0.7:
                print("✓ PASS - Good answer from knowledge base")
            elif not test['expected_in'] and source_type == 'general':
                print("✓ PASS - Correctly used general knowledge")
            else:
                print("✗ FAIL - Unexpected behavior")
        else:
            print(f"Answer: {answer[:100]}...")
            print(f"Source: {source_type}")
            if not test['expected_in']:
                print("✓ PASS - No hallucination")
            else:
                print("⚠ WARNING - Should have found in knowledge base")
        
        print()
    
    print("=" * 50)
    print("Quick test complete!")
    print()
    print("For full evaluation, run:")
    print("  python evaluation/run_evaluation.py")


if __name__ == "__main__":
    quick_test()
