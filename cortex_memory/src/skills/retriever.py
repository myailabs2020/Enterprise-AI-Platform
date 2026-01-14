from typing import Optional, Dict
from cortex_memory.src.engine.embedder import EmbeddingEngine
from cortex_memory.src.engine.vector_db import VectorDB
from genesis_core.src.utils.logger import get_logger
from openai import AsyncOpenAI
from genesis_core.config.settings import settings

logger = get_logger("Retriever")

class ContextRetriever:
    def __init__(self):
        self.embedder = EmbeddingEngine()
        self.db = VectorDB()
        self.llm_client = AsyncOpenAI(api_key=settings.openai_api_key)


    async def _expand_query(self, user_query: str) -> str:
        """
        Transforms a short/vague query into a detailed semantic search query.
        """
        # If query is long enough, don't expand
        if len(user_query.split()) > 10:
            return user_query

        sys_msg = "You are a Search Optimizer. Generate a single, detailed sentence that expands the user's intent to include technical synonyms and context. Output ONLY the sentence."
        
        try:
            response = await self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": user_query}
                ],
                temperature=0.3
            )
            expanded = response.choices[0].message.content
            logger.info(f"Query Expanded: '{user_query}' -> '{expanded}'")
            return expanded
        except Exception:
            return user_query

    async def assemble_context(self, user_query: str, agent_role: str = "general", project_id: Optional[str] = None) -> str:
        """
        Dynamic Context Construction based on Role and Project Scope.
        """
        logger.info(f"Assembling Context for [{agent_role}] in project [{project_id}]")
        search_query = await self._expand_query(user_query)
        vector = self.embedder.get_embedding(search_query)
        
        # 1. Scope the Filters
        # Rules: "General" applies to everyone. "Role-specific" applies to Role.
        # We can't do OR logic easily in simple JSONB containment, so we fetch generic rules + role rules.
        
        # A. Fetch SOPs (Global Rules)
        # We assume empty filter means global
        global_rules = self.db.search_knowledge(vector, filter={"category": "Global"}, threshold=0.45, limit=2)
        
        # B. Fetch Role-Specific SOPs
        role_rules = []
        if agent_role != "general":
            role_rules = self.db.search_knowledge(vector, filter={"category": agent_role.capitalize()}, threshold=0.45, limit=3)
            
        # C. Fetch Past Work (Scoped to Project to reduce noise)
        mem_filter = {}
        if project_id:
            mem_filter["project_id"] = project_id
            
        memories = self.db.search_memories(vector, filter=mem_filter, threshold=0.6, limit=2)

        # 2. Format Output
        context_parts = []
        
        if global_rules or role_rules:
            context_parts.append("### 📜 Corporate Guidelines:")
            unique_rules = {r['content'] for r in global_rules + role_rules} # Deduplicate
            for r in unique_rules:
                context_parts.append(f"- {r}")
        
        if memories:
            context_parts.append(f"\n### 🧠 Relevant Past Work (Project: {project_id or 'All'}):")
            for m in memories:
                preview = m.get('request_context', '')[:60]
                output = m['final_output'].replace("\n", " ")[:200]
                context_parts.append(f"- [Task: {preview}...] -> Result: {output}...")
                
        return "\n".join(context_parts)