import os
from typing import Optional
from supabase import create_client
from cachetools import TTLCache, cached
from pydantic import BaseModel

# Use settings from previous phases or simple env vars
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

class PromptConfig(BaseModel):
    agent_name: str
    system_prompt: str
    version: str

class PromptManager:
    def __init__(self):
        self.client = create_client(SUPABASE_URL, SUPABASE_KEY)
        # Cache prompts for 5 minutes
        self.cache = TTLCache(maxsize=50, ttl=300)

    def _fetch_from_db(self, agent_name: str) -> Optional[PromptConfig]:
        """Internal DB fetcher"""
        try:
            res = self.client.table("prompt_registry")\
                .select("*")\
                .eq("agent_name", agent_name)\
                .eq("is_active", True)\
                .order("created_at", desc=True)\
                .limit(1)\
                .execute()
            
            if res.data:
                row = res.data[0]
                return PromptConfig(
                    agent_name=row['agent_name'],
                    system_prompt=row['system_prompt'],
                    version=f"{row['version_major']}.{row['version_minor']}"
                )
            return None
        except Exception as e:
            print(f"❌ DB Prompt Fetch Error: {e}")
            return None

    def get_system_prompt(self, agent_name: str) -> str:
        """
        Public API: Get the active system prompt.
        Uses Cache -> DB -> Fallback.
        """
        # Check Cache
        if agent_name in self.cache:
            return self.cache[agent_name].system_prompt
            
        # Check DB
        config = self._fetch_from_db(agent_name)
        if config:
            self.cache[agent_name] = config
            return config.system_prompt
            
        # Fallback (Hardcoded Safety)
        defaults = {
            "developer": "You are a developer.",
            "router": "Route to: general."
        }
        return defaults.get(agent_name, "You are a helpful assistant.")

    def update_prompt(self, agent_name: str, new_prompt: str):
        """
        Updates a prompt (Sets old active=false, inserts new active).
        """
        # 1. Deactivate old
        self.client.table("prompt_registry")\
            .update({"is_active": False})\
            .eq("agent_name", agent_name)\
            .execute()
            
        # 2. Insert new
        self.client.table("prompt_registry").insert({
            "agent_name": agent_name,
            "system_prompt": new_prompt,
            "is_active": True,
            "version_major": 1, # Logic to increment version omitted for brevity
            "version_minor": 1
        }).execute()
        
        # 3. Clear Cache
        if agent_name in self.cache:
            del self.cache[agent_name]