import redis.asyncio as aioredis
import json
import logging
from src.config import settings

logger = logging.getLogger(__name__)

class CacheService:
    def __init__(self, host: str, port: int, ttl: int):
        self.redis = aioredis.Redis(host=host, port=port, decode_responses=True)
        self.ttl = ttl
        logger.info(f"CacheService initialized for Redis at {host}:{port} with TTL {ttl}s")

    async def get(self, key: str):
        try:
            data = await self.redis.get(key)
            if data:
                logger.debug(f"Cache HIT for key: {key}")
                return json.loads(data)
            logger.debug(f"Cache MISS for key: {key}")
            return None
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None

    async def set(self, key: str, value: dict):
        try:
            await self.redis.setex(key, self.ttl, json.dumps(value))
            logger.debug(f"Cache SET for key: {key} with TTL: {self.ttl}s")
        except Exception as e:
            logger.error(f"Error setting to cache: {e}")

cache_service = CacheService(settings.REDIS_HOST, settings.REDIS_PORT, settings.CACHE_TTL_SECONDS)
