# Comprehensive Ablation Study

## Overview

This ablation study tests **35 configurations** across 8 categories while keeping retrieval fixed to cosine similarity.

## 🆕 What's New?

Compared to the original ablation study, this version adds:

### More Test Configurations
- **8 categories**
- **35 configurations**
- Multiple top-K and similarity-threshold settings

### New Categories Tested
1. ✅ **Baseline** - Reference configuration
2. ✅ **Top-K Retrieval** - 1, 2, 3, 4, 5, 7, 10, 15 documents
3. ✅ **Chunk Sizes** - 200, 400, 600, 800, 1000, 1200, 1500 tokens
4. ✅ **Similarity Thresholds** - 0.0, 0.05, 0.1, 0.15, 0.2, 0.3
5. ✅ **Cache Configurations** - Disabled, short TTL, long TTL
6. ✅ **Feature Toggles** - Reflection on/off
7. ✅ **Combined Optimizations** - Speed, quality, balanced profiles
8. ✅ **Performance Profiles** - Low-latency, research-grade, FAQ-optimized

### Enhanced Metrics
- ✅ **Response time statistics** (mean, median, min, max, stdev)
- ✅ **Cache performance** (if Redis enabled)
- ✅ **Composite scoring** (quality + speed)
- ✅ **Category-wise analysis**
- ✅ **Use-case recommendations**

### Better Analysis
- ✅ **Category grouping** - Results organized by type
- ✅ **Comparative analysis** - All configs vs baseline
- ✅ **Recommendations** - Best for quality, speed, balanced
- ✅ **CSV export** - Easy to analyze in Excel

## 📊 Categories Tested

### 1. Baseline
Default application configuration using cosine similarity.

### 2. Top-K Retrieval (8 configs)
How many documents to retrieve: 1, 2, 3, 4, 5, 7, 10, 15

### 3. Chunk Sizes (7 configs)
Token counts: 200, 400, 600, 800, 1000, 1200, 1500

### 4. Similarity Thresholds (6 configs)
Minimum similarity: 0.0, 0.05, 0.1, 0.15, 0.2, 0.3

### 5. Cache Configurations (3 configs)
- No cache (baseline latency)
- Short TTL (5 min) - frequent changes
- Long TTL (24 hr) - stable data

### 6. Feature Toggles (2 configs)
- Reflection on/off

### 7. Combined Optimizations (5 configs)
- **Speed Optimized**: Cache + top-1 + no reflection
- **Quality Optimized**: Reflection + top-5 + large chunks
- **Balanced**: Best of both worlds

### 8. Performance Profiles (3 configs)
- **Low Latency**: Sub-second responses
- **Research Grade**: High-quality answers
- **FAQ Optimized**: Repeated queries

## 🚀 Running the Study

### Quick Test (5 test cases, ~10-15 minutes)

**Windows:**
```bash
.\evaluation\run_quick_comprehensive.bat
```

**Linux/Mac:**
```bash
chmod +x evaluation/run_quick_comprehensive.sh
./evaluation/run_quick_comprehensive.sh
```

**Python:**
```bash
python evaluation/run_comprehensive_ablation.py --quick
```

### Full Study (All test cases, ~30-60 minutes)

```bash
python evaluation/run_comprehensive_ablation.py
```

### Test Specific Categories

```bash
# Test top-K and similarity thresholds
python evaluation/run_comprehensive_ablation.py --categories topk threshold

# Test cache and performance
python evaluation/run_comprehensive_ablation.py --categories cache performance

# Test multiple categories
python evaluation/run_comprehensive_ablation.py --categories topk chunks
```

**Available categories:**
- `baseline` - Reference configuration
- `topk` - Top-K document count
- `chunks` - Chunk size variations
- `threshold` - Similarity thresholds
- `cache` - Cache configurations
- `features` - Feature toggles
- `optimization` - Combined optimizations
- `performance` - Performance profiles

### Custom Test Subset

