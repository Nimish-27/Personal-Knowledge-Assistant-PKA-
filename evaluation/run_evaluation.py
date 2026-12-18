"""
RAG System Evaluation Runner
Executes comprehensive testing of the cosine-retrieval RAG system
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Ensure we're running from project root
project_root = Path(__file__).parent.parent
os.chdir(project_root)

# Add parent directory to path
sys.path.insert(0, str(project_root))

from evaluation.metrics import RAGMetrics, HumanEvaluationTemplate
from assistant import HybridAssistant
from config import Config


class RAGEvaluator:
    """Run comprehensive RAG evaluation"""
    
    def __init__(self, assistant: HybridAssistant):
        self.assistant = assistant
        self.metrics = RAGMetrics()
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "config": {
                "llm_provider": Config.LLM_PROVIDER,
                "top_k_results": Config.TOP_K_RESULTS,
                "similarity_threshold": Config.SIMILARITY_THRESHOLD
            },
            "test_results": [],
            "aggregate_metrics": {}
        }
    
    def load_test_dataset(self, dataset_path: str = None) -> Dict:
        """Load test dataset"""
        if dataset_path is None:
            dataset_path = Path(__file__).parent / "test_dataset.json"
        
        with open(dataset_path, 'r') as f:
            return json.load(f)
    
    def run_all_tests(self) -> Dict:
        """Run all evaluation tests"""
        print("=" * 60)
        print("🧪 RAG SYSTEM EVALUATION STARTING")
        print("=" * 60)
        print()
        
        dataset = self.load_test_dataset()
        
        # Initialize assistant
        if not self.assistant.is_initialized:
            print("🔄 Initializing assistant...")
            self.assistant.initialize()
            print()
        
        # Run each test case
        test_cases = dataset.get('test_cases', [])
        print(f"📋 Running {len(test_cases)} test cases...")
        print()
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"Test {i}/{len(test_cases)}: {test_case['id']} ({test_case['type']})")
            result = self.run_single_test(test_case)
            self.results['test_results'].append(result)
            print(f"  ✓ {result['summary']}")
            print()
        
        # Calculate aggregate metrics
        self.calculate_aggregate_metrics()
        
        # Generate report
        self.generate_report()
        
        return self.results
    
    def run_single_test(self, test_case: Dict) -> Dict:
        """Run a single test case"""
        question = test_case['question']
        ground_truth = test_case['ground_truth_answer']
        
        # Get answer from assistant
        response = self.assistant.ask(question)
        answer = response.get('answer', '')
        
        # Handle sources - can be Document objects or dicts
        sources = response.get('sources', [])
        source_docs = []
        for doc in sources:
            if hasattr(doc, 'page_content'):
                source_docs.append(doc.page_content)
            elif isinstance(doc, dict) and 'page_content' in doc:
                source_docs.append(doc['page_content'])
            elif isinstance(doc, str):
                source_docs.append(doc)
        
        # 1️⃣ Groundedness Check
        groundedness = self.metrics.groundedness_score(answer, source_docs)
        
        # 2️⃣ Retrieval Quality
        retrieved_doc_names = []
        for doc in sources:
            if hasattr(doc, 'metadata'):
                retrieved_doc_names.append(doc.metadata.get('source', 'unknown'))
            elif isinstance(doc, dict) and 'metadata' in doc:
                retrieved_doc_names.append(doc['metadata'].get('source', 'unknown'))
        
        relevant_doc_names = test_case.get('relevant_documents', [])
        
        recall_k = self.metrics.recall_at_k(retrieved_doc_names, relevant_doc_names, k=Config.TOP_K_RESULTS)
        precision_k = self.metrics.precision_at_k(retrieved_doc_names, relevant_doc_names, k=Config.TOP_K_RESULTS)
        mrr = self.metrics.mean_reciprocal_rank(retrieved_doc_names, relevant_doc_names)
        
        # 3️⃣ Answer Quality
        exact_match = self.metrics.exact_match(answer, ground_truth)
        f1 = self.metrics.f1_score(answer, ground_truth)
        semantic_sim = self.metrics.semantic_similarity(answer, ground_truth)
        
        # 4️⃣ Faithfulness, Fluency, Completeness
        quality = self.metrics.evaluate_answer_quality(answer, source_docs, ground_truth)
        
        # Compile results
        result = {
            "test_id": test_case['id'],
            "test_type": test_case['type'],
            "question": question,
            "answer": answer[:200] + "..." if len(answer) > 200 else answer,
            "metrics": {
                "groundedness": groundedness['groundedness'],
                "hallucination_risk": groundedness['hallucination_risk'],
                "recall@k": recall_k,
                "precision@k": precision_k,
                "mrr": mrr,
                "exact_match": exact_match,
                "f1_score": f1,
                "semantic_similarity": semantic_sim,
                "faithfulness": quality['faithfulness'],
                "completeness": quality['completeness'],
                "relevance": quality['relevance'],
                "fluency": quality['fluency'],
                "overall_quality": quality['overall']
            },
            "source_type": response.get('source_type', 'unknown'),
            "num_sources": len(source_docs)
        }
        
        # Summary
        if groundedness['groundedness'] >= 0.8 and f1 >= 0.5:
            result['summary'] = "PASS - Good answer"
        elif groundedness['groundedness'] < 0.5:
            result['summary'] = f"FAIL - Hallucination detected ({groundedness['hallucination_risk']:.1%})"
        elif f1 < 0.3:
            result['summary'] = "FAIL - Low relevance"
        else:
            result['summary'] = "PARTIAL - Needs improvement"
        
        return result
    
    def calculate_aggregate_metrics(self):
        """Calculate aggregate metrics across all tests"""
        if not self.results['test_results']:
            return
        
        metrics_to_aggregate = [
            'groundedness', 'hallucination_risk', 'recall@k', 'precision@k',
            'mrr', 'f1_score', 'semantic_similarity', 'faithfulness',
            'completeness', 'relevance', 'fluency', 'overall_quality'
        ]
        
        aggregated = {}
        
        for metric in metrics_to_aggregate:
            values = [
                test['metrics'][metric] 
                for test in self.results['test_results']
                if metric in test['metrics']
            ]
            
            if values:
                aggregated[metric] = {
                    "mean": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
        
        # Pass rate
        passed = sum(1 for test in self.results['test_results'] if 'PASS' in test['summary'])
        total = len(self.results['test_results'])
        aggregated['pass_rate'] = passed / total if total > 0 else 0.0
        
        self.results['aggregate_metrics'] = aggregated
    
    def generate_report(self):
        """Generate evaluation report"""
        print()
        print("=" * 60)
        print("📊 EVALUATION REPORT")
        print("=" * 60)
        print()
        
        # Configuration
        print("⚙️  CONFIGURATION:")
        print(f"  LLM Provider: {self.results['config']['llm_provider']}")
        print("  Retrieval: cosine similarity")
        print(f"  Top-K Results: {self.results['config']['top_k_results']}")
        print()
        
        # Aggregate Metrics
        print("📈 AGGREGATE METRICS:")
        agg = self.results['aggregate_metrics']
        
        print(f"  Pass Rate: {agg.get('pass_rate', 0):.1%}")
        print()
        print(f"  Groundedness: {agg['groundedness']['mean']:.3f} (min: {agg['groundedness']['min']:.3f}, max: {agg['groundedness']['max']:.3f})")
        print(f"  Hallucination Risk: {agg['hallucination_risk']['mean']:.3f}")
        print()
        print(f"  Retrieval Quality:")
        print(f"    Recall@{Config.TOP_K_RESULTS}: {agg['recall@k']['mean']:.3f}")
        print(f"    Precision@{Config.TOP_K_RESULTS}: {agg['precision@k']['mean']:.3f}")
        print(f"    MRR: {agg['mrr']['mean']:.3f}")
        print()
        print(f"  Answer Quality:")
        print(f"    F1 Score: {agg['f1_score']['mean']:.3f}")
        print(f"    Semantic Similarity: {agg['semantic_similarity']['mean']:.3f}")
        print(f"    Faithfulness: {agg['faithfulness']['mean']:.3f}")
        print(f"    Completeness: {agg['completeness']['mean']:.3f}")
        print(f"    Relevance: {agg['relevance']['mean']:.3f}")
        print(f"    Overall Quality: {agg['overall_quality']['mean']:.3f}")
        print()
        
        # Test Results Summary
        print("📋 TEST RESULTS:")
        for i, test in enumerate(self.results['test_results'], 1):
            status = "✓" if "PASS" in test['summary'] else "✗"
            print(f"  {status} Test {i}: {test['test_id']} - {test['summary']}")
        print()
        
        # Save to file
        output_path = Path(__file__).parent / f"evaluation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"📄 Full report saved to: {output_path}")
        print()
        print("=" * 60)
    
    def generate_human_evaluation_forms(self, output_dir: str = None):
        """Generate forms for human evaluation"""
        if output_dir is None:
            output_dir = Path(__file__).parent / "human_evaluation_forms"
        
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        dataset = self.load_test_dataset()
        questions = dataset.get('human_evaluation_questions', [])
        
        print(f"📝 Generating human evaluation forms for {len(questions)} questions...")
        
        for i, question in enumerate(questions, 1):
            # Get answer from assistant
            response = self.assistant.ask(question)
            answer = response.get('answer', '')
            source_docs = [doc.page_content[:300] for doc in response.get('sources', [])]
            
            # Generate form
            form = HumanEvaluationTemplate.generate_evaluation_form(
                question, answer, source_docs
            )
            
            # Save to file
            form_path = output_dir / f"evaluation_form_{i:02d}.txt"
            with open(form_path, 'w', encoding='utf-8') as f:
                f.write(form)
        
        print(f"✓ Forms saved to: {output_dir}")
        print()


def main():
    """Main evaluation runner"""
    print("🚀 Starting RAG Evaluation")
    print()
    
    # Initialize assistant
    assistant = HybridAssistant()
    
    # Create evaluator
    evaluator = RAGEvaluator(assistant)
    
    # Run all tests
    results = evaluator.run_all_tests()
    
    # Generate human evaluation forms (optional)
    print("Generate human evaluation forms? (y/n): ", end="")
    if input().lower() == 'y':
        evaluator.generate_human_evaluation_forms()
    
    print("✅ Evaluation complete!")
    
    return results


if __name__ == "__main__":
    main()
