import hashlib
from cortex_memory.src.engine.embedder import EmbeddingEngine
from cortex_memory.src.engine.vector_db import VectorDB
from cortex_memory.src.utils.text_splitter import TextSplitter
from genesis_core.src.utils.logger import get_logger
from cortex_memory.src.utils.pii_scrubber import PIIScrubber

logger = get_logger("Librarian")



class Librarian:
    """
    Responsible for ingesting knowledge and learning from past work.
    """
    def __init__(self):
        self.embedder = EmbeddingEngine()
        self.db = VectorDB()
        self.splitter = TextSplitter(chunk_size=600, overlap=100)
        self.scrubber = PIIScrubber()

    def _generate_hash(self, text: str) -> str:
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    async def learn_new_rule(self, rule_content: str, category: str = "General", metadata: dict = None):
        """
        Ingest with Chunking and Deduplication.
        """
        clean_content = self.scrubber.scrub(rule_content)

        # 1. OPTIMIZATION: Check Hash to prevent Duplicates
        content_hash = self._generate_hash(clean_content)
        
        # Check if we already have this exact content (requires DB lookup)
        # Note: We are using metadata field 'hash' to track this.
        existing = self.db.client.table("knowledge_base")\
            .select("id")\
            .contains("metadata", {"hash": content_hash})\
            .execute()
            
        if existing.data:
            logger.info(f"Skipping duplicate rule: {category}")
            return False

        # 2. OPTIMIZATION: Smart Chunking
        chunks = self.splitter.split_text(rule_content)
        logger.info(f"Splitting rule into {len(chunks)} chunks.")

        for i, chunk in enumerate(chunks):
            # 3. OPTIMIZATION: Async Embedding
            vector = await self.embedder.get_embedding_async(chunk)
            
            # Enrich metadata
            full_metadata = metadata or {}
            full_metadata["hash"] = content_hash
            full_metadata["chunk_index"] = i
            full_metadata["total_chunks"] = len(chunks)
            
            self.db.upsert_knowledge(chunk, category, vector, full_metadata)
            
        return True

    
    async def memorize_experience(self, request_brief: str, final_result: str, metadata: dict):
        # Similar deduplication logic can apply here based on request_id
        req_id = metadata.get("request_id")
        if req_id:
             existing = self.db.client.table("past_work")\
                .select("id")\
                .contains("metadata", {"request_id": req_id})\
                .execute()
             if existing.data:
                 logger.info(f"Duplicate memory for Request {req_id}")
                 return False

        vector = await self.embedder.get_embedding_async(request_brief)
        self.db.upsert_memory(request_brief, final_result, metadata, vector)
        return True