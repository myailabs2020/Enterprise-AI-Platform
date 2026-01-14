import json
from openai import OpenAI
from pydantic import BaseModel
from typing import Literal
from nexus_orchestrator.src.observability.tracer import ObservabilityConfig
from genesis_core.src.utils.logger import get_logger
from openai import APIError

logger = get_logger("SemanticRouter")

class RoutingDecision(BaseModel):
    agent: Literal["developer", "copywriter", "strategist", "general"]
    confidence: float
    reasoning: str

class SemanticRouter:
    def __init__(self):
        config = ObservabilityConfig.get_client_config()
        self.client = OpenAI(
            api_key=config["api_key"],
            base_url=config["base_url"],
            default_headers=config["default_headers"]
        )

         
    def route_request(self, user_prompt: str) -> RoutingDecision:
        # Define providers (In prod, move to settings)
        providers = [
            {"name": "primary", "model": "gpt-4o-mini", "client": self.client},
            # {"name": "backup", "model": "claude-3-haiku", "client": self.anthropic_client} # Example
        ]
        system_prompt = (
            "You are the Dispatcher for an Enterprise AI System.\n"
            "Analyze the user's request and map it to the best Agent:\n"
            "- 'developer': Code generation, bug fixes, SQL, technical architecture.\n"
            "- 'copywriter': Blog posts, emails, marketing copy, editing.\n"
            "- 'strategist': Planning, analysis, decision frameworks.\n"
            "- 'general': Simple greetings or unclear requests.\n"
            "Output JSON matching the schema: {agent, confidence, reasoning}."
        )

        for provider in providers:
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini", # Cheap, fast model for routing
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.0
                )
                
                content = response.choices[0].message.content
                data = json.loads(content)
                decision = RoutingDecision(**data)
                
                logger.info(f"Routed to [{decision.agent}] (Conf: {decision.confidence})")
                return decision
                
            except APIError as e:
                logger.warning(f"⚠️ Provider {provider['name']} failed: {e}. Switching...")
                continue
        
        # Final Fallback if all AI fails
        logger.critical("🔥 All AI Providers Failed. Defaulting to General.")
        return RoutingDecision(agent="general", confidence=0.0, reasoning="System Outage Fallback")