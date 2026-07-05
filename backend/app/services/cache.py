import json
import logging
from typing import Any, Optional
from datetime import datetime, timezone, timedelta
import redis
from app.core.config import settings

logger = logging.getLogger(__name__)

class CacheService:
    def __init__(self):
        self.is_redis_available = False
        self.client = None
        self._local_cache = {}  # Fallback in-memory cache

        try:
            # Short timeout to avoid blocking startup if Redis isn't running
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD or None,
                socket_connect_timeout=2.0,
                decode_responses=True
            )
            # Test connection
            self.client.ping()
            self.is_redis_available = True
            logger.info("Successfully connected to Redis server.")
        except (redis.ConnectionError, redis.TimeoutError) as e:
            logger.warning(
                f"Redis server is unreachable at {settings.REDIS_HOST}:{settings.REDIS_PORT}. "
                "Falling back to thread-safe local in-memory caching. "
                f"Error details: {str(e)}"
            )

    def get(self, key: str) -> Optional[Any]:
        if self.is_redis_available:
            try:
                val = self.client.get(key)
                if val:
                    return json.loads(val)
            except Exception as e:
                logger.error(f"Redis get error for key '{key}': {str(e)}")
        
        # In-memory fallback
        if key in self._local_cache:
            entry = self._local_cache[key]
            if datetime.now(timezone.utc) < entry["expiry"]:
                return entry["value"]
            else:
                del self._local_cache[key]
        return None

    def set(self, key: str, value: Any, expire_seconds: int = 300) -> bool:
        if self.is_redis_available:
            try:
                serialized = json.dumps(value)
                self.client.setex(key, expire_seconds, serialized)
                return True
            except Exception as e:
                logger.error(f"Redis set error for key '{key}': {str(e)}")
        
        # In-memory fallback
        expiry = datetime.now(timezone.utc) + timedelta(seconds=expire_seconds)
        self._local_cache[key] = {
            "value": value,
            "expiry": expiry
        }
        return True

    def delete(self, key: str) -> bool:
        if self.is_redis_available:
            try:
                self.client.delete(key)
                return True
            except Exception as e:
                logger.error(f"Redis delete error for key '{key}': {str(e)}")
        
        if key in self._local_cache:
            del self._local_cache[key]
            return True
        return False

# Export as a singleton service
cache_service = CacheService()
