import re
from typing import List, Optional, Pattern
from cachetools import TTLCache, cached
from supabase import create_client
from nexus_orchestrator.src.routing.semantic_router import SemanticRouter, RoutingDecision
from genesis_core.config.settings import settings
from genesis_core.src.utils.logger import get_logger
from cortex_memory.src.engine.embedder import EmbeddingEngine

logger = get_logger("HybridRouter")

class HybridRouter:
    def __init__(self):
        self.llm_router = SemanticRouter()
        self.client = create_client(settings.supabase_url, settings.supabase_key)
        # Cache compiled regex for 5 minutes
        self.rules_cache = TTLCache(maxsize=1, ttl=300)
        self.embedder = EmbeddingEngine()
        
    async def _check_semantic_cache(self, text: str) -> Optional[RoutingDecision]:
        """
        OPTIMIZATION: Check if we've routed similar intent before.
        """
        try:
            vector = await self.embedder.get_embedding_async(text)
            
            # RPC Call
            res = self.client.rpc("match_router_cache", {
                "query_embedding": vector,
                "match_threshold": 0.92, # Very high threshold for safety
                "match_count": 1
            }).execute()
            
            if res.data:
                match = res.data[0]
                logger.info(f"🧠 Semantic Cache Hit ({match['similarity']:.2f}) -> {match['decision_agent']}")
                return RoutingDecision(
                    agent=match['decision_agent'],
                    confidence=match['decision_confidence'],
                    reasoning=f"Cached Decision (Sim: {match['similarity']:.2f})"
                )
            return None
        except Exception:
            return None

    async def _save_to_cache(self, text: str, decision: RoutingDecision):
        """
        Fire-and-forget save.
        """
        try:
            vector = await self.embedder.get_embedding_async(text)
            self.client.table("router_cache").insert({
                "query_embedding": vector,
                "decision_agent": decision.agent,
                "decision_confidence": decision.confidence
            }).execute()
        except Exception as e:
            logger.warning(f"Failed to update cache: {e}")

    def _fetch_rules(self) -> List[tuple]:
        """
        Fetch active rules from DB. Cached via TTLCache logic wrapper below.
        """
        if "rules" in self.rules_cache:
            return self.rules_cache["rules"]

        logger.info("🔄 Refreshing Routing Rules from DB...")
        res = self.client.table("routing_rules")\
            .select("agent_name, pattern")\
            .eq("is_active", True)\
            .order("priority", desc=True)\
            .execute()
        
        compiled_rules = []
        for r in res.data:
            try:
                # Pre-compile regex for performance
                pattern = re.compile(r['pattern'], re.IGNORECASE)
                compiled_rules.append((r['agent_name'], pattern))
            except re.error:
                logger.error(f"Invalid Regex in DB: {r['pattern']}")

        self.rules_cache["rules"] = compiled_rules
        return compiled_rules

    async def route(self, text: str) -> RoutingDecision:
        """
        Dynamic Regex Cascade -> LLM Fallback
        """
        # 1. Dynamic Regex Check
        rules = self._fetch_rules()
        
        for agent_name, pattern in rules:
            if pattern.search(text):
                logger.info(f"⚡ Fast Route (Dynamic Regex) -> {agent_name}")
                return RoutingDecision(agent=agent_name, confidence=1.0, reasoning="Matched DB Rule")
            
        cached_decision = await self._check_semantic_cache(text)
        if cached_decision:
            return cached_decision

        # 3. LLM Fallback (Slowest)
        decision = self.llm_router.route_request(text)
        
        # Save for next time
        if decision.confidence > 0.8:
            await self._save_to_cache(text, decision)
            
        return decision