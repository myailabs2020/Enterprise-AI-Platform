import time
from genesis_core.config.settings import settings
from supabase import create_client

class AuditLogger:
    def __init__(self):
        self.client = create_client(settings.supabase_url, settings.supabase_key)

    def log_execution(self, request_id: str, agent: str, status: str, cost: float, metadata: dict = None):
        """
        Async-safe logging to Supabase.
        """
        payload = {
            "request_id": request_id,
            "agent_name": agent,
            "status": status,
            "cost_usd": cost,
            "metadata": metadata or {},
            "created_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        }
        
        # Fire and forget (in production, use a queue)
        self.client.table("agent_logs").insert(payload).execute()