"""OpenAI embeddings client implemented over the project's existing HTTPX dependency."""

from __future__ import annotations

import os
import time
from typing import List, Sequence

import httpx


class EmbeddingError(RuntimeError):
    """Raised when a vector cannot be generated or validated."""


def retry_with_backoff(max_attempts: int = 3, initial_delay: float = 1.0):
    """Decorator for retrying functions with exponential backoff."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        time.sleep(delay)
                        delay *= 2  # Exponential backoff
                    else:
                        raise last_exception
            
            raise last_exception
        
        return wrapper
    return decorator


class OpenAIEmbeddingClient:
    def __init__(self) -> None:
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
        self.dimensions = int(os.getenv("VECTOR_DIMENSIONS", "1536"))
        self.endpoint = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/embeddings"
        if not 1 <= self.dimensions <= 2000:
            raise EmbeddingError("VECTOR_DIMENSIONS must be between 1 and 2000 for pgvector vector columns")

    def get_dimensions(self) -> int:
        """Return the embedding dimension size."""
        return self.dimensions

    @retry_with_backoff(max_attempts=3, initial_delay=1.0)
    def embed(self, text: str) -> List[float]:
        """Generate embedding for a single text with retry logic."""
        return self.embed_many([text])[0]

    def embed_many(self, texts: Sequence[str], batch_size: int = 64) -> List[List[float]]:
        """Generate embeddings for multiple texts with batching support."""
        clean = [" ".join((text or "").split()) for text in texts]
        if not clean or any(not text for text in clean):
            raise EmbeddingError("Embedding input cannot be empty")
        if not self.api_key:
            raise EmbeddingError("OPENAI_API_KEY is required for pgvector semantic search")

        # Process in batches
        all_vectors = []
        for i in range(0, len(clean), batch_size):
            batch = clean[i:i + batch_size]
            batch_vectors = self._embed_batch(batch)
            all_vectors.extend(batch_vectors)
        
        return all_vectors

    @retry_with_backoff(max_attempts=3, initial_delay=1.0)
    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Internal method to embed a single batch with retry logic."""
        payload = {"model": self.model, "input": texts, "dimensions": self.dimensions}
        try:
            response = httpx.post(
                self.endpoint,
                headers={"Authorization": "Bearer " + self.api_key},
                json=payload,
                timeout=httpx.Timeout(25.0, connect=5.0),
            )
            response.raise_for_status()
            data = response.json().get("data", [])
            vectors = [item["embedding"] for item in sorted(data, key=lambda item: item["index"])]
        except (httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise EmbeddingError("Embedding provider request failed") from exc

        if len(vectors) != len(texts) or any(len(vector) != self.dimensions for vector in vectors):
            raise EmbeddingError("Embedding provider returned a different vector count or dimension")
        return vectors
