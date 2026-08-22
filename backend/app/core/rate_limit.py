"""
Simple fixed-window rate limiter backed by Redis, applied per client IP.
Protects the (costly) /chat/ask endpoint from being hammered -- each call
chains an embedding, a vector query, a rerank call, and an LLM generation,
all of which cost real money against third-party APIs.
"""
from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.db.redis_client import get_redis


async def enforce_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    redis = get_redis()
    key = f"ratelimit:{client_ip}:{request.url.path}"

    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, 60)

    if current > settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: {settings.rate_limit_per_minute} requests/minute",
        )
