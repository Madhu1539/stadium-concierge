"""
Lightweight in-memory token-bucket rate limiter for protecting endpoints from quota exhaustion.
"""

import time
from fastapi import HTTPException, Request

class RateLimiter:
    """Simple in-memory token bucket rate limiter."""
    def __init__(self, requests_per_minute: int = 60):
        self.rate = requests_per_minute
        self.capacity = requests_per_minute
        self.tokens: dict[str, float] = {}
        self.last_check: dict[str, float] = {}

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        
        # Initialize client if not seen before
        if client_ip not in self.tokens:
            self.tokens[client_ip] = self.capacity - 1.0
            self.last_check[client_ip] = now
            return True

        # Calculate leaked tokens
        elapsed = now - self.last_check[client_ip]
        self.last_check[client_ip] = now
        
        # Add new tokens based on elapsed time (rate per second)
        added_tokens = elapsed * (self.rate / 60.0)
        self.tokens[client_ip] = min(self.capacity, self.tokens[client_ip] + added_tokens)

        # Check if we have at least 1 token
        if self.tokens[client_ip] >= 1.0:
            self.tokens[client_ip] -= 1.0
            return True
        return False

# Limit to 60 requests per minute per IP for chat endpoints
chat_rate_limiter = RateLimiter(requests_per_minute=60)

async def check_chat_rate_limit(request: Request):
    """FastAPI dependency to enforce rate limiting on chat endpoints."""
    # Fallback to a placeholder IP if client address is not set
    client_ip = request.client.host if request.client else "unknown"
    if not chat_rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Too Many Requests: Chat quota exceeded. Please wait a moment."
        )
