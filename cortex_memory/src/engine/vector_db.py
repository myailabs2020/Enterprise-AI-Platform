import os
from typing import List, Dict, Optional
from supabase import create_client, Client
from genesis_core.config.settings import settings
from genesis_core.src.utils.logger import get_logger

logger = get_logger("VectorDB")

class VectorDB:
    def __init__(self):
        self.client: Client = create_client(settings.supabase_url, settings.supabase_key)

    def search_knowledge(self, embedding: List[float], filter: Dict = {}, threshold=0.5, limit=5) -> List[Dict]:
        """
        Advanced Search: Vector Similarity + Metadata Filtering.
        """
        params = {
            "query_embedding": embedding,
            "match_threshold": threshold,
            "match_count": limit,
            "filter": filter # e.g. {"category": "Engineering", "status": "active"}
        }
        try:
            # Use the new 'advanced' RPC function
            response = self.client.rpc("match_knowledge_advanced", params).execute()
            return response.data
        except Exception as e:
            logger.error(f"Vector Search Failed: {e}")
            return []

    def search_memories(self, embedding: List[float], filter: Dict = {}, threshold=0.5, limit=3) -> List[Dict]:
        params = {
            "query_embedding": embedding,
            "match_threshold": threshold,
            "match_count": limit,
            "filter": filter # e.g. {"agent": "coder"}
        }
        try:
            response = self.client.rpc("match_past_work_advanced", params).execute()
            return response.data
        except Exception as e:
            logger.error(f"Memory Search Failed: {e}")
            return []
            
    def upsert_knowledge(self, content: str, category: str, embedding: List[float], metadata: Dict = {}):
        # Merge specific fields into metadata for flexibility
        full_metadata = metadata.copy()
        full_metadata["category"] = category
        
        data = {
            "content": content,
            "category": category,
            "embedding": embedding,
            "metadata": full_metadata
        }
        self.client.table("knowledge_base").insert(data).execute()