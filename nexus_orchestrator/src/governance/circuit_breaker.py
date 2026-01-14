from cachetools import TTLCache
from supabase import create_client
from genesis_core.config.settings import settings
from genesis_core.src.utils.logger import get_logger

logger = get_logger("CircuitBreaker")

class BudgetExceededError(Exception):
    pass

class CircuitBreaker:
    def __init__(self):
        self.client = create_client(settings.supabase_url, settings.supabase_key)
        # Cache budget State for 60 seconds per project
        self.spend_cache = TTLCache(maxsize=100, ttl=60)

    def check_budget(self, project_id: str = "general"):
        """
        Cached Budget Check.
        """
        # Return cached result if valid (False = Blocked, True = Allowed)
        if project_id in self.spend_cache:
            if not self.spend_cache[project_id]:
                raise BudgetExceededError(f"Budget limit reached (Cached) for {project_id}")
            return True

        # Database Lookup
        try:
            # 1. Get Limit
            res = self.client.table("project_budgets").select("daily_limit_usd").eq("project_id", project_id).execute()
            limit = res.data[0]['daily_limit_usd'] if res.data else 1.0
            
            # 2. Get Spend
            spend_res = self.client.rpc("check_daily_spend", {"target_project": project_id}).execute()
            current_spend = spend_res.data or 0.0
            
            is_allowed = current_spend < limit
            
            # Update Cache
            self.spend_cache[project_id] = is_allowed
            
            if not is_allowed:
                logger.critical(f"🛑 Budget Exceeded: {project_id} (${current_spend}/${limit})")
                raise BudgetExceededError(f"Daily limit of ${limit} reached.")
                
            return True
            
        except Exception as e:
            # Fail Open or Closed? Enterprise usually Fails Open for reliability unless strictly financial.
            # Here we Fail Closed for safety.
            logger.error(f"Governance Check Failed: {e}")
            raise e