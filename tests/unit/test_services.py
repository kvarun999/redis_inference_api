import pytest
from unittest.mock import AsyncMock, patch
from src.services.cache_service import CacheService
from src.services.rate_limiter_service import RateLimiterService
from src.services.model_service import SentimentModelService

@pytest.mark.asyncio
async def test_cache_set_get():
    with patch('redis.asyncio.Redis', new_callable=AsyncMock) as MockRedis:
        mock_redis_instance = MockRedis.return_value
        mock_redis_instance.get.return_value = '{"sentiment": "POSITIVE", "score": 0.9}'
        service = CacheService("localhost", 6379, 300)
        # Manually set the mock redis instance
        service.redis = mock_redis_instance
        await service.set("test_key", {"sentiment": "POSITIVE", "score": 0.9})
        result = await service.get("test_key")
        assert result == {"sentiment": "POSITIVE", "score": 0.9}
        mock_redis_instance.setex.assert_called_once_with("test_key", 300, '{"sentiment": "POSITIVE", "score": 0.9}')
        mock_redis_instance.get.assert_called_once_with("test_key")

@pytest.mark.asyncio
async def test_rate_limiter_allow_request():
    with patch('redis.asyncio.Redis', new_callable=AsyncMock) as MockRedis:
        mock_redis_instance = MockRedis.return_value
        # Mock pipeline execute to return count
        mock_pipeline = AsyncMock()
        mock_redis_instance.pipeline.return_value = mock_pipeline
        mock_pipeline.execute.return_value = [None, None, None, 1]
        
        service = RateLimiterService("localhost", 6379, 5, 60)
        service.redis = mock_redis_instance
        
        allowed = await service.allow_request("test_client_1")
        assert allowed is True
        mock_pipeline.execute.assert_called_once()

        mock_pipeline.execute.return_value = [None, None, None, 6]
        allowed = await service.allow_request("test_client_2")
        assert allowed is False

@pytest.mark.asyncio
async def test_model_service_predict():
    with patch('transformers.pipeline', return_value=lambda x: [{'label': 'POSITIVE', 'score': 0.95}]) as mock_pipeline:
        service = SentimentModelService()
        await service.load_model()
        prediction = await service.predict("test text")
        assert prediction == {'label': 'POSITIVE', 'score': 0.95}
        mock_pipeline.assert_called_once()
