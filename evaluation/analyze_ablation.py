"""
Ablation Study Results Analyzer
Visualizes and interprets ablation study results
"""

import json
import sys
from pathlib import Path
from typing import Dict, List
import argparse


class AblationAnalyzer:
    """Analyze and visualize ablation study results"""
    
    def __init__(self, results_file: str):
        self.results_file = results_file
        self.results = self._load_results()
        
    def _load_results(self) -> Dict:
        """Load ablation study results"""
        with open(self.results_file, 'r') as f:
            return json.load(f)
    
    def print_detailed_report(self):
        """Print detailed analysis report"""
        print("=" * 100)
        print("📊 ABLATION STUDY DETAILED ANALYSIS")
        print("=" * 100)
        print()
        
        # Metadata
        metadata = self.results.get('study_metadata', {})
        print(f"Study Date: {metadata.get('timestamp', 'Unknown')}")
        print(f"Description: {metadata.get('description', 'N/A')}")
        print()
        
        # Baseline Configuration
        print("📋 BASELINE CONFIGURATION:")
        baseline_config = metadata.get('baseline_config', {})
        for key, value in baseline_config.items():
            print(f"   {key}: {value}")
        print()
        
        # Results Summary
        ablation_results = self.results.get('ablation_results', [])
        print(f"Total Configurations Tested: {len(ablation_results)}")
        print()
        
        # Component Impact Analysis
        self._analyze_component_impacts()
        
        # Configuration Rankings
        self._print_configuration_rankings()
        
        # Metric Correlations
        self._analyze_metric_correlations()
        
        # Recommendations
        self._print_recommendations()
    
    def _analyze_component_impacts(self):
        """Analyze the impact of individual components"""
        print("=" * 100)
        print("🔬 COMPONENT IMPACT ANALYSIS")
        print("=" * 100)
        print()
        
        comparisons = self.results.get('comparative_analysis', {}).get('comparisons', [])
        
        if not comparisons:
            print("No comparison data available")
            return
        
        # Group by component type
        component_groups = {
            'Top-K': [],
            'Chunk Size': [],
            'Features': []
        }
        
        for comp in comparisons:
            name = comp['config_name']
            
            if 'TOP_K' in name:
                component_groups['Top-K'].append(comp)
            elif 'CHUNK' in name:
                component_groups['Chunk Size'].append(comp)
            else:
                component_groups['Features'].append(comp)
        
        # Print analysis for each component
        for component, configs in component_groups.items():
            if not configs:
                continue
                
            print(f"\n{component}:")
            print("-" * 100)
            
            # Sort by impact
            configs.sort(key=lambda x: x['overall_impact_score'], reverse=True)
            
            for i, config in enumerate(configs[:3], 1):  # Top 3
                impact = config['overall_impact_score']
                symbol = "✅" if impact > 0 else "❌"
                
                print(f"{symbol} {i}. {config['config_name']}: {impact:+.2f}%")
                print(f"   {config['description']}")
                
                # Key metrics
                delta = config['performance_delta']
                groundedness = delta.get('avg_groundedness', {})
                relevance = delta.get('avg_answer_relevance', {})
                
                print(f"   Groundedness: {groundedness.get('current_value', 0):.3f} ({groundedness.get('percent_change', 0):+.1f}%)")
                print(f"   Relevance: {relevance.get('current_value', 0):.3f} ({relevance.get('percent_change', 0):+.1f}%)")
                print()
    
    def _print_configuration_rankings(self):
        """Print ranked configurations"""
        print("\n" + "=" * 100)
        print("🏆 CONFIGURATION RANKINGS")
        print("=" * 100)
        print()
        
        comparisons = self.results.get('comparative_analysis', {}).get('comparisons', [])
        
        if not comparisons:
            print("No ranking data available")
            return
        
        # Sort by overall impact
        comparisons.sort(key=lambda x: x['overall_impact_score'], reverse=True)
        
        print("Rank | Configuration | Impact | Groundedness | Relevance | Context Precision")
        print("-" * 100)
        
        for i, comp in enumerate(comparisons, 1):
            name = comp['config_name']
            impact = comp['overall_impact_score']
            
            delta = comp['performance_delta']
            groundedness = delta.get('avg_groundedness', {}).get('current_value', 0)
            relevance = delta.get('avg_answer_relevance', {}).get('current_value', 0)
            precision = delta.get('avg_context_precision', {}).get('current_value', 0)
            
            print(f"{i:4d} | {name:25s} | {impact:+6.2f}% | {groundedness:12.3f} | {relevance:9.3f} | {precision:17.3f}")
    
    def _analyze_metric_correlations(self):
        """Analyze correlations between metrics"""
        print("\n" + "=" * 100)
        print("📈 METRIC INSIGHTS")
        print("=" * 100)
        print()
        
        ablation_results = self.results.get('ablation_results', [])
        
        if len(ablation_results) < 2:
            print("Insufficient data for correlation analysis")
            return
        
        # Extract metric values
        groundedness_values = []
        relevance_values = []
        precision_values = []
        
        for result in ablation_results:
            metrics = result.get('aggregate_metrics', {})
            groundedness_values.append(metrics.get('avg_groundedness', 0))
            relevance_values.append(metrics.get('avg_answer_relevance', 0))
            precision_values.append(metrics.get('avg_context_precision', 0))
        
        # Find best and worst for each metric
        print("📊 Metric Ranges:")
        print()
        
        print(f"Groundedness:")
        print(f"   Best:  {max(groundedness_values):.3f}")
        print(f"   Worst: {min(groundedness_values):.3f}")
        print(f"   Range: {max(groundedness_values) - min(groundedness_values):.3f}")
        print()
        
        print(f"Answer Relevance:")
        print(f"   Best:  {max(relevance_values):.3f}")
        print(f"   Worst: {min(relevance_values):.3f}")
        print(f"   Range: {max(relevance_values) - min(relevance_values):.3f}")
        print()
        
        print(f"Context Precision:")
        print(f"   Best:  {max(precision_values):.3f}")
        print(f"   Worst: {min(precision_values):.3f}")
        print(f"   Range: {max(precision_values) - min(precision_values):.3f}")
        print()
    
    def _print_recommendations(self):
        """Print actionable recommendations"""
        print("\n" + "=" * 100)
        print("💡 RECOMMENDATIONS")
        print("=" * 100)
        print()
        
        comparisons = self.results.get('comparative_analysis', {}).get('comparisons', [])
        
        if not comparisons:
            print("No recommendations available")
            return
        
        # Find best configuration
        best = max(comparisons, key=lambda x: x['overall_impact_score'])
        worst = min(comparisons, key=lambda x: x['overall_impact_score'])
        
        print("✅ RECOMMENDED CHANGES:")
        print()
        
        if best['overall_impact_score'] > 0:
            print(f"1. Adopt '{best['config_name']}' configuration")
            print(f"   {best['description']}")
            print(f"   Expected improvement: {best['overall_impact_score']:+.2f}%")
            print()
        
        # Find optimal Top-K
        topk_configs = [c for c in comparisons if 'TOP_K' in c['config_name']]
        if topk_configs:
            best_topk = max(topk_configs, key=lambda x: x['overall_impact_score'])
            print(f"2. Optimal Top-K: {best_topk['config_name']}")
            print(f"   {best_topk['description']}")
            print(f"   Impact: {best_topk['overall_impact_score']:+.2f}%")
            print()
        
        print("\n⚠️  AVOID:")
        print()
        print(f"❌ '{worst['config_name']}' configuration")
        print(f"   {worst['description']}")
        print(f"   Performance degradation: {worst['overall_impact_score']:.2f}%")
        print()
    
    def export_csv(self, output_file: str = None):
        """Export results to CSV for further analysis"""
        if output_file is None:
            output_file = self.results_file.replace('.json', '.csv')
        
        import csv
        
        ablation_results = self.results.get('ablation_results', [])
        
        with open(output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                'Configuration',
                'Description',
                'Success Rate',
                'Avg Groundedness',
                'Avg Answer Relevance',
                'Avg Context Precision',
                'Avg Response Time',
                'Num Tests',
                'Num Successful',
                'Num Failed'
            ])
            
            # Data
            for result in ablation_results:
                metrics = result.get('aggregate_metrics', {})
                writer.writerow([
                    result['config_name'],
                    result['description'],
                    metrics.get('success_rate', 0),
                    metrics.get('avg_groundedness', 0),
                    metrics.get('avg_answer_relevance', 0),
                    metrics.get('avg_context_precision', 0),
                    metrics.get('avg_response_time', 0),
                    result.get('num_tests', 0),
                    metrics.get('num_successful', 0),
                    metrics.get('num_failed', 0)
                ])
        
        print(f"\n💾 CSV exported to: {output_file}")
    
    def generate_markdown_report(self, output_file: str = None):
        """Generate markdown report"""
        if output_file is None:
            output_file = self.results_file.replace('.json', '_report.md')
        
        with open(output_file, 'w') as f:
            f.write("# Ablation Study Report\n\n")
            
            # Metadata
            metadata = self.results.get('study_metadata', {})
            f.write(f"**Date:** {metadata.get('timestamp', 'Unknown')}\n\n")
            f.write(f"**Description:** {metadata.get('description', 'N/A')}\n\n")
            
            # Baseline
            f.write("## Baseline Configuration\n\n")
            baseline_config = metadata.get('baseline_config', {})
            for key, value in baseline_config.items():
                f.write(f"- **{key}:** {value}\n")
            f.write("\n")
            
            # Top configurations
            f.write("## Top 5 Configurations\n\n")
            comparisons = self.results.get('comparative_analysis', {}).get('comparisons', [])
            comparisons.sort(key=lambda x: x['overall_impact_score'], reverse=True)
            
            for i, comp in enumerate(comparisons[:5], 1):
                f.write(f"### {i}. {comp['config_name']}\n\n")
                f.write(f"{comp['description']}\n\n")
                f.write(f"**Overall Impact:** {comp['overall_impact_score']:+.2f}%\n\n")
                
                delta = comp['performance_delta']
                groundedness = delta.get('avg_groundedness', {})
                relevance = delta.get('avg_answer_relevance', {})
                
                f.write("| Metric | Value | Change |\n")
                f.write("| ------ | ----- | ------ |\n")
                f.write(f"| Groundedness | {groundedness.get('current_value', 0):.3f} | {groundedness.get('percent_change', 0):+.1f}% |\n")
                f.write(f"| Answer Relevance | {relevance.get('current_value', 0):.3f} | {relevance.get('percent_change', 0):+.1f}% |\n")
                f.write("\n")
            
            # Recommendations
            f.write("## Recommendations\n\n")
            
            best = comparisons[0]
            f.write(f"**Primary Recommendation:** Adopt the `{best['config_name']}` configuration\n\n")
            f.write(f"- {best['description']}\n")
            f.write(f"- Expected improvement: {best['overall_impact_score']:+.2f}%\n\n")
        
        print(f"\n📄 Markdown report generated: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Analyze ablation study results")
    parser.add_argument('results_file', help='Path to ablation study results JSON file')
    parser.add_argument('--csv', action='store_true', help='Export results to CSV')
    parser.add_argument('--markdown', action='store_true', help='Generate markdown report')
    
    args = parser.parse_args()
    
    if not Path(args.results_file).exists():
        print(f"Error: File not found: {args.results_file}")
        sys.exit(1)
    
    analyzer = AblationAnalyzer(args.results_file)
    analyzer.print_detailed_report()
    
    if args.csv:
        analyzer.export_csv()
    
    if args.markdown:
        analyzer.generate_markdown_report()


if __name__ == "__main__":
    main()
