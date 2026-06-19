import httpx
import pytest
import asyncio
import os
import redis.asyncio as aioredis
from src.config import settings

# Since we might be running this locally against the dockerized setup,
# we default to localhost if not specified otherwise
BASE_URL = f"http://{os.getenv('API_HOST', 'localhost')}:{os.getenv('API_PORT', '8000')}"

@pytest.fixture(scope="module", autouse=True)
async def setup_redis_for_tests():
    r = aioredis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)
    await r.flushdb()
    yield
    await r.flushdb()
    await r.close()

@pytest.mark.asyncio
async def test_health_endpoint():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "model_loaded": True}

@pytest.mark.asyncio
async def test_predict_endpoint_caching():
    async with httpx.AsyncClient() as client:
        payload = {"text": "I love this product!"}
        # First request (not cached)
        response1 = await client.post(f"{BASE_URL}/predict", json=payload)
        assert response1.status_code == 200
        assert response1.json()["cached"] is False
        
        # Second request (should be cached)
        response2 = await client.post(f"{BASE_URL}/predict", json=payload)
        assert response2.status_code == 200
        assert response2.json()["cached"] is True
        assert response2.json()["sentiment"] == response1.json()["sentiment"]
        assert response2.json()["score"] == response1.json()["score"]

@pytest.mark.asyncio
async def test_predict_endpoint_rate_limiting():
    async with httpx.AsyncClient() as client:
        payload = {"text": "Hello, testing rate limit"}
        
        # Make requests up to the limit
        for _ in range(settings.RATE_LIMIT_AMOUNT):
            response = await client.post(f"{BASE_URL}/predict", json=payload)
            assert response.status_code == 200

        # Next request should be rate-limited
        response_limited = await client.post(f"{BASE_URL}/predict", json=payload)
        assert response_limited.status_code == 429
        assert "Retry-After" in response_limited.headers
        
        retry_after_seconds = int(response_limited.headers["Retry-After"])
        assert retry_after_seconds > 0