```bash
# Use 10 test cases
python evaluation/run_comprehensive_ablation.py --subset 10

# Use 20 test cases, only test top-K and chunk sizes
python evaluation/run_comprehensive_ablation.py --subset 20 --categories topk chunks
```

## 📈 Output Files

### 1. JSON Results (`comprehensive_ablation_YYYYMMDD_HHMMSS.json`)

Complete results including:
```json
{
  "study_metadata": {...},
  "ablation_results": [...],
  "category_analysis": {...},
  "comparative_analysis": {...},
  "recommendations": {
    "best_overall": {...},
    "best_quality": {...},
    "best_speed": {...},
    "by_category": {...}
  }
}
```

### 2. CSV Summary (`comprehensive_ablation_YYYYMMDD_HHMMSS.csv`)

Spreadsheet format with columns:
- Config Name
- Category
- Groundedness
- Relevance
- Precision
- Avg Response Time
- Success Rate
- Quality Score

## 📊 Understanding Results

### Sample Output

```
============================================================
🔬 COMPREHENSIVE ABLATION STUDY
   Personal Knowledge Assistant v2.0
============================================================

📊 Using 5 test cases
🧪 Total configurations to test: 35

============================================================
📂 CATEGORY: TOPK
============================================================
Testing 8 configurations in this category

[TOPK] 1/8: TOP_K_1
Description: Retrieve top 1 documents

   Test 1/5: test_001 ✓ (2.45s)
   Test 2/5: test_002 ✓ (2.31s)
   ... (running tests 3-4) ...
   Test 5/5: test_005 ✓ (2.18s)

   ✅ Completed: ALPHA_00
   Quality Metrics:
      Groundedness:    0.842
      Relevance:       0.768
      Precision:       0.650
   Performance:
      Avg Response:    2.312s
      Median:          2.310s

...

============================================================
🎯 COMPREHENSIVE ABLATION STUDY SUMMARY
============================================================

📂 RESULTS BY CATEGORY:

   ALPHA:
      Tested: 11 configurations
      Best: ALPHA_30 (0.856)
      Category Avg: 0.798

   TOPK:
      Tested: 8 configurations
      Best: TOP_K_3 (0.845)
      Category Avg: 0.812

...

🏆 TOP RECOMMENDATIONS:

   🥇 BEST OVERALL:
      BALANCED_OPTIMIZED
      Highest composite score (quality + speed)
      Quality: 0.845
      Speed: 1.234s

   💎 BEST QUALITY:
      QUALITY_OPTIMIZED
      Quality: 0.887

   ⚡ FASTEST:
      SPEED_OPTIMIZED
      Speed: 0.456s

📊 TOP 5 CONFIGURATIONS (Overall):

1. BALANCED_OPTIMIZED (optimization)
   Quality: 0.845 (+2.3%)
   Speed: 1.234s (-15.2%)

2. RESEARCH_GRADE (performance)
   Quality: 0.887 (+7.5%)
   Speed: 3.456s (+12.8%)

...
```

### Metric Interpretation

#### Quality Scores
- **Groundedness**: 0.0-1.0 (higher = less hallucination)
  - 0.9+ = Excellent
  - 0.8-0.9 = Good
  - 0.7-0.8 = Fair
  - <0.7 = Poor

- **Relevance**: 0.0-1.0 (similarity to ground truth)
  - 0.8+ = Excellent
  - 0.7-0.8 = Good
  - 0.6-0.7 = Fair
  - <0.6 = Poor

- **Precision**: 0.0-1.0 (retrieval accuracy)
  - 0.8+ = Excellent
  - 0.7-0.8 = Good
  - 0.5-0.7 = Fair
  - <0.5 = Poor

#### Response Time
- <0.5s = Excellent (with cache)
- 0.5-2s = Good
- 2-5s = Acceptable
- \>5s = Slow

#### Composite Score
Weighted combination:
- 40% Groundedness
- 40% Relevance
- 20% Precision
- Slight penalty for slow response

## 🎯 Use Case Recommendations

