# RAG Evaluation Framework

The evaluation tools measure answer quality and retrieval quality while using
cosine similarity as the fixed retrieval method.

## What Gets Evaluated

- **Groundedness**: whether answers are supported by retrieved documents.
- **Retrieval quality**: Recall@K, Precision@K, and mean reciprocal rank.
- **Answer quality**: exact match, F1, semantic similarity, faithfulness,
  completeness, relevance, and fluency.
- **Human evaluation**: correctness, trustworthiness, helpfulness,
  hallucination, and completeness.
- **Cache performance**: hit rate, response time, speedup, and TTL behavior.

## Quick Start

Install project requirements:

```bash
pip install -r requirements.txt
```

Run the evaluation against `test_dataset.json`:

```bash
python evaluation/run_evaluation.py
```

Run ablation studies:

```bash
# Standard study: 12 configurations
python evaluation/run_ablation_study.py
python evaluation/run_ablation_study.py --quick

# Comprehensive study: 35 configurations across 8 categories
python evaluation/run_comprehensive_ablation.py
python evaluation/run_comprehensive_ablation.py --categories topk threshold chunks

# Cache-focused study
python evaluation/run_cache_ablation.py
```

Retrieval stays cosine-based in all studies. Ablations vary top-K count,
similarity threshold, chunking, cache settings, and answer features.

## Test Dataset

Add test cases to `test_dataset.json`:

```json
{
  "id": "test_custom",
  "type": "positive",
  "question": "What is IoT?",
  "ground_truth_answer": "IoT connects physical devices to exchange data.",
  "relevant_documents": ["IoT_RAG_Test.md"],
  "expected_hallucination": false,
  "relevance_score": 3.0
}
```

Use `positive` for questions answered by the knowledge base and `negative` for
questions that should be treated as outside the knowledge base.

## Results

The runners save timestamped JSON and CSV reports under `evaluation/`. The
ablation analyzer can inspect a JSON report, export it to CSV, or create a
Markdown summary:

```bash
python evaluation/analyze_ablation.py evaluation/ablation_study_<timestamp>.json
python evaluation/analyze_ablation.py evaluation/ablation_study_<timestamp>.json --csv
python evaluation/analyze_ablation.py evaluation/ablation_study_<timestamp>.json --markdown
```

## Adjusting Ablations

Use the settings documented in
[ABLATION_CONFIG_EXAMPLES.md](ABLATION_CONFIG_EXAMPLES.md), such as
`TOP_K_RESULTS`, `SIMILARITY_THRESHOLD`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, and
`ENABLE_REFLECTION`. The retrieval metric is not configurable: Chroma's vector
index uses cosine distance.

See [ABLATION_STUDY.md](ABLATION_STUDY.md),
[COMPREHENSIVE_ABLATION.md](COMPREHENSIVE_ABLATION.md), and
[CACHE_ABLATION.md](CACHE_ABLATION.md) for study-specific instructions.
