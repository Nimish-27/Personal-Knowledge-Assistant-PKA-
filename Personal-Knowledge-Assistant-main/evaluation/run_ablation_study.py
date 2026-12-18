"""
Ablation Study for Personal Knowledge Assistant
Systematically evaluates the contribution of each component to system performance
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import copy

# Ensure we're running from project root
project_root = Path(__file__).parent.parent
os.chdir(project_root)

# Add parent directory to path
sys.path.insert(0, str(project_root))

from evaluation.metrics import RAGMetrics
from assistant import HybridAssistant
from config import Config


class AblationStudy:
    """
    Ablation Study Framework
    
    Tests the contribution of:
    1. Cosine similarity retrieval settings
    2. Chunk Size variations
    3. Top-K retrieval count
    4. Self-Reflection capability
    """
    
    def __init__(self):
        self.metrics = RAGMetrics()
        self.baseline_config = self._get_baseline_config()
        self.results = {
            "study_metadata": {
                "timestamp": datetime.now().isoformat(),
                "description": "Systematic ablation study of PKA components",
                "baseline_config": self.baseline_config
            },
            "ablation_results": [],
            "comparative_analysis": {}
        }
        
    def _get_baseline_config(self) -> Dict[str, Any]:
        """Get current baseline configuration"""
        return {
            "llm_provider": Config.LLM_PROVIDER,
            "top_k_results": Config.TOP_K_RESULTS,
            "similarity_threshold": Config.SIMILARITY_THRESHOLD,
            "enable_reflection": Config.ENABLE_REFLECTION,
            "chunk_size": Config.CHUNK_SIZE,
            "chunk_overlap": Config.CHUNK_OVERLAP
        }
    
    def load_test_dataset(self, dataset_path: str = None) -> Dict:
        """Load test dataset"""
        if dataset_path is None:
            dataset_path = Path(__file__).parent / "test_dataset.json"
        
        with open(dataset_path, 'r') as f:
            return json.load(f)
    
    def run_full_ablation_study(self, test_subset_size: int = None) -> Dict:
        """
        Run complete ablation study
        
        Args:
            test_subset_size: Number of test cases to use (None = all)
        """
        print("=" * 80)
        print("🔬 ABLATION STUDY: Personal Knowledge Assistant")
        print("=" * 80)
        print()
        
        # Load test dataset
        dataset = self.load_test_dataset()
        test_cases = dataset.get('test_cases', [])
        
        if test_subset_size:
            test_cases = test_cases[:test_subset_size]
            print(f"📊 Using subset of {len(test_cases)} test cases for faster evaluation")
        else:
            print(f"📊 Using all {len(test_cases)} test cases")
        
        print()
        
        # Define ablation configurations
        ablation_configs = self._generate_ablation_configs()
        
        print(f"🧪 Testing {len(ablation_configs)} configurations:")
        print()
        
        # Run evaluation for each configuration
        for i, config in enumerate(ablation_configs, 1):
            print(f"\n{'=' * 80}")
            print(f"Configuration {i}/{len(ablation_configs)}: {config['name']}")
            print(f"{'=' * 80}")
            print(f"Description: {config['description']}")
            print()
            
            result = self._run_single_ablation(config, test_cases)
            self.results['ablation_results'].append(result)
            
            print(f"\n✅ Completed {config['name']}")
            print(f"   Average Scores:")
            avg_scores = result['aggregate_metrics']
            print(f"   - Answer Relevance: {avg_scores.get('avg_answer_relevance', 0):.3f}")
            print(f"   - Groundedness: {avg_scores.get('avg_groundedness', 0):.3f}")
            print(f"   - Context Precision: {avg_scores.get('avg_context_precision', 0):.3f}")
            print()
        
        # Perform comparative analysis
        print("\n" + "=" * 80)
        print("📈 COMPARATIVE ANALYSIS")
        print("=" * 80)
        print()
        
        self._perform_comparative_analysis()
        
        # Save results
        self._save_results()
        
        # Print summary
        self._print_summary()
        
        return self.results
    
    def _generate_ablation_configs(self) -> List[Dict[str, Any]]:
        """Generate all ablation configurations to test"""
        configs = []
        
        # 1. BASELINE (Current optimal configuration)
        configs.append({
            "name": "BASELINE",
            "description": "Current optimal configuration with all features enabled",
            "config_overrides": {}
        })
        
        # 2. ABLATION: Different Top-K values
        for k in [1, 3, 5, 10]:
            configs.append({
                "name": f"TOP_K_{k}",
                "description": f"Retrieve top {k} documents instead of baseline",
                "config_overrides": {
                    "TOP_K_RESULTS": k
                }
            })
        
        # 3. ABLATION: Different Chunk Sizes
        for chunk_size in [250, 500, 750, 1000]:
            configs.append({
                "name": f"CHUNK_{chunk_size}",
                "description": f"Chunk size of {chunk_size} tokens",
                "config_overrides": {
                    "CHUNK_SIZE": chunk_size,
                    "CHUNK_OVERLAP": chunk_size // 10  # 10% overlap
                }
            })
        
        # 4. ABLATION: No Reflection
        configs.append({
            "name": "NO_REFLECTION",
            "description": "Disable self-reflection feature",
            "config_overrides": {
                "ENABLE_REFLECTION": False
            }
        })
        
        # 5. ABLATION: With Reflection
        configs.append({
            "name": "WITH_REFLECTION",
            "description": "Enable self-reflection feature",
            "config_overrides": {
                "ENABLE_REFLECTION": True
            }
        })
        
        # 6. ABLATION: Minimal System
        configs.append({
            "name": "MINIMAL",
            "description": "Minimal configuration - no reflection, top-1, small chunks",
            "config_overrides": {
                "ENABLE_REFLECTION": False,
                "TOP_K_RESULTS": 1,
                "CHUNK_SIZE": 250
            }
        })
        
        return configs
    
    def _run_single_ablation(self, config: Dict, test_cases: List[Dict]) -> Dict:
        """Run evaluation for a single ablation configuration"""
        
        # Apply config overrides
        original_values = {}
        for key, value in config['config_overrides'].items():
            if hasattr(Config, key):
                original_values[key] = getattr(Config, key)
                setattr(Config, key, value)
                print(f"   ⚙️  {key} = {value}")
        
        if not config['config_overrides']:
            print("   ⚙️  Using baseline configuration")
        
        print()
        
        # Initialize assistant with this configuration
        assistant = HybridAssistant()
        
        try:
            assistant.initialize()
        except Exception as e:
            print(f"   ⚠️  Warning during initialization: {e}")
        
        # Run tests
        test_results = []
        total_time = 0
        
        for i, test_case in enumerate(test_cases, 1):
            if i <= 3 or i == len(test_cases):  # Print first 3 and last
                print(f"   Test {i}/{len(test_cases)}: {test_case['id']}", end=" ")
            elif i == 4:
                print(f"   ... (running tests {i}-{len(test_cases)-1}) ...", end=" ")
                
            result = self._evaluate_single_query(
                assistant, 
                test_case['question'],
                test_case.get('ground_truth_answer', ''),
                test_case.get('expected_sources', [])
            )
            
            test_results.append(result)
            total_time += result.get('response_time', 0)
            
            if i <= 3 or i == len(test_cases):
                print(f"✓")
        
        print()
        
        # Restore original config
        for key, value in original_values.items():
            setattr(Config, key, value)
        
        # Calculate aggregate metrics
        aggregate = self._calculate_aggregate_metrics(test_results)
        aggregate['total_response_time'] = total_time
        aggregate['avg_response_time'] = total_time / len(test_results) if test_results else 0
        
        return {
            "config_name": config['name'],
            "description": config['description'],
            "config_overrides": config['config_overrides'],
            "test_results": test_results,
            "aggregate_metrics": aggregate,
            "num_tests": len(test_results)
        }
    
    def _evaluate_single_query(
        self, 
        assistant: HybridAssistant, 
        question: str,
        ground_truth: str,
        expected_sources: List[str]
    ) -> Dict:
        """Evaluate a single query"""
        import time
        
        # Get response
        start_time = time.time()
        
        try:
            response = assistant.ask(question)
            response_time = time.time() - start_time
            
            answer = response.get('answer', '')
            sources = response.get('sources', [])
            
            # Extract source texts
            source_texts = []
            for source in sources:
                if isinstance(source, dict):
                    source_texts.append(source.get('content', ''))
                else:
                    source_texts.append(str(source))
            
            # Calculate metrics
            groundedness = self.metrics.groundedness_score(answer, source_texts)
            
            # Answer relevance (semantic similarity with ground truth)
            if ground_truth:
                answer_relevance = self.metrics.answer_similarity(answer, ground_truth)
            else:
                answer_relevance = 0.5  # Neutral if no ground truth
            
            # Context precision (were expected sources retrieved?)
            if expected_sources:
                retrieved_ids = [s.get('id', '') if isinstance(s, dict) else str(s) for s in sources]
                context_precision = len(set(expected_sources) & set(retrieved_ids)) / len(expected_sources)
            else:
                context_precision = 0.5  # Neutral if no expected sources
            
            return {
                "question": question,
                "answer": answer,
                "num_sources": len(sources),
                "groundedness": groundedness['groundedness'],
                "hallucination_risk": groundedness['hallucination_risk'],
                "answer_relevance": answer_relevance,
                "context_precision": context_precision,
                "response_time": response_time,
                "success": True
            }
            
        except Exception as e:
            return {
                "question": question,
                "error": str(e),
                "response_time": time.time() - start_time,
                "success": False,
                "groundedness": 0.0,
                "hallucination_risk": 1.0,
                "answer_relevance": 0.0,
                "context_precision": 0.0,
                "num_sources": 0
            }
    
    def _calculate_aggregate_metrics(self, test_results: List[Dict]) -> Dict:
        """Calculate aggregate metrics across all tests"""
        if not test_results:
            return {}
        
        successful_tests = [r for r in test_results if r.get('success', False)]
        
        if not successful_tests:
            return {
                "success_rate": 0.0,
                "avg_groundedness": 0.0,
                "avg_hallucination_risk": 1.0,
                "avg_answer_relevance": 0.0,
                "avg_context_precision": 0.0,
                "avg_num_sources": 0.0
            }
        
        return {
            "success_rate": len(successful_tests) / len(test_results),
            "avg_groundedness": sum(r['groundedness'] for r in successful_tests) / len(successful_tests),
            "avg_hallucination_risk": sum(r['hallucination_risk'] for r in successful_tests) / len(successful_tests),
            "avg_answer_relevance": sum(r['answer_relevance'] for r in successful_tests) / len(successful_tests),
            "avg_context_precision": sum(r['context_precision'] for r in successful_tests) / len(successful_tests),
            "avg_num_sources": sum(r['num_sources'] for r in successful_tests) / len(successful_tests),
            "num_successful": len(successful_tests),
            "num_failed": len(test_results) - len(successful_tests)
        }
    
    def _perform_comparative_analysis(self):
        """Perform comparative analysis between configurations"""
        
        # Find baseline results
        baseline = None
        for result in self.results['ablation_results']:
            if result['config_name'] == 'BASELINE':
                baseline = result
                break
        
        if not baseline:
            print("⚠️  No baseline configuration found")
            return
        
        baseline_metrics = baseline['aggregate_metrics']
        
        # Compare each configuration to baseline
        comparisons = []
        
        for result in self.results['ablation_results']:
            if result['config_name'] == 'BASELINE':
                continue
            
            metrics = result['aggregate_metrics']
            
            comparison = {
                "config_name": result['config_name'],
                "description": result['description'],
                "performance_delta": {}
            }
            
            # Calculate deltas for key metrics
            for metric in ['avg_groundedness', 'avg_answer_relevance', 'avg_context_precision']:
                baseline_val = baseline_metrics.get(metric, 0)
                current_val = metrics.get(metric, 0)
                delta = current_val - baseline_val
                percent_change = (delta / baseline_val * 100) if baseline_val > 0 else 0
                
                comparison['performance_delta'][metric] = {
                    "absolute_change": delta,
                    "percent_change": percent_change,
                    "baseline_value": baseline_val,
                    "current_value": current_val
                }
            
            # Calculate response time delta
            baseline_time = baseline_metrics.get('avg_response_time', 0)
            current_time = metrics.get('avg_response_time', 0)
            time_delta = current_time - baseline_time
            
            comparison['performance_delta']['avg_response_time'] = {
                "absolute_change": time_delta,
                "percent_change": (time_delta / baseline_time * 100) if baseline_time > 0 else 0,
                "baseline_value": baseline_time,
                "current_value": current_time
            }
            
            # Overall impact score (weighted combination)
            impact_score = (
                comparison['performance_delta']['avg_groundedness']['percent_change'] * 0.4 +
                comparison['performance_delta']['avg_answer_relevance']['percent_change'] * 0.4 +
                comparison['performance_delta']['avg_context_precision']['percent_change'] * 0.2
            )
            
            comparison['overall_impact_score'] = impact_score
            
            comparisons.append(comparison)
        
        # Sort by impact (best to worst)
        comparisons.sort(key=lambda x: x['overall_impact_score'], reverse=True)
        
        self.results['comparative_analysis'] = {
            "baseline": baseline['config_name'],
            "comparisons": comparisons
        }
    
    def _save_results(self):
        """Save ablation study results"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ablation_study_{timestamp}.json"
        filepath = Path(__file__).parent / filename
        
        with open(filepath, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n💾 Results saved to: {filename}")
    
    def _print_summary(self):
        """Print summary of ablation study"""
        print("\n" + "=" * 80)
        print("📊 ABLATION STUDY SUMMARY")
        print("=" * 80)
        print()
        
        comparisons = self.results['comparative_analysis'].get('comparisons', [])
        
        if not comparisons:
            print("No comparisons available")
            return
        
        print("🏆 TOP 5 CONFIGURATIONS (by overall impact):")
        print()
        
        for i, comp in enumerate(comparisons[:5], 1):
            print(f"{i}. {comp['config_name']}")
            print(f"   {comp['description']}")
            print(f"   Overall Impact: {comp['overall_impact_score']:+.2f}%")
            
            # Show key metric changes
            groundedness = comp['performance_delta']['avg_groundedness']
            relevance = comp['performance_delta']['avg_answer_relevance']
            
            print(f"   Groundedness: {groundedness['percent_change']:+.1f}% ({groundedness['current_value']:.3f})")
            print(f"   Relevance: {relevance['percent_change']:+.1f}% ({relevance['current_value']:.3f})")
            print()
        
        print("\n⚠️  BOTTOM 3 CONFIGURATIONS (worst impact):")
        print()
        
        for i, comp in enumerate(comparisons[-3:], 1):
            print(f"{i}. {comp['config_name']}")
            print(f"   {comp['description']}")
            print(f"   Overall Impact: {comp['overall_impact_score']:+.2f}%")
            print()
        
        # Key insights
        print("\n💡 KEY INSIGHTS:")
        print()
        
        # Find most impactful component
        best = comparisons[0]
        worst = comparisons[-1]
        
        print(f"✅ Most beneficial change: {best['config_name']}")
        print(f"   Impact: {best['overall_impact_score']:+.2f}%")
        print()
        
        print(f"❌ Most detrimental change: {worst['config_name']}")
        print(f"   Impact: {worst['overall_impact_score']:+.2f}%")
        print()


def main():
    """Run ablation study"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run ablation study for Personal Knowledge Assistant")
    parser.add_argument(
        '--subset', 
        type=int, 
        default=None,
        help='Number of test cases to use (default: all)'
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Quick mode: use 5 test cases for faster testing'
    )
    
    args = parser.parse_args()
    
    subset_size = 5 if args.quick else args.subset
    
    study = AblationStudy()
    study.run_full_ablation_study(test_subset_size=subset_size)


if __name__ == "__main__":
    main()
