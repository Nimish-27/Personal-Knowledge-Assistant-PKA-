# Cosine Retrieval Ablation Examples

Retrieval is fixed to cosine similarity. Ablation configurations can change
other supported settings, but cannot select a different retrieval algorithm.

## Configuration Format

```python
{
    "name": "CONFIG_NAME",
    "description": "What this configuration tests",
    "config_overrides": {
        "PARAMETER_NAME": value
    }
}
```

## Supported Examples

### Top-K

```python
{
    "name": "TOP_K_5",
    "description": "Retrieve the five closest cosine matches",
    "config_overrides": {"TOP_K_RESULTS": 5}
}
```

### Similarity Threshold

```python
{
    "name": "THRESHOLD_30",
    "description": "Require a minimum cosine similarity of 0.30",
    "config_overrides": {"SIMILARITY_THRESHOLD": 0.30}
}
```

### Chunk Size

```python
{
    "name": "SMALL_CHUNKS",
    "description": "Use 250-token chunks with 25-token overlap",
    "config_overrides": {
        "CHUNK_SIZE": 250,
        "CHUNK_OVERLAP": 25
    }
}
```

### Self-Reflection

```python
{
    "name": "WITH_REFLECTION",
    "description": "Enable iterative answer refinement",
    "config_overrides": {"ENABLE_REFLECTION": True}
}
```

## Available Parameters

| Parameter | Description | Example values |
|-----------|-------------|----------------|
| `TOP_K_RESULTS` | Number of cosine matches to retrieve | `1`, `3`, `5`, `10` |
| `SIMILARITY_THRESHOLD` | Minimum cosine similarity | `0.0`, `0.3`, `0.5` |
| `CHUNK_SIZE` | Chunk size in tokens | `250`, `500`, `1000` |
| `CHUNK_OVERLAP` | Overlap between chunks | `25`, `50`, `100` |
| `ENABLE_REFLECTION` | Use self-reflection | `True`, `False` |

Retrieval metric and index distance are configured in
`backend/core/vector_store/manager.py` and remain cosine-based.
