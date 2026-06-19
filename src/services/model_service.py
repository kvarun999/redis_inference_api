from transformers import pipeline
import asyncio
import logging
from src.config import settings

logger = logging.getLogger(__name__)

class SentimentModelService:
    def __init__(self):
        self.classifier = None
        self.model_name = settings.MODEL_NAME

    async def load_model(self):
        if self.classifier is None:
            logger.info(f"Loading model: {self.model_name}")
            loop = asyncio.get_running_loop()
            # Loading model is a blocking call, running in executor
            self.classifier = await loop.run_in_executor(None, 
                                                         lambda: pipeline("sentiment-analysis", model=self.model_name))
            logger.info("Model loaded successfully.")

    async def predict(self, text: str) -> dict:
        if self.classifier is None:
            await self.load_model()
        
        loop = asyncio.get_running_loop()
        # Model inference might be blocking, running in executor
        result = await loop.run_in_executor(None, lambda: self.classifier(text))
        return result[0]

model_service = SentimentModelService()
