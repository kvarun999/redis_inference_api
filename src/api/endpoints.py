from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel, Field
from src.services.model_service import model_service
from src.services.cache_service import cache_service
from src.services.rate_limiter_service import rate_limiter_service
import hashlib
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500, example="This movie was absolutely fantastic!")

class PredictResponse(BaseModel):
    sentiment: str = Field(..., example="POSITIVE")
    score: float = Field(..., ge=0.0, le=1.0, example=0.9998)
    cached: bool = Field(False, example=True)

class ErrorResponse(BaseModel):
    detail: str = Field(..., example="Invalid input provided")

@router.on_event("startup")
async def startup_event():
    await model_service.load_model()

@router.get("/health", response_model=dict, summary="Health Check")
async def health_check():
    """Checks if the API service and AI model are operational."""
    if model_service.classifier is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="AI model not loaded")
    return {"status": "ok", "model_loaded": True}

@router.post("/predict", response_model=PredictResponse, summary="Predict Sentiment")
async def predict_sentiment(
    request_payload: PredictRequest,
    http_request: Request
):
    """Performs sentiment analysis on the provided text, leveraging caching and rate limiting."""
    # Use client IP as client_id for rate limiting
    client_id = http_request.client.host if http_request.client else "unknown"
    logger.info(f"Request from {client_id} for text: {request_payload.text}")

    if not await rate_limiter_service.allow_request(client_id):
        retry_after = await rate_limiter_service.get_reset_time(client_id)
        logger.warning(f"Rate limit exceeded for client: {client_id}. Retry after {retry_after}s.")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)}
        )

    # Generate cache key
    text_hash = hashlib.sha256(request_payload.text.encode('utf-8')).hexdigest()
    cache_key = f"sentiment:{text_hash}"
    
    cached_result = await cache_service.get(cache_key)
    if cached_result:
        return PredictResponse(**cached_result, cached=True)

    try:
        prediction = await model_service.predict(request_payload.text)
        response_data = {"sentiment": prediction['label'], "score": prediction['score']}
        await cache_service.set(cache_key, response_data)
        return PredictResponse(**response_data, cached=False)
    except Exception as e:
        logger.exception(f"Error during prediction for text: {request_payload.text}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during prediction. Please try again later."
        )
