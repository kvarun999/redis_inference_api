from fastapi import FastAPI
from src.api.endpoints import router
from src.config import settings
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Sentiment Inference API",
    version="1.0.0",
    description="A scalable AI inference API for sentiment analysis with Redis caching and rate limiting."
)

app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting Uvicorn server on {settings.API_HOST}:{settings.API_PORT}")
    uvicorn.run("src.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
