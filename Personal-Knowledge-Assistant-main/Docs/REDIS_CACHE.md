# Redis Caching Feature

## Overview

This Personal Knowledge Assistant now includes Redis-based caching to improve response times for frequently asked queries. When a user asks a question that has been asked before, the cached response is returned instantly without re-processing.

## Features

- **Instant Response**: Cached queries return immediately
- **Automatic Caching**: All query responses are automatically cached
- **TTL (Time To Live)**: Cache entries expire after a configurable duration (default: 1 hour)
- **Query Normalization**: Case-insensitive caching (e.g., "What is AI?" and "what is ai?" use the same cache)
- **Cache Statistics**: Monitor cache usage, hit rate, and memory consumption
- **Manual Cache Management**: Clear cache when needed

## Architecture

```
User Query -> Redis Cache Check -> Cache Hit? -> Return Cached Response
                                 -> Cache Miss? -> Process Query -> Cache Result -> Return Response
```

## Configuration

### Environment Variables

Add these to your `.env` file:

```bash
# Redis Cache Settings
REDIS_ENABLED=true           # Enable/disable caching (default: true)
REDIS_HOST=localhost         # Redis server host (default: localhost)
REDIS_PORT=6379              # Redis server port (default: 6379)
REDIS_DB=0                   # Redis database number (default: 0)
REDIS_PASSWORD=              # Redis password (optional, leave empty if not required)
CACHE_TTL=3600               # Cache TTL in seconds (default: 3600 = 1 hour)
```

### Cache TTL Examples

- `3600` = 1 hour
- `7200` = 2 hours
- `86400` = 24 hours
- `604800` = 1 week

## Installation

### Local Setup

1. **Install Redis**:
   
   **Windows**: Download from https://github.com/microsoftarchive/redis/releases
   
   **macOS**:
   ```bash
   brew install redis
   brew services start redis
   ```
   
   **Linux (Ubuntu/Debian)**:
   ```bash
   sudo apt-get update
   sudo apt-get install redis-server
   sudo systemctl start redis-server
   ```

2. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**: Update `.env` with Redis settings (see above)

4. **Start the Application**:
   ```bash
   uvicorn backend.main:app --reload
   ```

### Docker Setup

Redis is automatically included in the Docker Compose setup:

```bash
docker-compose up -d
```

This starts:
- **Redis**: Port 6379 (with persistent storage)
- **Backend**: Port 8001
- **Frontend**: Port 3000

## API Endpoints

### Cache Management

#### Clear Cache
```bash
POST /api/clear-cache
```

**Response**:
```json
{
  "status": "cache_cleared",
  "message": "Query cache cleared successfully"
}
```

#### Get Cache Statistics
```bash
GET /api/cache-stats
```

**Response**:
```json
{
  "enabled": true,
  "connected": true,
  "cached_queries": 42,
  "memory_used_mb": 2.5,
  "ttl_seconds": 3600
}
```

#### Get Assistant Statistics (includes cache)
```bash
GET /api/status
```

**Response includes**:
```json
{
  "initialized": true,
  "provider": "cohere",
  "stats": {
    "documents": 10,
    "cache": {
      "enabled": true,
      "connected": true,
      "cached_queries": 42
    }
  }
}
```

## Usage Examples

### Python Client

```python
import requests

API_URL = "http://localhost:8000"

# Ask a question (will be cached)
response = requests.post(f"{API_URL}/api/chat", json={"message": "What is AI?"})
print(response.json())

# Ask the same question again (served from cache)
response = requests.post(f"{API_URL}/api/chat", json={"message": "What is AI?"})
print(response.json())  # This will be much faster!

# Get cache statistics
stats = requests.get(f"{API_URL}/api/cache-stats")
print(stats.json())

# Clear cache
clear = requests.post(f"{API_URL}/api/clear-cache")
print(clear.json())
```

### cURL

```bash
# Ask a question
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'

# Get cache stats
curl http://localhost:8000/api/cache-stats

# Clear cache
curl -X POST http://localhost:8000/api/clear-cache
```

## Cache Behavior

### What Gets Cached?

- All query responses (both knowledge base and general queries)
- Response includes: answer, source_type, and sources

### Cache Keys

Queries are normalized before caching:
- Converted to lowercase
- Whitespace trimmed
- MD5 hash used as key

This means:
- `"What is AI?"` = `"what is ai?"` = `"WHAT IS AI?"` (same cache entry)

### When to Clear Cache

- After adding new documents to knowledge base
- When responses become outdated
- When debugging or testing

## Disabling Cache

To disable caching without removing Redis:

1. Set in `.env`:
   ```bash
   REDIS_ENABLED=false
   ```

2. Restart the application

The assistant will continue to work normally without caching.

## Monitoring

### Redis CLI

Check Redis directly:

```bash
# Connect to Redis
redis-cli

# Count cached queries
KEYS query:*

# Get cache entry
GET query:<hash>

# Clear all cache
FLUSHDB
```

### Logs

Cache operations are logged:

```
✓ Redis cache connected at localhost:6379
✓ Cache hit for query: What is AI?...
✗ Cache miss for query: Tell me about Python...
✓ Cached response for query: Tell me about Python...
```

## Performance Impact

### Before Caching
- Average response time: 2-5 seconds
- Each query requires: LLM processing + vector search

### After Caching (Cache Hit)
- Average response time: < 50ms
- **40-100x faster** for repeated queries

## Troubleshooting

### Cache Not Working

1. **Check Redis Connection**:
   ```bash
   redis-cli ping
   # Should respond: PONG
   ```

2. **Check Environment Variables**:
   Ensure `REDIS_ENABLED=true` in `.env`

3. **Check Logs**:
   Look for `✓ Redis cache connected` message

### Redis Connection Failed

If Redis is unavailable:
- The assistant automatically **disables** caching
- Application continues to work without caching
- You'll see: `⚠ Redis connection failed: ... Cache disabled.`

### Cache Not Persisting

By default, cache entries expire after TTL. To make them permanent:
```bash
CACHE_TTL=0  # Never expire (not recommended)
```

## Best Practices

1. **Set Appropriate TTL**: 
   - Short TTL (1 hour) for frequently changing data
   - Long TTL (24 hours) for stable knowledge base

2. **Monitor Memory**:
   - Check cache stats regularly
   - Clear old entries if memory usage is high

3. **Clear After Updates**:
   - Clear cache after adding new documents
   - Clear cache after changing LLM settings

4. **Use Cache Stats**:
   - Monitor hit rate to optimize TTL
   - Track memory usage

## Security

- Redis should not be exposed to the internet
- Use `REDIS_PASSWORD` for production
- Consider Redis ACLs for multi-tenant setups

## Future Enhancements

Potential improvements:
- [ ] Cache hit rate metrics
- [ ] Selective cache invalidation (by topic/document)
- [ ] Cache warming (pre-cache common queries)
- [ ] Multi-level caching (Redis + in-memory)
- [ ] Cache compression for large responses

## License

Same as the main project.
