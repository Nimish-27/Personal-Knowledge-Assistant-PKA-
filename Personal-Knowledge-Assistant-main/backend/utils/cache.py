"""
Redis Cache for Query Responses
Stores frequent queries and their responses for instant retrieval
"""

import json
import hashlib
import logging
from typing import Optional, Dict, Any
import redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class QueryCache:
    """
    Redis-based cache for storing query-response pairs
    
    Features:
    - Automatic TTL (Time To Live)
    - Query normalization (case-insensitive)
    - Hash-based keys for efficient storage
    """
    
    def __init__(
        self, 
        host: str = "localhost", 
        port: int = 6379, 
        db: int = 0,
        password: Optional[str] = None,
        ttl: int = 3600,  # 1 hour default
        enabled: bool = True,
        namespace: str = "default",
    ):
        """
        Initialize Redis cache
        
        Args:
            host: Redis server host
            port: Redis server port
            db: Redis database number
            password: Redis password (if required)
            ttl: Time to live for cached entries in seconds
            enabled: Whether caching is enabled
        """
        self.enabled = enabled
        self.ttl = ttl
        self.namespace = namespace
        self.redis_client = None
        
        if not self.enabled:
            logger.info("🔧 Cache is disabled")
            return
        
        try:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # Test connection
            self.redis_client.ping()
            logger.info(f"✓ Redis cache connected at {host}:{port}")
            
        except RedisError as e:
            logger.warning(f"⚠ Redis connection failed: {e}. Cache disabled.")
            self.enabled = False
            self.redis_client = None
    
    def _generate_key(self, query: str) -> str:
        """
        Generate a unique cache key for a query
        Uses MD5 hash of normalized query
        
        Args:
            query: User query
            
        Returns:
            Cache key string
        """
        # Normalize query (lowercase, strip whitespace)
        normalized = query.lower().strip()
        
        # Generate hash
        query_hash = hashlib.md5(normalized.encode()).hexdigest()
        
        return f"query:{self.namespace}:{query_hash}"
    
    def get(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Get cached response for a query
        
        Args:
            query: User query
            
        Returns:
            Cached response dict or None if not found
        """
        if not self.enabled or not self.redis_client:
            return None
        
        try:
            key = self._generate_key(query)
            cached_data = self.redis_client.get(key)
            
            if cached_data:
                logger.info(f"✓ Cache hit for query: {query[:50]}...")
                return json.loads(cached_data)
            else:
                logger.debug(f"✗ Cache miss for query: {query[:50]}...")
                return None
                
        except (RedisError, json.JSONDecodeError) as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    def set(self, query: str, response: Dict[str, Any]) -> bool:
        """
        Cache a query response
        
        Args:
            query: User query
            response: Response dictionary to cache
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            key = self._generate_key(query)
            
            # Serialize response
            cached_data = json.dumps(response)
            
            # Store with TTL
            self.redis_client.setex(key, self.ttl, cached_data)
            
            logger.info(f"✓ Cached response for query: {query[:50]}...")
            return True
            
        except (RedisError, TypeError) as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    def delete(self, query: str) -> bool:
        """
        Delete a cached query
        
        Args:
            query: User query
            
        Returns:
            True if deleted, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            key = self._generate_key(query)
            result = self.redis_client.delete(key)
            return result > 0
            
        except RedisError as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    def clear_all(self) -> bool:
        """
        Clear all cached queries
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            # Delete all keys matching query:*
            keys = self.redis_client.keys(f"query:{self.namespace}:*")
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"✓ Cleared {len(keys)} cached queries")
            return True
            
        except RedisError as e:
            logger.error(f"Cache clear error: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics
        
        Returns:
            Dictionary with cache stats
        """
        if not self.enabled or not self.redis_client:
            return {
                "enabled": False,
                "connected": False,
                "cached_queries": 0
            }
        
        try:
            keys = self.redis_client.keys(f"query:{self.namespace}:*")
            info = self.redis_client.info("memory")
            
            return {
                "enabled": True,
                "connected": True,
                "cached_queries": len(keys),
                "memory_used_mb": round(info.get("used_memory", 0) / (1024 * 1024), 2),
                "ttl_seconds": self.ttl
            }
            
        except RedisError as e:
            logger.error(f"Cache stats error: {e}")
            return {
                "enabled": True,
                "connected": False,
                "error": str(e)
            }
    
    def close(self):
        """Close Redis connection"""
        if self.redis_client:
            try:
                self.redis_client.close()
                logger.info("✓ Redis connection closed")
            except RedisError as e:
                logger.error(f"Error closing Redis: {e}")
