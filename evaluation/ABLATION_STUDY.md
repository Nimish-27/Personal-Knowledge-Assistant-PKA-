# Ablation Study

## Overview

An **ablation study** systematically evaluates the contribution of individual components to a system's overall performance. This implementation provides a comprehensive framework for understanding which features of the Personal Knowledge Assistant are most critical for its effectiveness.

## What is Ablation Study?

In machine learning and system design, an ablation study involves:
1. Starting with a complete system (baseline)
2. Systematically removing or modifying one component at a time
3. Measuring the performance impact
4. Identifying which components are most important

## Components Under Study

This ablation study evaluates:

### 1. **Cosine Similarity Retrieval**
- Uses dense embeddings ranked by cosine similarity
- The retrieval algorithm is fixed; this study varies result count and threshold

### 2. **Top-K Retrieval**
- Number of documents retrieved per query
- Options: 1, 3, 5, 10

### 3. **Chunk Size**
- Document chunking strategy
- Sizes: 250, 500, 750, 1000 tokens

### 4. **Self-Reflection**
- Feature that improves answer quality through iteration
- On/Off comparison

## Installation

No additional installation required beyond the main PKA dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Running the Complete Ablation Study

```bash
# Full study (all test cases, all configurations)
python evaluation/run_ablation_study.py

# Quick test (5 test cases only)
python evaluation/run_ablation_study.py --quick

# Custom subset
python evaluation/run_ablation_study.py --subset 10
```

### Analyzing Results

```bash
# View detailed analysis
python evaluation/analyze_ablation.py evaluation/ablation_study_YYYYMMDD_HHMMSS.json

# Export to CSV
python evaluation/analyze_ablation.py evaluation/ablation_study_YYYYMMDD_HHMMSS.json --csv

# Generate markdown report
python evaluation/analyze_ablation.py evaluation/ablation_study_YYYYMMDD_HHMMSS.json --markdown
```

## Study Configuration

The ablation study tests these configurations:

| Configuration | Description |
|--------------|-------------|
| **BASELINE** | Current optimal configuration |
| **TOP_K_1 to TOP_K_10** | Different retrieval counts |
| **CHUNK_250 to CHUNK_1000** | Various chunk sizes |
| **NO_REFLECTION** | Disable self-reflection |
| **WITH_REFLECTION** | Enable self-reflection |
| **MINIMAL** | Minimal feature set |

## Evaluation Metrics

Each configuration is evaluated using:

### Primary Metrics
- **Groundedness** (0-1): How well the answer is supported by retrieved documents
- **Answer Relevance** (0-1): Semantic similarity with ground truth
- **Context Precision** (0-1): Were the right documents retrieved?

### Secondary Metrics
- **Hallucination Risk** (0-1): Risk of unsupported claims
- **Response Time** (seconds): Query processing speed
- **Success Rate** (%): Queries successfully processed

## Output Files

The study generates:

1. **JSON Results**: `ablation_study_YYYYMMDD_HHMMSS.json`
   - Complete raw data
   - All metrics for all configurations
   - Comparative analysis

2. **CSV Export**: `a
blation_study_YYYYMMDD_HHMMSS.csv`
   - Tabular format for spreadsheet analysis
   - Easy to import into Excel, R, Python

3. **Markdown Report**: `ablation_study_YYYYMMDD_HHMMSS_report.md`
   - Human-readable summary
   - Top configurations
   - Recommendations

## Example Output

```
🔬 ABLATION STUDY: Personal Knowledge Assistant
================================================================================

📊 Using all 15 test cases

🧪 Testing 12 configurations:

================================================================================
Configuration 1/20: BASELINE
================================================================================
Description: Current optimal configuration with all features enabled

   ⚙️  Using baseline configuration
   
   Test 1/15: factual_001 ✓
   Test 2/15: factual_002 ✓
   Test 3/15: factual_003 ✓
   ...

✅ Completed BASELINE
   Average Scores:
   - Answer Relevance: 0.823
   - Groundedness: 0.891
   - Context Precision: 0.756
```

## Interpreting Results

### Impact Score
The **overall impact score** is calculated as:
```
Impact = (
    Groundedness_change × 40% +
    Relevance_change × 40% +
    Precision_change × 20%
)
```

### Reading the Analysis

**Positive impact** (+X%): Configuration improves performance
**Negative impact** (-X%): Configuration degrades performance

### Example Interpretation

```
✅ Most beneficial change: TOP_K_3
   Impact: +3.45%
   
❌ Most detrimental change: CHUNK_250
   Impact: -8.72%
```

This example shows how configuration comparisons identify useful top-K and
chunk-size settings while keeping retrieval cosine-based.

## Best Practices

### Running Your Study

1. **Start Small**: Use `--quick` flag for initial testing
2. **Full Evaluation**: Run complete study for final analysis
3. **Multiple Runs**: Consider running 2-3 times for statistical confidence

### Modifying the Study

To add your own ablation configurations:

```python
# In run_ablation_study.py, add to _generate_ablation_configs():

configs.append({
    "name": "MY_CONFIG",
    "description": "My custom configuration",
    "config_overrides": {
        "SOME_PARAMETER": value
    }
})
```

### Custom Test Dataset

Create your own test cases in `evaluation/test_dataset.json`:

```json
{
  "test_cases": [
    {
      "id": "custom_001",
      "type": "factual",
      "question": "What is X?",
      "ground_truth_answer": "X is...",
      "expected_sources": ["doc1", "doc2"]
    }
  ]
}
```

## Expected Runtime

- **Quick mode** (5 tests, 20 configs): ~10-15 minutes
- **Full study** (15 tests, 20 configs): ~30-45 minutes
- **Custom subset**: Scales linearly with test count

*Time varies based on LLM provider speed and document collection size*

## Troubleshooting

### Issue: "No test dataset found"
**Solution**: Ensure `evaluation/test_dataset.json` exists

### Issue: Configuration initialization fails
**Solution**: Check `.env` file has required API keys

### Issue: Out of memory
**Solution**: 
- Use `--quick` flag
- Reduce number of test cases
- Close other applications

### Issue: Inconsistent results
**Solution**:
- Run multiple times and average
- Check for deterministic settings (temperature=0)
- Ensure knowledge base hasn't changed

## Research Applications

This ablation study can support:
- **System optimization**: Find optimal configuration
- **Feature prioritization**: Guide development efforts
- **Performance debugging**: Identify problematic components
- **Academic research**: Publish findings with empirical evidence

## Citation

If you use this ablation study framework in research:

```bibtex
@software{pka_ablation_study,
  title={Personal Knowledge Assistant Ablation Study},
  author={Your Name},
  year={2026},
  url={https://github.com/yourusername/Personal-Knowledge-Assistant}
}
```

## Contributing

Contributions welcome! Consider adding:
- New ablation dimensions (e.g., reranking strategies)
- Additional metrics (e.g., latency percentiles)
- Visualization tools (plots, charts)
- Statistical significance tests

## Support

For questions or issues:
1. Check existing evaluation reports
2. Review metric definitions in `evaluation/metrics.py`
3. Open an issue with your results JSON attached

## References

- **Ablation Studies**: [Understanding Component Importance](https://arxiv.org/abs/1808.03305)
- **RAG Evaluation**: [RAGAS Framework](https://arxiv.org/abs/2309.15217)
- **Hybrid Retrieval**: [Dense-Sparse Fusion](https://arxiv.org/abs/2101.00408)

---

**Happy Evaluating! 🔬**