### For FAQ / Chatbots
**Recommended:** `FAQ_OPTIMIZED` or `SPEED_OPTIMIZED`
- Cache enabled with long TTL
- Low top-K (1-2 documents)
- Response time: <1s

### For Research / Documentation
**Recommended:** `RESEARCH_GRADE` or `QUALITY_OPTIMIZED`
- Reflection enabled
- High top-K (5-7 documents)
- Large chunks (1200+ tokens)
- Accept slower response for better quality

### For General Purpose
**Recommended:** `BALANCED_OPTIMIZED` or `BASELINE`
- Cosine similarity retrieval (fixed for all profiles)
- Moderate top-K (3 documents)
- Cache enabled
- Good balance of speed and quality

### For Low-Resource Environments
**Recommended:** `MINIMAL_SYSTEM` or `LOW_LATENCY`
- Small chunks
- Low top-K
- No expensive features
- Fastest response

## 📊 Comparison with Other Studies

### vs Original Ablation Study
| Feature | Original | Comprehensive |
|---------|----------|---------------|
| Configurations | 12 | 35 |
| Categories | N/A | 8 |
| Cache Tests | ❌ | ✅ |
| Performance Profiles | ❌ | ✅ |
| Time Stats | Basic | Detailed |
| Recommendations | Manual | Automated |

### vs Cache Ablation Study
| Feature | Cache Study | Comprehensive |
|---------|-------------|---------------|
| Focus | Cache only | All components |
| Cache Tests | 8 configs | 3 configs |
| Quality Metrics | Basic | Full |
| Retrieval Method Variants | ❌ | ❌ |
| Combined Analysis | ❌ | ✅ |

## 💡 Tips & Best Practices

### 1. Start with Quick Mode
Run `--quick` first to get a sense of results (~15 min)

### 2. Test by Category
Focus on specific categories for faster iteration:
```bash
# Test cosine retrieval settings and chunk sizes
python evaluation/run_comprehensive_ablation.py --quick --categories topk threshold chunks
```

### 3. Monitor Progress
The study prints progress for each configuration, so you can stop early if needed.

### 4. Analyze CSV in Excel
Open the CSV file for easy sorting and filtering:
- Sort by quality score
- Filter by category
- Create charts

### 5. Compare Multiple Runs
Run the study multiple times with different test sets to ensure consistency.

## 🔧 Customization

### Add New Configurations

Edit `run_comprehensive_ablation.py`:

```python
# In _generate_comprehensive_configs()
configs.append({
    "name": "MY_CUSTOM_CONFIG",
    "category": "optimization",  # or create new category
    "description": "My custom configuration",
    "config_overrides": {
        "TOP_K_RESULTS": 4,
        # ... other settings
    },
    "expected_performance": "custom"
})
```

### Add New Categories

Create a new category:

```python
# Category 12: Your New Category
configs.extend([
    {
        "name": "NEW_TEST_1",
        "category": "my_new_category",
        "description": "Description here",
        "config_overrides": {...}
    },
    # ... more configs
])
```

### Modify Metrics

Edit `_calculate_aggregate_metrics()` to add custom metrics.

## 🐛 Troubleshooting

### Study Takes Too Long
- Use `--quick` mode
- Use `--subset 5` or `--subset 10`
- Test specific categories only
- Reduce chunk size variations

### Out of Memory
- Reduce `test_subset_size`
- Test categories individually
- Reduce max chunk size tests

### Inconsistent Results
- Clear cache between runs
- Ensure knowledge base hasn't changed
- Use same test dataset
- Run multiple times and average

### Redis Errors
- If Redis is down, cache configs will fail
- Either start Redis or skip cache category:
  ```bash
  python evaluation/run_comprehensive_ablation.py --categories topk threshold
  ```

## 📚 Further Reading

- [Original Ablation Study](ABLATION_STUDY.md)
- [Cache Ablation Study](CACHE_ABLATION.md)
- [Evaluation Framework](README.md)
- [Redis Cache Documentation](../Docs/REDIS_CACHE.md)

## License

Same as the main project.
