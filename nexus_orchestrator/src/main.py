import asyncio
from nexus_orchestrator.src.routing.hybrid_router import HybridRouter
from nexus_orchestrator.src.governance.circuit_breaker import CircuitBreaker, BudgetExceededError
from nexus_orchestrator.src.audit.auditor import AuditLogger
from nexus_orchestrator.src.observability.trace_context import TraceContext
import asyncio

class EnterpriseOrchestrator:
    def __init__(self):
        self.router = HybridRouter()
        self.governance = CircuitBreaker()
        self.auditor = AuditLogger()

    async def handle_request(self, user_input: str, project_id: str = "general", trace_id: str = None):
        """
        The Main Pipeline:
        Trace -> Budget Check -> Route -> (Return Decision to n8n)
        """
        # 1. Start Trace
        tid = TraceContext.set_trace_id(trace_id)
        
        try:
            budget_task = asyncio.create_task(self._check_budget_wrapper(project_id))
            routing_task = asyncio.create_task(self.router.route(user_input))
            
            # Wait for both
            _, decision = await asyncio.gather(budget_task, routing_task)

            # 4. Audit (Decision Log)
            self.auditor.log_execution(
                request_id=tid,
                agent="Orchestrator",
                status="Routed",
                cost_usd=0.0, # Router cost is negligible/internal
                metadata={"decision": decision.agent, "method": decision.reasoning}
            )
            
            return {
                "trace_id": tid,
                "agent": decision.agent,
                "confidence": decision.confidence,
                "status": "allowed"
            }

        except BudgetExceededError as e:
            self.auditor.log_execution(tid, "Orchestrator", "Blocked", 0.0, {"error": str(e)})
            return {"trace_id": tid, "status": "blocked", "error": str(e)}
            
        except Exception as e:
            self.auditor.log_execution(tid, "Orchestrator", "Error", 0.0, {"error": str(e)})
            raise e
        
    async def _check_budget_wrapper(self, project_id):
        """Wrapper to make sync method compatible with asyncio gather"""
        # In a real async app, CircuitBreaker should have an async method
        # Here we simulate or wrap it.
        return self.governance.check_budget(project_id)