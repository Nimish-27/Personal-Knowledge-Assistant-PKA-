# Redis Cache Ablation Study

## Overview

This ablation study evaluates the performance impact of Redis caching on the Personal Knowledge Assistant. It systematically tests different cache configurations and query patterns to measure:

- **Cache hit/miss performance**
- **Response time improvements**
- **Different TTL (Time To Live) settings**
- **Query normalization effectiveness**
- **Cache behavior under various workloads**

## Test Dataset

**File:** `test_dataset_cache.json`

Contains 20 carefully designed test cases:
- 15 repeated queries (knowledge base + general)
- 2 case sensitivity variations
- 1 whitespace variation
- Mix of technical ML questions and general knowledge

## Configurations Tested

### 1. **CACHE_ENABLED_DEFAULT**
- Cache enabled with 1-hour TTL
- Double query pattern (each query runs twice)
- Tests basic cache hit/miss behavior

### 2. **CACHE_DISABLED**
- Baseline with no caching
- Single query pattern
- Measures performance without cache

### 3. **CACHE_TTL_300** (5 minutes)
- Short TTL for frequently changing data
- Tests cache with rapid expiration

### 4. **CACHE_TTL_86400** (24 hours)
- Long TTL for stable knowledge base
- Tests cache persistence

### 5. **CACHE_TTL_60** (1 minute)
- Very short TTL stress test
- Measures overhead of frequent expiration

### 6. **REPEATED_QUERIES**
- Triple query pattern (FAQ simulation)
- Tests high cache hit rate scenarios
- Simulates real-world usage patterns

### 7. **CASE_NORMALIZATION_TEST**
- Tests queries with different cases
- Validates cache normalization:
  - "What is ML?" → "WHAT IS ML?" → "what is ml?"
- Ensures case-insensitive caching

### 8. **WARM_CACHE_PERFORMANCE**
- Pre-populates cache before testing
- Measures optimal cache performance
- Tests cache efficiency when fully warmed

## Metrics Collected

### Cache-Specific Metrics
- **Cache Hit Rate**: Percentage of queries served from cache
- **Speedup Factor**: How much faster cache hits are vs. cache misses
- **Time Saved per Hit**: Average time saved when query is cached
- **Avg Response Time (Hit)**: Average time for cached responses
- **Avg Response Time (Miss)**: Average time for uncached responses

### Quality Metrics
- **Answer Relevance**: Semantic similarity with ground truth
- **Groundedness**: Answer grounded in retrieved sources
- **Context Precision**: Retrieval accuracy

### Performance Metrics
- **Response Time Distribution**: Min, max, median, average
- **Success Rate**: Percentage of successful queries
- **Memory Usage**: Cache memory consumption

## Running the Study

### Quick Test (10 test cases, ~2-3 minutes)

**Windows:**
```bash
.\evaluation\run_quick_cache_ablation.bat
```

**Linux/Mac:**
```bash
chmod +x evaluation/run_quick_cache_ablation.sh
./evaluation/run_quick_cache_ablation.sh
```

**Python:**
```bash
python evaluation/run_cache_ablation.py --quick
```

### Full Study (All test cases, ~10-15 minutes)

```bash
python evaluation/run_cache_ablation.py
```

### Custom Subset

```bash
python evaluation/run_cache_ablation.py --subset 15
```

## Prerequisites

1. **Redis Running**: Cache ablation requires Redis to be running
   ```bash
   # Docker
   docker run -d -p 6379:6379 --name redis redis:7-alpine
   
   # Or download for Windows
   # https://github.com/tporadowski/redis/releases
   ```

2. **Backend Initialized**: Assistant must be initialized
   ```bash
   # Start backend first
   uvicorn backend.main:app --reload
   ```

3. **Dependencies Installed**:
   ```bash
   pip install redis requests
   ```

## Output Files

The study generates two files in the `evaluation/` folder:

### 1. JSON Results (`cache_ablation_YYYYMMDD_HHMMSS.json`)

Complete results including:
- All test queries and responses
- Detailed cache metrics per configuration
- Comparative analysis
- Raw response times

### 2. CSV Summary (`cache_ablation_YYYYMMDD_HHMMSS.csv`)

Spreadsheet-friendly summary with:
- Configuration comparisons
- Key metrics side-by-side
- Easy to import into Excel/Google Sheets

## Interpreting Results

### Cache Hit Rate

```
> 70%  = Excellent (workload has many repeated queries)
50-70% = Good (balanced workload)
30-50% = Moderate (mostly unique queries)
< 30%  = Low (cache may not be beneficial)
```

### Speedup Factor

```
> 20x  = Exceptional (cache is highly effective)
10-20x = Excellent (significant performance gain)
5-10x  = Very Good (notable improvement)
2-5x   = Good (cache is helping)
< 2x   = Minimal (consider if cache overhead is worth it)
```

