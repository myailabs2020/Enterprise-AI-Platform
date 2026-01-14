import os
from typing import Dict
from genesis_core.config.settings import settings

class ObservabilityConfig:
    """
    Central configuration for LLM Tracing.
    Supports switching between Direct OpenAI, Helicone, or Langfuse.
    """
    
    @staticmethod
    def get_client_config() -> Dict[str, str]:
        """
        Returns the Base URL and Headers required for the configured provider.
        """
        provider = os.getenv("OBSERVABILITY_PROVIDER", "direct").lower()
        api_key = settings.openai_api_key
        
        if provider == "helicone":
            # Helicone acts as a proxy
            return {
                "base_url": "https://oai.helicone.ai/v1",
                "api_key": api_key,
                "default_headers": {
                    "Helicone-Auth": f"Bearer {os.getenv('HELICONE_API_KEY')}",
                    "Helicone-Cache-Enabled": "true" # Save costs on repeated queries
                }
            }
        
        elif provider == "langfuse":
             return {
                "base_url": "https://cloud.langfuse.com/openai", # Example Base URL
                "api_key": api_key,
                "default_headers": {
                     # Langfuse specific headers usually handled by SDK, 
                     # but proxy pattern works similarly
                }
            }
            
        # Default: Direct to OpenAI
        return {
            "base_url": "https://api.openai.com/v1",
            "api_key": api_key,
            "default_headers": {}
        }
    

import uuid
from contextvars import ContextVar

# Async context variable to hold trace_id across functions
_trace_id_ctx = ContextVar("trace_id", default=None)

class TraceContext:
    @staticmethod
    def set_trace_id(tid: str = None):
        if not tid:
            tid = str(uuid.uuid4())
        token = _trace_id_ctx.set(tid)
        return tid

    @staticmethod
    def get_trace_id():
        return _trace_id_ctx.get() or "no-trace-id"