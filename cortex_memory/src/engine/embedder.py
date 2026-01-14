import os
import hashlib
from typing import List
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential
from functools import lru_cache
from genesis_core.config.settings import settings 
from genesis_core.src.utils.logger import get_logger

logger = get_logger("Embedder")

class EmbeddingEngine:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) # Assume added to settings
        self.model = "text-embedding-3-small"
        
    @lru_cache(maxsize=1000)
    async def _cached_api_call(self, text_hash: str, text: str) -> List[float]:
        """
        Internal cached worker. 
        Note: lru_cache requires hashable args, so we pass a hash of text as key, 
        but must pass text for the actual API call.
        """
        # Normalize text
        clean_text = text.replace("\n", " ")
        
        try:
            response = await self.client.embeddings.create(
                input=[clean_text],
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Embedding API Failed: {e}")
            raise e

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4))
    async def get_embedding(self, text: str) -> List[float]:
        """
        Generates a vector with In-Memory Caching.
        """
        if not text:
            return []
            
        # Create a stable hash for the cache key
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        
        # Call cached function
        return await self._cached_api_call(text_hash, text)

    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Batch processing (Bypasses cache for bulk operations).
        """
        clean_texts = [t.replace("\n", " ") for t in texts]
        response = self.client.embeddings.create(
            input=clean_texts,
            model=self.model
        )
        return [data.embedding for data in response.data]