import redis.asyncio as aioredis
import time
import logging
from src.config import settings

logger = logging.getLogger(__name__)

class RateLimiterService:
    def __init__(self, host: str, port: int, limit: int, window: int):
        self.redis = aioredis.Redis(host=host, port=port, decode_responses=True)
        self.limit = limit
        self.window = window
        logger.info(f"RateLimiterService initialized for Redis at {host}:{port} with limit {limit}/{window}s")

    async def allow_request(self, client_id: str) -> bool:
        key = f"rate_limit:{client_id}"
        current_time = int(time.time() * 1000)
        window_start_score = current_time - (self.window * 1000)

        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start_score)
        pipe.zadd(key, {str(current_time): current_time})
        pipe.expire(key, self.window + 1)
        pipe.zcard(key)

        results = await pipe.execute()
        # execution results: [zremrangebyscore_result, zadd_result, expire_result, zcard_result]
        count = results[3]
        logger.debug(f"Client {client_id}: {count} requests in window. Limit: {self.limit}")
        return count <= self.limit

    async def get_reset_time(self, client_id: str) -> int:
        key = f"rate_limit:{client_id}"
        ttl = await self.redis.ttl(key)
        return max(0, ttl)

rate_limiter_service = RateLimiterService(settings.REDIS_HOST, settings.REDIS_PORT, 
                                            settings.RATE_LIMIT_AMOUNT, settings.RATE_LIMIT_WINDOW_SECONDS)
