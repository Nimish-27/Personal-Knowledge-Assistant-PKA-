"""
Comprehensive Ablation Study for Personal Knowledge Assistant
Extended version with 35 configurations testing supported system components
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import time
import statistics

# Ensure we're running from project root
project_root = Path(__file__).parent.parent
os.chdir(project_root)

# Add parent directory to path
sys.path.insert(0, str(project_root))

from evaluation.metrics import RAGMetrics
from backend.services.assistant_service import HybridAssistant
from backend.config import settings


class ComprehensiveAblationStudy:
    """
    Comprehensive Ablation Study Framework
    
    Tests configurations covering:
    1. Cosine similarity thresholds
    2. Top-K: 1, 2, 3, 5, 7, 10
    3. Chunk Sizes: 200, 400, 600, 800, 1000, 1200, 1500
    4. Cache: Enabled/Disabled with different TTL
    5. Reflection: On/Off
    6. Combined Optimizations
    7. Performance Profiles (Speed vs Accuracy)
    """
    
    def __init__(self):
        self.metrics = RAGMetrics()
        self.baseline_config = self._get_baseline_config()
        self.results = {
            "study_metadata": {
                "timestamp": datetime.now().isoformat(),
                "description": "Comprehensive cosine-retrieval ablation study with 35 configurations",
                "baseline_config": self.baseline_config,
                "version": "2.0"
            },
            "ablation_results": [],
            "category_analysis": {},
            "comparative_analysis": {},
            "recommendations": {}
        }
        
    def _get_baseline_config(self) -> Dict[str, Any]:
        """Get current baseline configuration"""
        return {
            "llm_provider": settings.LLM_PROVIDER,
            "top_k_results": settings.TOP_K_RESULTS,
            "similarity_threshold": settings.SIMILARITY_THRESHOLD,
            "enable_reflection": settings.ENABLE_REFLECTION,
            "chunk_size": settings.CHUNK_SIZE,
            "chunk_overlap": settings.CHUNK_OVERLAP,
            "redis_enabled": settings.REDIS_ENABLED,
            "cache_ttl": settings.CACHE_TTL
        }
    
    def load_test_dataset(self, dataset_path: str = None) -> Dict:
        """Load test dataset"""
        if dataset_path is None:
            dataset_path = Path(__file__).parent / "test_dataset.json"
        
        with open(dataset_path, 'r') as f:
            return json.load(f)
    
    def run_comprehensive_study(self, test_subset_size: int = None, categories: List[str] = None) -> Dict:
        """
        Run comprehensive ablation study
        
        Args:
            test_subset_size: Number of test cases to use (None = all)
            categories: List of categories to test (None = all)
                       Options: 'topk', 'chunks', 'threshold', 
                               'cache', 'features', 'optimization', 'performance'
        """
        print("=" * 80)
        print("🔬 COMPREHENSIVE ABLATION STUDY")
        print("   Personal Knowledge Assistant v2.0")
        print("=" * 80)
        print()
        
        # Load test dataset
        dataset = self.load_test_dataset()
        test_cases = dataset.get('test_cases', [])
        
        if test_subset_size:
            test_cases = test_cases[:test_subset_size]
            print(f"📊 Using subset of {len(test_cases)} test cases")
        else:
            print(f"📊 Using all {len(test_cases)} test cases")
        
        print()
        
        # Generate configurations
        all_configs = self._generate_comprehensive_configs()
        
        # Filter by categories if specified
        if categories:
            all_configs = [c for c in all_configs if c['category'] in categories]
            print(f"🎯 Testing categories: {', '.join(categories)}")
        
        print(f"🧪 Total configurations to test: {len(all_configs)}")
        print()
        
        # Group by category for organized output
        configs_by_category = {}
        for config in all_configs:
            category = config['category']
            if category not in configs_by_category:
                configs_by_category[category] = []
            configs_by_category[category].append(config)
        
        # Run tests by category
        for category, configs in configs_by_category.items():
            print(f"\n{'=' * 80}")
            print(f"📂 CATEGORY: {category.upper()}")
            print(f"{'=' * 80}")
            print(f"Testing {len(configs)} configurations in this category")
            print()
            
            for i, config in enumerate(configs, 1):
                print(f"\n{'-' * 80}")
                print(f"[{category.upper()}] {i}/{len(configs)}: {config['name']}")
                print(f"{'-' * 80}")
                print(f"Description: {config['description']}")
                print()
                
                result = self._run_single_ablation(config, test_cases)
                self.results['ablation_results'].append(result)
                
                self._print_config_summary(result)
        
        # Perform analyses
        print("\n" + "=" * 80)
        print("📊 PERFORMING COMPREHENSIVE ANALYSIS")
        print("=" * 80)
        print()
        
        self._perform_category_analysis()
        self._perform_comparative_analysis()
        self._generate_recommendations()
        
        # Save results
        self._save_results()
        
        # Print final summary
        self._print_comprehensive_summary()
        
        return self.results
    
    def _generate_comprehensive_configs(self) -> List[Dict[str, Any]]:
        """Generate all test configurations organized by category"""
        configs = []
        
        # ===== CATEGORY 1: BASELINE =====
        configs.append({
            "name": "BASELINE",
            "category": "baseline",
            "description": "Current optimal configuration",
            "config_overrides": {},
            "expected_performance": "reference"
        })
        
        # ===== CATEGORY 2: TOP-K RETRIEVAL =====
        for k in [1, 2, 3, 4, 5, 7, 10, 15]:
            configs.append({
                "name": f"TOP_K_{k}",
                "category": "topk",
                "description": f"Retrieve top {k} documents",
                "config_overrides": {"TOP_K_RESULTS": k},
                "expected_performance": "varies"
            })
        
        # ===== CATEGORY 3: CHUNK SIZES =====
        for chunk_size in [200, 400, 600, 800, 1000, 1200, 1500]:
            configs.append({
                "name": f"CHUNK_{chunk_size}",
                "category": "chunks",
                "description": f"Chunk size: {chunk_size} tokens",
                "config_overrides": {
                    "CHUNK_SIZE": chunk_size,
                    "CHUNK_OVERLAP": chunk_size // 10
                },
                "expected_performance": "varies"
            })
        
        # ===== CATEGORY 4: SIMILARITY THRESHOLDS =====
        for threshold in [0.0, 0.05, 0.1, 0.15, 0.2, 0.3]:
            configs.append({
                "name": f"THRESHOLD_{int(threshold*100):02d}",
                "category": "threshold",
                "description": f"Similarity threshold: {threshold:.2f}",
                "config_overrides": {"SIMILARITY_THRESHOLD": threshold},
                "expected_performance": "varies"
            })
        
        # ===== CATEGORY 5: CACHE CONFIGURATIONS =====
        configs.extend([
            {
                "name": "CACHE_DISABLED",
                "category": "cache",
                "description": "No caching (baseline latency)",
                "config_overrides": {"REDIS_ENABLED": False},
                "expected_performance": "slower"
            },
            {
                "name": "CACHE_SHORT_TTL",
                "category": "cache",
                "description": "Cache with 5-minute TTL",
                "config_overrides": {"REDIS_ENABLED": True, "CACHE_TTL": 300},
                "expected_performance": "fast"
            },
            {
                "name": "CACHE_LONG_TTL",
                "category": "cache",
                "description": "Cache with 24-hour TTL",
                "config_overrides": {"REDIS_ENABLED": True, "CACHE_TTL": 86400},
                "expected_performance": "fast"
            }
        ])
        
        # ===== CATEGORY 6: FEATURE TOGGLES =====
        configs.extend([
            {
                "name": "NO_REFLECTION",
                "category": "features",
                "description": "Disable self-reflection",
                "config_overrides": {"ENABLE_REFLECTION": False},
                "expected_performance": "faster"
            },
            {
                "name": "WITH_REFLECTION",
                "category": "features",
                "description": "Enable self-reflection",
                "config_overrides": {"ENABLE_REFLECTION": True},
                "expected_performance": "better_quality"
            }
        ])
        
        # ===== CATEGORY 7: COMBINED OPTIMIZATIONS =====
        configs.extend([
            {
                "name": "SPEED_OPTIMIZED",
                "category": "optimization",
                "description": "Optimized for speed (cache, top-1, no reflection)",
                "config_overrides": {
                    "REDIS_ENABLED": True,
                    "TOP_K_RESULTS": 1,
                    "ENABLE_REFLECTION": False,
                    "CHUNK_SIZE": 500
                },
                "expected_performance": "fastest"
            },
            {
                "name": "QUALITY_OPTIMIZED",
                "category": "optimization",
                "description": "Optimized for quality (reflection, top-5, large chunks)",
                "config_overrides": {
                    "ENABLE_REFLECTION": True,
                    "TOP_K_RESULTS": 5,
                    "CHUNK_SIZE": 1200
                },
                "expected_performance": "best_quality"
            },
            {
                "name": "BALANCED_OPTIMIZED",
                "category": "optimization",
                "description": "Balanced speed and quality",
                "config_overrides": {
                    "REDIS_ENABLED": True,
                    "TOP_K_RESULTS": 3,
                    "CHUNK_SIZE": 800,
                    "SIMILARITY_THRESHOLD": 0.1
                },
                "expected_performance": "balanced"
            }
        ])
        
        # ===== CATEGORY 8: MINIMAL CONFIGURATIONS =====
        configs.extend([
            {
                "name": "MINIMAL_SYSTEM",
                "category": "optimization",
                "description": "Absolute minimum (cosine search, top-1, small chunks)",
                "config_overrides": {
                    "TOP_K_RESULTS": 1,
                    "CHUNK_SIZE": 200,
                    "ENABLE_REFLECTION": False,
                    "REDIS_ENABLED": False
                },
                "expected_performance": "minimal"
            },
            {
                "name": "MAXIMAL_SYSTEM",
                "category": "optimization",
                "description": "All supported features enabled (large context)",
                "config_overrides": {
                    "TOP_K_RESULTS": 10,
                    "CHUNK_SIZE": 1500,
                    "ENABLE_REFLECTION": True,
                    "REDIS_ENABLED": True
                },
                "expected_performance": "comprehensive"
            }
        ])
        
        # ===== CATEGORY 9: PERFORMANCE PROFILES =====
        configs.extend([
            {
                "name": "LOW_LATENCY",
                "category": "performance",
                "description": "Sub-second response profile",
                "config_overrides": {
                    "REDIS_ENABLED": True,
                    "TOP_K_RESULTS": 1,
                    "CHUNK_SIZE": 400,
                    "ENABLE_REFLECTION": False
                },
                "expected_performance": "ultra_fast"
            },
            {
                "name": "RESEARCH_GRADE",
                "category": "performance",
                "description": "High-quality research answers",
                "config_overrides": {
                    "TOP_K_RESULTS": 7,
                    "CHUNK_SIZE": 1200,
                    "ENABLE_REFLECTION": True,
                    "SIMILARITY_THRESHOLD": 0.05
                },
                "expected_performance": "research_quality"
            },
            {
                "name": "FAQ_OPTIMIZED",
                "category": "performance",
                "description": "Optimized for FAQ/repeated queries",
                "config_overrides": {
                    "REDIS_ENABLED": True,
                    "CACHE_TTL": 86400,
                    "TOP_K_RESULTS": 2
                },
                "expected_performance": "faq_optimal"
            }
        ])
        
        return configs
    
    def _run_single_ablation(self, config: Dict, test_cases: List[Dict]) -> Dict:
        """Run evaluation for a single configuration"""
        
        # Apply config overrides
        original_values = {}
        for key, value in config['config_overrides'].items():
            if hasattr(settings, key):
                original_values[key] = getattr(settings, key)
                setattr(settings, key, value)
                print(f"   ⚙️  {key} = {value}")
        
        if not config['config_overrides']:
            print("   ⚙️  Using baseline configuration")
        
        print()
        
        # Initialize assistant
        assistant = HybridAssistant()
        initialization_error = None
        
        try:
            assistant.initialize()
            
            # Clear cache if testing cache configurations
            if 'REDIS_ENABLED' in config['config_overrides'] or 'CACHE_TTL' in config['config_overrides']:
                if assistant.cache.enabled:
                    assistant.cache.clear_all()
        except Exception as e:
            initialization_error = str(e)
            print(f"   ⚠️  Initialization failed: {initialization_error}")
            print("   ⚠️  Skipping query evaluation for this configuration")

            # Restore original config before returning
            for key, value in original_values.items():
                setattr(settings, key, value)

            failed_test_results = [
                {
                    "question": test_case.get('question', ''),
                    "error": f"Initialization failed: {initialization_error}",
                    "response_time": 0.0,
                    "success": False,
                    "groundedness": 0.0,
                    "hallucination_risk": 1.0,
                    "answer_relevance": 0.0,
                    "context_precision": 0.0,
                    "num_sources": 0
                }
                for test_case in test_cases
            ]

            aggregate = self._calculate_aggregate_metrics(failed_test_results)

            return {
                "config_name": config['name'],
                "category": config['category'],
                "description": config['description'],
                "config_overrides": config['config_overrides'],
                "expected_performance": config.get('expected_performance', 'unknown'),
                "test_results": failed_test_results,
                "aggregate_metrics": aggregate,
                "cache_stats": {},
                "num_tests": len(failed_test_results),
                "initialization_error": initialization_error
            }
        
        # Run tests
        test_results = []
        response_times = []
        
        for i, test_case in enumerate(test_cases, 1):
            if i <= 2 or i == len(test_cases):
                print(f"   Test {i}/{len(test_cases)}: {test_case['id']}", end=" ")
            elif i == 3:
                print(f"   ... (running tests {i}-{len(test_cases)-1}) ...", end="")
                
            result = self._evaluate_single_query(
                assistant, 
                test_case['question'],
                test_case.get('ground_truth_answer', ''),
                test_case.get('expected_sources', [])
            )
            
            test_results.append(result)
            response_times.append(result.get('response_time', 0))
            
            if i <= 2 or i == len(test_cases):
                print(f" ✓ ({result.get('response_time', 0):.2f}s)")
        
        if len(test_cases) > 3:
            print()
        
        # Restore original config
        for key, value in original_values.items():
            setattr(settings, key, value)
        
        # Calculate metrics
        aggregate = self._calculate_aggregate_metrics(test_results)
        
        # Add performance metrics
        if response_times:
            aggregate['response_time_stats'] = {
                'mean': statistics.mean(response_times),
                'median': statistics.median(response_times),
                'min': min(response_times),
                'max': max(response_times),
                'stdev': statistics.stdev(response_times) if len(response_times) > 1 else 0.0
            }
        
        # Get cache stats if applicable
        cache_stats = {}
        if assistant.cache.enabled:
            cache_stats = assistant.cache.get_stats()
        
        return {
            "config_name": config['name'],
            "category": config['category'],
            "description": config['description'],
            "config_overrides": config['config_overrides'],
            "expected_performance": config.get('expected_performance', 'unknown'),
            "test_results": test_results,
            "aggregate_metrics": aggregate,
            "cache_stats": cache_stats,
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
            
            if ground_truth:
                answer_relevance = self.metrics.answer_similarity(answer, ground_truth)
            else:
                answer_relevance = 0.5
            
            if expected_sources:
                retrieved_ids = [s.get('id', '') if isinstance(s, dict) else str(s) for s in sources]
                context_precision = len(set(expected_sources) & set(retrieved_ids)) / len(expected_sources)
            else:
                context_precision = 0.5
            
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
        """Calculate aggregate metrics"""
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
    
    def _print_config_summary(self, result: Dict):
        """Print summary for a configuration"""
        metrics = result['aggregate_metrics']
        time_stats = metrics.get('response_time_stats', {})
        
        print(f"\n   ✅ Completed: {result['config_name']}")
        if result.get('initialization_error'):
            print(f"   ❌ Initialization Error: {result['initialization_error']}")
        print(f"   Quality Metrics:")
        print(f"      Groundedness:    {metrics.get('avg_groundedness', 0):.3f}")
        print(f"      Relevance:       {metrics.get('avg_answer_relevance', 0):.3f}")
        print(f"      Precision:       {metrics.get('avg_context_precision', 0):.3f}")
        
        if time_stats:
            print(f"   Performance:")
            print(f"      Avg Response:    {time_stats.get('mean', 0):.3f}s")
            print(f"      Median:          {time_stats.get('median', 0):.3f}s")
        
        if result.get('cache_stats', {}).get('enabled'):
            cache = result['cache_stats']
            print(f"   Cache:")
            print(f"      Queries Cached:  {cache.get('cached_queries', 0)}")
    
    def _perform_category_analysis(self):
        """Analyze results by category"""
        print("   Analyzing by category...")
        
        categories = {}
        for result in self.results['ablation_results']:
            cat = result['category']
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(result)
        
        category_summary = {}
        
        for cat, results in categories.items():
            # Find best in category
            best = max(results, key=lambda x: x['aggregate_metrics'].get('avg_groundedness', 0))
            
            # Calculate category averages
            avg_groundedness = statistics.mean([
                r['aggregate_metrics'].get('avg_groundedness', 0) for r in results
            ])
            
            avg_response_time = statistics.mean([
                r['aggregate_metrics'].get('response_time_stats', {}).get('mean', 0) 
                for r in results if r['aggregate_metrics'].get('response_time_stats')
            ]) if any(r['aggregate_metrics'].get('response_time_stats') for r in results) else 0
            
            category_summary[cat] = {
                "num_configs": len(results),
                "best_config": best['config_name'],
                "best_groundedness": best['aggregate_metrics'].get('avg_groundedness', 0),
                "avg_groundedness": avg_groundedness,
                "avg_response_time": avg_response_time
            }
        
        self.results['category_analysis'] = category_summary
        print("   ✓ Category analysis complete")
    
    def _perform_comparative_analysis(self):
        """Compare all configurations to baseline"""
        print("   Performing comparative analysis...")
        
        baseline = None
        for result in self.results['ablation_results']:
            if result['config_name'] == 'BASELINE':
                baseline = result
                break
        
        if not baseline:
            print("   ⚠️  No baseline found")
            return
        
        baseline_metrics = baseline['aggregate_metrics']
        comparisons = []
        
        for result in self.results['ablation_results']:
            if result['config_name'] == 'BASELINE':
                continue
            
            metrics = result['aggregate_metrics']
            
            # Calculate composite score
            quality_score = (
                metrics.get('avg_groundedness', 0) * 0.4 +
                metrics.get('avg_answer_relevance', 0) * 0.4 +
                metrics.get('avg_context_precision', 0) * 0.2
            )
            
            baseline_quality = (
                baseline_metrics.get('avg_groundedness', 0) * 0.4 +
                baseline_metrics.get('avg_answer_relevance', 0) * 0.4 +
                baseline_metrics.get('avg_context_precision', 0) * 0.2
            )
            
            quality_delta = ((quality_score - baseline_quality) / baseline_quality * 100) if baseline_quality > 0 else 0
            
            # Calculate speed delta
            current_time = metrics.get('response_time_stats', {}).get('mean', 0)
            baseline_time = baseline_metrics.get('response_time_stats', {}).get('mean', 0)
            time_delta = ((current_time - baseline_time) / baseline_time * 100) if baseline_time > 0 else 0
            
            comparisons.append({
                "config_name": result['config_name'],
                "category": result['category'],
                "quality_score": quality_score,
                "quality_delta_percent": quality_delta,
                "response_time": current_time,
                "time_delta_percent": time_delta,
                "composite_score": quality_score - (time_delta / 100) * 0.1  # Penalize slowness slightly
            })
        
        comparisons.sort(key=lambda x: x['composite_score'], reverse=True)
        self.results['comparative_analysis'] = {
            "baseline": baseline['config_name'],
            "comparisons": comparisons
        }
        
        print("   ✓ Comparative analysis complete")
    
    def _generate_recommendations(self):
        """Generate recommendations based on results"""
        print("   Generating recommendations...")
        
        comparisons = self.results['comparative_analysis'].get('comparisons', [])
        category_recs = {
            cat: {
                "best_config": analysis['best_config'],
                "best_score": analysis['best_groundedness']
            }
            for cat, analysis in self.results['category_analysis'].items()
        }
        
        if not comparisons:
            # Baseline-only runs have no non-baseline comparisons, so use baseline metrics.
            baseline = next(
                (r for r in self.results['ablation_results'] if r.get('config_name') == 'BASELINE'),
                None
            )

            if baseline:
                metrics = baseline.get('aggregate_metrics', {})
                quality_score = (
                    metrics.get('avg_groundedness', 0) * 0.4 +
                    metrics.get('avg_answer_relevance', 0) * 0.4 +
                    metrics.get('avg_context_precision', 0) * 0.2
                )
                response_time = metrics.get('response_time_stats', {}).get('mean', 0)

                self.results['recommendations'] = {
                    "best_overall": {
                        "config": "BASELINE",
                        "reason": "Only baseline configuration was tested",
                        "quality_score": quality_score,
                        "response_time": response_time
                    },
                    "best_quality": {
                        "config": "BASELINE",
                        "reason": "Only baseline configuration was tested",
                        "quality_score": quality_score,
                        "response_time": response_time
                    },
                    "best_speed": {
                        "config": "BASELINE",
                        "reason": "Only baseline configuration was tested",
                        "quality_score": quality_score,
                        "response_time": response_time
                    },
                    "by_category": category_recs
                }
                print("   ✓ Recommendations generated (baseline-only)")
            else:
                self.results['recommendations'] = {"by_category": category_recs}
                print("   ⚠️  No comparisons or baseline result available")
            return
        
        # Find best configs for different use cases
        best_quality = max(comparisons, key=lambda x: x['quality_score'])
        best_speed = min(comparisons, key=lambda x: x['response_time'])
        best_balanced = max(comparisons, key=lambda x: x['composite_score'])
        
        recommendations = {
            "best_overall": {
                "config": best_balanced['config_name'],
                "reason": "Highest composite score (quality + speed)",
                "quality_score": best_balanced['quality_score'],
                "response_time": best_balanced['response_time']
            },
            "best_quality": {
                "config": best_quality['config_name'],
                "reason": "Highest quality score",
                "quality_score": best_quality['quality_score'],
                "response_time": best_quality['response_time']
            },
            "best_speed": {
                "config": best_speed['config_name'],
                "reason": "Fastest response time",
                "quality_score": best_speed['quality_score'],
                "response_time": best_speed['response_time']
            }
        }
        
        # Category-specific recommendations
        recommendations['by_category'] = category_recs
        
        self.results['recommendations'] = recommendations
        print("   ✓ Recommendations generated")
    
    def _save_results(self):
        """Save comprehensive results"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON
        json_filename = f"comprehensive_ablation_{timestamp}.json"
        json_filepath = Path(__file__).parent / json_filename
        
        with open(json_filepath, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n💾 Results saved to: {json_filename}")
        
        # Save CSV summary
        csv_filename = f"comprehensive_ablation_{timestamp}.csv"
        csv_filepath = Path(__file__).parent / csv_filename
        
        self._export_csv(csv_filepath)
        print(f"💾 CSV summary saved to: {csv_filename}")
    
    def _export_csv(self, filepath: Path):
        """Export results to CSV"""
        import csv
        
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            
            writer.writerow([
                'Config Name', 'Category', 'Groundedness', 'Relevance', 'Precision',
                'Avg Response Time (s)', 'Success Rate', 'Quality Score'
            ])
            
            for result in self.results['ablation_results']:
                metrics = result['aggregate_metrics']
                time_stats = metrics.get('response_time_stats', {})
                
                quality_score = (
                    metrics.get('avg_groundedness', 0) * 0.4 +
                    metrics.get('avg_answer_relevance', 0) * 0.4 +
                    metrics.get('avg_context_precision', 0) * 0.2
                )
                
                writer.writerow([
                    result['config_name'],
                    result['category'],
                    f"{metrics.get('avg_groundedness', 0):.3f}",
                    f"{metrics.get('avg_answer_relevance', 0):.3f}",
                    f"{metrics.get('avg_context_precision', 0):.3f}",
                    f"{time_stats.get('mean', 0):.3f}",
                    f"{metrics.get('success_rate', 0):.3f}",
                    f"{quality_score:.3f}"
                ])
    
    def _print_comprehensive_summary(self):
        """Print comprehensive summary"""
        print("\n" + "=" * 80)
        print("🎯 COMPREHENSIVE ABLATION STUDY SUMMARY")
        print("=" * 80)
        print()
        
        # Category summary
        print("📂 RESULTS BY CATEGORY:")
        print()
        
        for cat, analysis in self.results['category_analysis'].items():
            print(f"   {cat.upper()}:")
            print(f"      Tested: {analysis['num_configs']} configurations")
            print(f"      Best: {analysis['best_config']} ({analysis['best_groundedness']:.3f})")
            print(f"      Category Avg: {analysis['avg_groundedness']:.3f}")
            print()
        
        # Top recommendations
        print("\n🏆 TOP RECOMMENDATIONS:")
        print()
        
        recs = self.results.get('recommendations', {})
        best_overall = recs.get('best_overall')
        best_quality = recs.get('best_quality')
        best_speed = recs.get('best_speed')
        
        print("   🥇 BEST OVERALL:")
        if best_overall:
            print(f"      {best_overall.get('config', 'N/A')}")
            print(f"      {best_overall.get('reason', 'No reason provided')}")
            print(f"      Quality: {best_overall.get('quality_score', 0):.3f}")
            print(f"      Speed: {best_overall.get('response_time', 0):.3f}s")
        else:
            print("      N/A")
            print("      No recommendation available")
        print()
        
        print("   💎 BEST QUALITY:")
        if best_quality:
            print(f"      {best_quality.get('config', 'N/A')}")
            print(f"      Quality: {best_quality.get('quality_score', 0):.3f}")
        else:
            print("      N/A")
            print("      Quality: 0.000")
        print()
        
        print("   ⚡ FASTEST:")
        if best_speed:
            print(f"      {best_speed.get('config', 'N/A')}")
            print(f"      Speed: {best_speed.get('response_time', 0):.3f}s")
        else:
            print("      N/A")
            print("      Speed: 0.000s")
        print()
        
        # Top 5 overall
        print("\n📊 TOP 5 CONFIGURATIONS (Overall):")
        print()
        
        comparisons = self.results['comparative_analysis'].get('comparisons', [])[:5]
        
        for i, comp in enumerate(comparisons, 1):
            print(f"{i}. {comp['config_name']} ({comp['category']})")
            print(f"   Quality: {comp['quality_score']:.3f} ({comp['quality_delta_percent']:+.1f}%)")
            print(f"   Speed: {comp['response_time']:.3f}s ({comp['time_delta_percent']:+.1f}%)")
            print()


def main():
    """Run comprehensive ablation study"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Comprehensive ablation study")
    parser.add_argument('--subset', type=int, help='Number of test cases')
    parser.add_argument('--quick', action='store_true', help='Quick mode (5 tests)')
    parser.add_argument('--categories', nargs='+', 
                       choices=['baseline', 'topk', 'chunks', 
                               'threshold', 'cache', 'features', 'optimization', 'performance'],
                       help='Specific categories to test')
    
    args = parser.parse_args()
    
    subset_size = 5 if args.quick else args.subset
    
    study = ComprehensiveAblationStudy()
    study.run_comprehensive_study(
        test_subset_size=subset_size,
        categories=args.categories
    )


if __name__ == "__main__":
    main()
