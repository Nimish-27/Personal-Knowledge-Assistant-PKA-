"""
Cache Performance Ablation Study
Evaluates the impact of Redis caching on response time and system performance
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


class CacheAblationStudy:
    """
    Cache Performance Ablation Study
    
    Tests the impact of:
    1. Cache Enabled vs Disabled
    2. Different TTL values
    3. Cache hit vs miss performance
    4. Query normalization (case sensitivity, whitespace)
    5. Cache size and memory usage
    6. Different query patterns (repeated, unique, mixed)
    """
    
    def __init__(self):
        self.metrics = RAGMetrics()
        self.baseline_config = self._get_baseline_config()
        self.results = {
            "study_metadata": {
                "timestamp": datetime.now().isoformat(),
                "description": "Redis Cache Performance Ablation Study",
                "baseline_config": self.baseline_config
            },
            "ablation_results": [],
            "cache_performance_analysis": {},
            "comparative_analysis": {}
        }
        
    def _get_baseline_config(self) -> Dict[str, Any]:
        """Get current baseline configuration"""
        return {
            "llm_provider": settings.LLM_PROVIDER,
            "redis_enabled": settings.REDIS_ENABLED,
            "redis_host": settings.REDIS_HOST,
            "redis_port": settings.REDIS_PORT,
            "cache_ttl": settings.CACHE_TTL,
            "top_k_results": settings.TOP_K_RESULTS
        }
    
    def load_test_dataset(self, dataset_path: str = None) -> Dict:
        """Load cache test dataset"""
        if dataset_path is None:
            dataset_path = Path(__file__).parent / "test_dataset_cache.json"
        
        with open(dataset_path, 'r') as f:
            return json.load(f)
    
    def run_full_cache_ablation_study(self, test_subset_size: int = None) -> Dict:
        """
        Run complete cache ablation study
        
        Args:
            test_subset_size: Number of test cases to use (None = all)
        """
        print("=" * 80)
        print("🚀 CACHE PERFORMANCE ABLATION STUDY")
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
        
        # Define ablation configurations
        ablation_configs = self._generate_cache_configs()
        
        print(f"🧪 Testing {len(ablation_configs)} cache configurations:")
        print()
        
        # Run evaluation for each configuration
        for i, config in enumerate(ablation_configs, 1):
            print(f"\n{'=' * 80}")
            print(f"Configuration {i}/{len(ablation_configs)}: {config['name']}")
            print(f"{'=' * 80}")
            print(f"Description: {config['description']}")
            print()
            
            result = self._run_single_cache_ablation(config, test_cases)
            self.results['ablation_results'].append(result)
            
            print(f"\n✅ Completed {config['name']}")
            
            # Show cache-specific metrics
            cache_metrics = result.get('cache_metrics', {})
            print(f"   Cache Performance:")
            print(f"   - Cache Hit Rate: {cache_metrics.get('cache_hit_rate', 0)*100:.1f}%")
            print(f"   - Avg Response Time (All): {cache_metrics.get('avg_response_time_all', 0):.3f}s")
            print(f"   - Avg Response Time (Cache Hit): {cache_metrics.get('avg_response_time_cache_hit', 0):.3f}s")
            print(f"   - Avg Response Time (Cache Miss): {cache_metrics.get('avg_response_time_cache_miss', 0):.3f}s")
            
            if cache_metrics.get('speedup_factor', 0) > 1:
                print(f"   - Speedup Factor: {cache_metrics.get('speedup_factor', 0):.1f}x faster (cache hits)")
            print()
        
        # Perform analyses
        print("\n" + "=" * 80)
        print("📈 CACHE PERFORMANCE ANALYSIS")
        print("=" * 80)
        print()
        
        self._perform_cache_analysis()
        self._perform_comparative_analysis()
        
        # Save results
        self._save_results()
        
        # Print summary
        self._print_cache_summary()
        
        return self.results
    
    def _generate_cache_configs(self) -> List[Dict[str, Any]]:
        """Generate cache ablation configurations"""
        configs = []
        
        # 1. BASELINE: Cache Enabled (Default TTL)
        configs.append({
            "name": "CACHE_ENABLED_DEFAULT",
            "description": "Cache enabled with default TTL (3600s / 1 hour)",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 3600
            },
            "test_pattern": "double_query"  # Run each query twice
        })
        
        # 2. ABLATION: Cache Disabled
        configs.append({
            "name": "CACHE_DISABLED",
            "description": "Cache completely disabled - baseline performance",
            "config_overrides": {
                "REDIS_ENABLED": False
            },
            "test_pattern": "single_query"
        })
        
        # 3. ABLATION: Short TTL (5 minutes)
        configs.append({
            "name": "CACHE_TTL_300",
            "description": "Cache enabled with short TTL (300s / 5 minutes)",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 300
            },
            "test_pattern": "double_query"
        })
        
        # 4. ABLATION: Long TTL (24 hours)
        configs.append({
            "name": "CACHE_TTL_86400",
            "description": "Cache enabled with long TTL (86400s / 24 hours)",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 86400
            },
            "test_pattern": "double_query"
        })
        
        # 5. ABLATION: Very Short TTL (1 minute) - stress test
        configs.append({
            "name": "CACHE_TTL_60",
            "description": "Cache enabled with very short TTL (60s / 1 minute)",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 60
            },
            "test_pattern": "double_query"
        })
        
        # 6. TEST: Repeated Queries (simulate high cache hit rate)
        configs.append({
            "name": "REPEATED_QUERIES",
            "description": "Multiple repetitions of same queries (simulates FAQ scenario)",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 3600
            },
            "test_pattern": "triple_query"  # Run each query 3 times
        })
        
        # 7. TEST: Case Normalization
        configs.append({
            "name": "CASE_NORMALIZATION_TEST",
            "description": "Test cache hit for case-insensitive queries",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 3600
            },
            "test_pattern": "case_variations"  # Test with different cases
        })
        
        # 8. TEST: Warm Cache vs Cold Start
        configs.append({
            "name": "WARM_CACHE_PERFORMANCE",
            "description": "Performance with pre-warmed cache",
            "config_overrides": {
                "REDIS_ENABLED": True,
                "CACHE_TTL": 3600
            },
            "test_pattern": "warm_cache"  # Pre-populate cache before testing
        })
        
        return configs
    
    def _run_single_cache_ablation(self, config: Dict, test_cases: List[Dict]) -> Dict:
        """Run evaluation for a single cache configuration"""
        
        # Apply config overrides
        original_values = {}
        for key, value in config['config_overrides'].items():
            if hasattr(settings, key):
                original_values[key] = getattr(settings, key)
                setattr(settings, key, value)
                print(f"   ⚙️  {key} = {value}")
        
        print()
        
        # Initialize assistant with this configuration
        assistant = HybridAssistant()
        
        try:
            assistant.initialize()
        except Exception as e:
            print(f"   ⚠️  Warning during initialization: {e}")
        
        # Clear cache before testing
        if assistant.cache.enabled:
            assistant.cache.clear_all()
            print("   🧹 Cache cleared before testing")
        
        # Determine test pattern
        test_pattern = config.get('test_pattern', 'single_query')
        
        # Run tests based on pattern
        if test_pattern == "warm_cache":
            test_results = self._run_warm_cache_test(assistant, test_cases)
        elif test_pattern == "case_variations":
            test_results = self._run_case_variation_test(assistant, test_cases)
        elif test_pattern == "triple_query":
            test_results = self._run_repeated_queries(assistant, test_cases, repetitions=3)
        elif test_pattern == "double_query":
            test_results = self._run_repeated_queries(assistant, test_cases, repetitions=2)
        else:  # single_query
            test_results = self._run_single_queries(assistant, test_cases)
        
        print()
        
        # Restore original config
        for key, value in original_values.items():
            setattr(settings, key, value)
        
        # Calculate cache-specific metrics
        cache_metrics = self._calculate_cache_metrics(test_results, assistant)
        
        # Get cache stats
        cache_stats = assistant.cache.get_stats() if assistant.cache.enabled else {}
        
        return {
            "config_name": config['name'],
            "description": config['description'],
            "config_overrides": config['config_overrides'],
            "test_pattern": test_pattern,
            "test_results": test_results,
            "cache_metrics": cache_metrics,
            "cache_stats": cache_stats,
            "num_tests": len(test_results)
        }
    
    def _run_single_queries(self, assistant: HybridAssistant, test_cases: List[Dict]) -> List[Dict]:
        """Run each query once"""
        results = []
        
        print(f"   Running {len(test_cases)} queries (single pass)...")
        
        for i, test_case in enumerate(test_cases, 1):
            if i % 5 == 0 or i == len(test_cases):
                print(f"   Progress: {i}/{len(test_cases)}", end="\r")
            
            result = self._execute_query(assistant, test_case['question'])
            result['query_id'] = test_case['id']
            result['category'] = test_case.get('category', 'unknown')
            result['repetition'] = 1
            results.append(result)
        
        return results
    
    def _run_repeated_queries(
        self, 
        assistant: HybridAssistant, 
        test_cases: List[Dict],
        repetitions: int = 2
    ) -> List[Dict]:
        """Run each query multiple times to test cache hits"""
        results = []
        
        print(f"   Running {len(test_cases)} queries × {repetitions} repetitions...")
        
        for i, test_case in enumerate(test_cases, 1):
            question = test_case['question']
            
            for rep in range(repetitions):
                if rep == 0:
                    print(f"   Test {i}/{len(test_cases)}: {test_case['id']} (rep {rep+1}/{repetitions})", end=" ")
                
                result = self._execute_query(assistant, question)
                result['query_id'] = test_case['id']
                result['category'] = test_case.get('category', 'unknown')
                result['repetition'] = rep + 1
                result['expected_cache_hit'] = (rep > 0)  # First query is miss, rest are hits
                results.append(result)
                
                if rep == 0:
                    print(f"✓")
        
        return results
    
    def _run_warm_cache_test(self, assistant: HybridAssistant, test_cases: List[Dict]) -> List[Dict]:
        """Pre-warm cache, then test performance"""
        results = []
        
        print(f"   Warming cache with {len(test_cases)} queries...")
        
        # Warm up cache
        for test_case in test_cases[:10]:  # Warm with first 10 queries
            assistant.ask(test_case['question'])
        
        print(f"   ✓ Cache warmed")
        print(f"   Testing performance with warm cache...")
        
        # Now test with warmed cache
        for i, test_case in enumerate(test_cases[:10], 1):
            result = self._execute_query(assistant, test_case['question'])
            result['query_id'] = test_case['id']
            result['category'] = test_case.get('category', 'unknown')
            result['repetition'] = 2  # Second query (cache should be warm)
            result['expected_cache_hit'] = True
            results.append(result)
            
            if i % 5 == 0:
                print(f"   Progress: {i}/10", end="\r")
        
        return results
    
    def _run_case_variation_test(self, assistant: HybridAssistant, test_cases: List[Dict]) -> List[Dict]:
        """Test cache normalization with case variations"""
        results = []
        
        print(f"   Testing case normalization with variations...")
        
        # Select test cases that have case variations
        case_test_cases = [tc for tc in test_cases if tc.get('test_type') in ['case_variation', 'whitespace_variation', 'repeated_query']]
        
        if not case_test_cases:
            case_test_cases = test_cases[:5]  # Fallback to first 5
        
        for i, test_case in enumerate(case_test_cases[:5], 1):
            question = test_case['question']
            
            # Test original
            result1 = self._execute_query(assistant, question)
            result1['query_id'] = f"{test_case['id']}_original"
            result1['variation_type'] = 'original'
            result1['repetition'] = 1
            results.append(result1)
            
            # Test uppercase
            result2 = self._execute_query(assistant, question.upper())
            result2['query_id'] = f"{test_case['id']}_upper"
            result2['variation_type'] = 'uppercase'
            result2['repetition'] = 2
            result2['expected_cache_hit'] = True
            results.append(result2)
            
            # Test lowercase
            result3 = self._execute_query(assistant, question.lower())
            result3['query_id'] = f"{test_case['id']}_lower"
            result3['variation_type'] = 'lowercase'
            result3['repetition'] = 3
            result3['expected_cache_hit'] = True
            results.append(result3)
            
            # Test with extra whitespace
            result4 = self._execute_query(assistant, f"  {question}  ")
            result4['query_id'] = f"{test_case['id']}_whitespace"
            result4['variation_type'] = 'whitespace'
            result4['repetition'] = 4
            result4['expected_cache_hit'] = True
            results.append(result4)
            
            print(f"   Test {i}/5: {test_case['id']} (4 variations) ✓")
        
        return results
    
    def _execute_query(self, assistant: HybridAssistant, question: str) -> Dict:
        """Execute a single query and measure performance"""
        start_time = time.time()
        
        try:
            # Check if this will be a cache hit (before query)
            was_cache_hit = False
            if assistant.cache.enabled:
                cached = assistant.cache.get(question)
                was_cache_hit = (cached is not None)
            
            # Execute query
            response = assistant.ask(question)
            response_time = time.time() - start_time
            
            return {
                "question": question,
                "answer": response.get('answer', ''),
                "source_type": response.get('source_type', ''),
                "num_sources": len(response.get('sources', [])),
                "response_time": response_time,
                "cache_hit": was_cache_hit,
                "success": True
            }
            
        except Exception as e:
            return {
                "question": question,
                "error": str(e),
                "response_time": time.time() - start_time,
                "cache_hit": False,
                "success": False
            }
    
    def _calculate_cache_metrics(self, test_results: List[Dict], assistant: HybridAssistant) -> Dict:
        """Calculate cache-specific metrics"""
        if not test_results:
            return {}
        
        successful_tests = [r for r in test_results if r.get('success', False)]
        
        if not successful_tests:
            return {
                "cache_hit_rate": 0.0,
                "avg_response_time_all": 0.0,
                "avg_response_time_cache_hit": 0.0,
                "avg_response_time_cache_miss": 0.0,
                "speedup_factor": 0.0
            }
        
        # Separate cache hits and misses
        cache_hits = [r for r in successful_tests if r.get('cache_hit', False)]
        cache_misses = [r for r in successful_tests if not r.get('cache_hit', False)]
        
        # Calculate metrics
        cache_hit_rate = len(cache_hits) / len(successful_tests) if successful_tests else 0.0
        
        all_response_times = [r['response_time'] for r in successful_tests]
        avg_response_time_all = statistics.mean(all_response_times) if all_response_times else 0.0
        
        hit_times = [r['response_time'] for r in cache_hits]
        avg_response_time_cache_hit = statistics.mean(hit_times) if hit_times else 0.0
        
        miss_times = [r['response_time'] for r in cache_misses]
        avg_response_time_cache_miss = statistics.mean(miss_times) if miss_times else 0.0
        
        # Calculate speedup factor (how much faster cache hits are)
        speedup_factor = 0.0
        if avg_response_time_cache_hit > 0 and avg_response_time_cache_miss > 0:
            speedup_factor = avg_response_time_cache_miss / avg_response_time_cache_hit
        
        return {
            "cache_hit_rate": cache_hit_rate,
            "num_cache_hits": len(cache_hits),
            "num_cache_misses": len(cache_misses),
            "avg_response_time_all": avg_response_time_all,
            "avg_response_time_cache_hit": avg_response_time_cache_hit,
            "avg_response_time_cache_miss": avg_response_time_cache_miss,
            "median_response_time_all": statistics.median(all_response_times) if all_response_times else 0.0,
            "min_response_time": min(all_response_times) if all_response_times else 0.0,
            "max_response_time": max(all_response_times) if all_response_times else 0.0,
            "speedup_factor": speedup_factor,
            "time_saved_per_hit": avg_response_time_cache_miss - avg_response_time_cache_hit if miss_times and hit_times else 0.0
        }
    
    def _perform_cache_analysis(self):
        """Analyze overall cache performance"""
        
        # Find enabled vs disabled configurations
        enabled_configs = []
        disabled_configs = []
        
        for result in self.results['ablation_results']:
            if result['config_overrides'].get('REDIS_ENABLED', False):
                enabled_configs.append(result)
            else:
                disabled_configs.append(result)
        
        analysis = {
            "cache_enabled_count": len(enabled_configs),
            "cache_disabled_count": len(disabled_configs)
        }
        
        if enabled_configs:
            # Calculate average cache performance across all enabled configs
            total_hit_rate = sum(r['cache_metrics'].get('cache_hit_rate', 0) for r in enabled_configs)
            avg_hit_rate = total_hit_rate / len(enabled_configs)
            
            total_speedup = sum(r['cache_metrics'].get('speedup_factor', 0) for r in enabled_configs)
            avg_speedup = total_speedup / len(enabled_configs)
            
            analysis['avg_cache_hit_rate'] = avg_hit_rate
            analysis['avg_speedup_factor'] = avg_speedup
            
            # Find best cache configuration
            best_config = max(enabled_configs, key=lambda x: x['cache_metrics'].get('speedup_factor', 0))
            analysis['best_cache_config'] = {
                "name": best_config['config_name'],
                "speedup_factor": best_config['cache_metrics'].get('speedup_factor', 0),
                "hit_rate": best_config['cache_metrics'].get('cache_hit_rate', 0)
            }
        
        self.results['cache_performance_analysis'] = analysis
    
    def _perform_comparative_analysis(self):
        """Compare cache enabled vs disabled"""
        
        # Find cache enabled and disabled results
        enabled = None
        disabled = None
        
        for result in self.results['ablation_results']:
            if result['config_name'] == 'CACHE_ENABLED_DEFAULT':
                enabled = result
            elif result['config_name'] == 'CACHE_DISABLED':
                disabled = result
        
        if not enabled or not disabled:
            return
        
        enabled_metrics = enabled['cache_metrics']
        disabled_avg_time = statistics.mean([r['response_time'] for r in disabled['test_results'] if r.get('success', False)])
        
        comparison = {
            "cache_enabled_avg_time": enabled_metrics.get('avg_response_time_all', 0),
            "cache_disabled_avg_time": disabled_avg_time,
            "overall_speedup": disabled_avg_time / enabled_metrics.get('avg_response_time_all', 1) if enabled_metrics.get('avg_response_time_all', 0) > 0 else 1.0,
            "cache_hit_speedup": enabled_metrics.get('speedup_factor', 0),
            "cache_hit_rate": enabled_metrics.get('cache_hit_rate', 0),
            "time_saved_per_query_avg": disabled_avg_time - enabled_metrics.get('avg_response_time_all', 0)
        }
        
        self.results['comparative_analysis'] = comparison
    
    def _save_results(self):
        """Save results with CSV export"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON
        json_filename = f"cache_ablation_{timestamp}.json"
        json_filepath = Path(__file__).parent / json_filename
        
        with open(json_filepath, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n💾 Results saved to: {json_filename}")
        
        # Save CSV summary
        csv_filename = f"cache_ablation_{timestamp}.csv"
        csv_filepath = Path(__file__).parent / csv_filename
        
        self._export_csv_summary(csv_filepath)
        print(f"💾 CSV summary saved to: {csv_filename}")
    
    def _export_csv_summary(self, filepath: Path):
        """Export summary to CSV"""
        import csv
        
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                'Config Name', 'Description', 'Test Pattern',
                'Cache Hit Rate', 'Num Hits', 'Num Misses',
                'Avg Response Time (All)', 'Avg Response Time (Hit)', 'Avg Response Time (Miss)',
                'Speedup Factor', 'Time Saved Per Hit'
            ])
            
            # Data rows
            for result in self.results['ablation_results']:
                metrics = result['cache_metrics']
                writer.writerow([
                    result['config_name'],
                    result['description'],
                    result['test_pattern'],
                    f"{metrics.get('cache_hit_rate', 0):.3f}",
                    metrics.get('num_cache_hits', 0),
                    metrics.get('num_cache_misses', 0),
                    f"{metrics.get('avg_response_time_all', 0):.4f}",
                    f"{metrics.get('avg_response_time_cache_hit', 0):.4f}",
                    f"{metrics.get('avg_response_time_cache_miss', 0):.4f}",
                    f"{metrics.get('speedup_factor', 0):.2f}",
                    f"{metrics.get('time_saved_per_hit', 0):.4f}"
                ])
    
    def _print_cache_summary(self):
        """Print comprehensive cache performance summary"""
        print("\n" + "=" * 80)
        print("🎯 CACHE ABLATION STUDY SUMMARY")
        print("=" * 80)
        print()
        
        comparison = self.results.get('comparative_analysis', {})
        
        if comparison:
            print("📊 CACHE ENABLED vs DISABLED:")
            print()
            print(f"   Without Cache: {comparison.get('cache_disabled_avg_time', 0):.3f}s avg response time")
            print(f"   With Cache:    {comparison.get('cache_enabled_avg_time', 0):.3f}s avg response time")
            print(f"   Overall Speedup: {comparison.get('overall_speedup', 0):.1f}x faster")
            print(f"   Cache Hit Rate: {comparison.get('cache_hit_rate', 0)*100:.1f}%")
            print(f"   Time Saved per Query: {comparison.get('time_saved_per_query_avg', 0):.3f}s")
            print()
        
        cache_analysis = self.results.get('cache_performance_analysis', {})
        
        if cache_analysis.get('best_cache_config'):
            best = cache_analysis['best_cache_config']
            print("🏆 OPTIMAL CACHE CONFIGURATION:")
            print()
            print(f"   Configuration: {best['name']}")
            print(f"   Speedup Factor: {best['speedup_factor']:.1f}x")
            print(f"   Hit Rate: {best['hit_rate']*100:.1f}%")
            print()
        
        # Show all configurations ranked by speedup
        print("📈 ALL CONFIGURATIONS (by speedup factor):")
        print()
        
        ranked = sorted(
            self.results['ablation_results'],
            key=lambda x: x['cache_metrics'].get('speedup_factor', 0),
            reverse=True
        )
        
        for i, result in enumerate(ranked[:5], 1):
            metrics = result['cache_metrics']
            print(f"{i}. {result['config_name']}")
            print(f"   Hit Rate: {metrics.get('cache_hit_rate', 0)*100:.1f}%")
            print(f"   Speedup: {metrics.get('speedup_factor', 0):.1f}x")
            print(f"   Avg Time (Hit): {metrics.get('avg_response_time_cache_hit', 0):.3f}s")
            print(f"   Avg Time (Miss): {metrics.get('avg_response_time_cache_miss', 0):.3f}s")
            print()
        
        print("\n💡 KEY INSIGHTS:")
        print()
        
        if comparison:
            speedup = comparison.get('overall_speedup', 1)
            if speedup > 2:
                print(f"✅ Cache provides significant performance improvement ({speedup:.1f}x faster)")
            elif speedup > 1.5:
                print(f"✅ Cache provides moderate performance improvement ({speedup:.1f}x faster)")
            else:
                print(f"⚠️  Cache provides minimal improvement - consider workload characteristics")
        
        if cache_analysis.get('avg_cache_hit_rate', 0) > 0.5:
            print(f"✅ Good cache hit rate ({cache_analysis.get('avg_cache_hit_rate', 0)*100:.0f}%) - queries are repetitive")
        else:
            print(f"⚠️  Low cache hit rate - workload has many unique queries")
        
        print()


def main():
    """Run cache ablation study"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run Redis cache ablation study")
    parser.add_argument(
        '--subset', 
        type=int, 
        default=None,
        help='Number of test cases to use (default: all)'
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Quick mode: use 10 test cases'
    )
    
    args = parser.parse_args()
    
    subset_size = 10 if args.quick else args.subset
    
    study = CacheAblationStudy()
    study.run_full_cache_ablation_study(test_subset_size=subset_size)


if __name__ == "__main__":
    main()
