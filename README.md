# AI Inference API

A scalable AI inference API for sentiment analysis, featuring Redis caching to reduce latency for repeated requests, and rate limiting to ensure fair usage and protect the API.

## Features
- **Sentiment Analysis**: Uses Hugging Face's `distilbert-base-uncased-finetuned-sst-2-english` model.
- **Distributed Caching**: Redis-backed cache to avoid redundant model inference.
- **Rate Limiting**: Fixed-window rate limiting per client IP using Redis.
- **Dockerized**: Containerized for easy deployment.
- **Async Processing**: Built with FastAPI and async Python for high concurrency.

## Architecture

1. **FastAPI**: Provides the REST API and automatic OpenAPI documentation.
2. **Redis**: Used for both caching and rate limiting.
3. **Transformers**: Runs the actual AI inference model in an asynchronous executor to prevent blocking the event loop.

### Caching Strategy
Cache keys are derived by hashing the input text (SHA-256). Responses are stored with a configurable TTL. This ensures high cache hit rates for identical or highly similar requests while maintaining data freshness.

### Rate Limiting Strategy
A Fixed Window algorithm is implemented using Redis Sorted Sets (`ZADD`, `ZREMRANGEBYSCORE`, `ZCARD`) which allows atomic and accurate counting of requests in a sliding or fixed time window.

## Setup Instructions

### 1. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

### 2. Docker Deployment (Recommended)
You can build and run the entire stack (API + Redis) using Docker Compose:
```bash
docker-compose up --build
```
The API will be available at `http://localhost:8000`. Swagger documentation is at `http://localhost:8000/docs`.

### 3. Local Development Setup
If you want to run the application locally without Docker (requires a local Redis instance):
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Ensure Redis is running locally on port 6379
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

## API Endpoints

### Health Check
- **URL**: `/health`
- **Method**: `GET`
- **Response**: `{"status": "ok", "model_loaded": true}`

### Predict Sentiment
- **URL**: `/predict`
- **Method**: `POST`
- **Body**: 
```json
{
  "text": "This movie was absolutely fantastic!"
}
```
- **Response**:
```json
{
  "sentiment": "POSITIVE",
  "score": 0.9998,
  "cached": false
}
```

If a client exceeds the rate limit, they will receive a `429 Too Many Requests` error with a `Retry-After` header.

## Running Tests

To run the tests locally, you need a local Redis instance running. Then execute:
```bash
pytest tests/
```
This will run both unit tests (which mock Redis and Transformers) and integration tests (which test against real Redis and actual endpoints).