### Time Saved per Hit

The average time saved when a query is served from cache vs. processing it fresh.

**Example:**
- Cache Miss: 2.5s
- Cache Hit: 0.05s
- Time Saved: 2.45s per cached query

## Sample Output

```
============================================================
🚀 CACHE PERFORMANCE ABLATION STUDY
============================================================

📊 Using 10 test cases

🧪 Testing 8 cache configurations:

============================================================
Configuration 1/8: CACHE_ENABLED_DEFAULT
============================================================
Description: Cache enabled with default TTL (3600s / 1 hour)

   ⚙️  REDIS_ENABLED = True
   ⚙️  CACHE_TTL = 3600

   Running 10 queries × 2 repetitions...
   Test 1/10: cache_001 (rep 1/2) ✓
   ...

✅ Completed CACHE_ENABLED_DEFAULT
   Cache Performance:
   - Cache Hit Rate: 50.0%
   - Avg Response Time (All): 1.285s
   - Avg Response Time (Cache Hit): 0.048s
   - Avg Response Time (Cache Miss): 2.522s
   - Speedup Factor: 52.5x faster (cache hits)

...

============================================================
📈 CACHE PERFORMANCE ANALYSIS
============================================================

📊 CACHE ENABLED vs DISABLED:

   Without Cache: 2.531s avg response time
   With Cache:    1.285s avg response time
   Overall Speedup: 2.0x faster
   Cache Hit Rate: 50.0%
   Time Saved per Query: 1.246s

🏆 OPTIMAL CACHE CONFIGURATION:

   Configuration: REPEATED_QUERIES
   Speedup Factor: 78.5x
   Hit Rate: 66.7%
```

## Best Practices

### 1. **Run with Backend Active**
The study requires a running backend server to query.

### 2. **Clear Cache Between Runs**
For accurate results, clear Redis cache before running:
```bash
redis-cli FLUSHDB
```

### 3. **Use Consistent Knowledge Base**
Don't modify the knowledge base during testing to ensure comparable results.

### 4. **Consider Your Workload**
- **High Repetition**: If users ask similar questions → use longer TTL
- **Dynamic Data**: If data changes frequently → use shorter TTL
- **Mixed Workload**: Use default 1-hour TTL

### 5. **Monitor Memory**
Cache uses Redis memory. Monitor with:
```bash
redis-cli INFO memory
```

## Customizing Tests

### Add New Test Cases

Edit `test_dataset_cache.json`:

```json
{
  "id": "cache_021",
  "category": "knowledge_base",
  "question": "Your question here",
  "ground_truth_answer": "Expected answer",
  "expected_sources": ["doc1", "doc2"],
  "test_type": "repeated_query"
}
```

### Add New Configurations

Edit `run_cache_ablation.py` in `_generate_cache_configs()`:

```python
configs.append({
    "name": "YOUR_CONFIG_NAME",
    "description": "Your configuration description",
    "config_overrides": {
        "REDIS_ENABLED": True,
        "CACHE_TTL": 7200  # 2 hours
    },
    "test_pattern": "double_query"
})
```

### Available Test Patterns

- `single_query`: Run each query once
- `double_query`: Run each query twice (test cache hits)
- `triple_query`: Run each query 3 times (FAQ simulation)
- `warm_cache`: Pre-warm cache, then test
- `case_variations`: Test with different cases/whitespace

## Troubleshooting

### "Redis connection failed"

**Solution:** Start Redis server
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

### "Assistant not initialized"

**Solution:** Ensure backend is running
```bash
uvicorn backend.main:app --reload
```

### Very Low Hit Rates

**Possible causes:**
- Cache TTL too short and expiring quickly
- Test dataset has mostly unique queries
- Cache normalization not working (check logs)

### Inconsistent Results

**Possible causes:**
- Knowledge base changed between runs
- Redis cache not cleared between runs
- Backend restarted during testing

## Comparison with Original Ablation Study

### Original Study (`run_ablation_study.py`)
- Tests **cosine retrieval settings**: top-K count and chunk size
- Focuses on **answer quality**: groundedness, relevance, precision
- Evaluates **feature contribution**: reflection

### Cache Study (`run_cache_ablation.py`)
- Tests **caching performance**: TTL, hit rate, speedup
- Focuses on **response time**: latency reduction, efficiency
- Evaluates **cache behavior**: normalization, patterns

**Both studies complement each other:**
- Original → Which cosine retrieval settings and answer features work best?
- Cache → How can we serve those answers faster?

## Future Enhancements

Potential additions:
- [ ] Cache warming strategies
- [ ] Variable hit rate scenarios
- [ ] Memory pressure testing
- [ ] TTL expiration behavior
- [ ] Multi-user concurrent access
- [ ] Cache invalidation patterns

## License

Same as the main project.
