import os
import time
from contextlib import asynccontextmanager
from collections import defaultdict
from typing import Optional

from fastapi import FastAPI, HTTPException, Header, Depends, Request, Response
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

from nexus_orchestrator.src.main import EnterpriseOrchestrator
from nexus_orchestrator.src.governance.circuit_breaker import BudgetExceededError
from genesis_core.src.utils.logger import get_logger

logger = get_logger("OrchestratorAPI")

# --- Configuration ---
API_SECRET = os.getenv("NEXUS_API_KEY", "change-me-in-production")
RATE_LIMIT_LIMIT = 100  # Requests
RATE_LIMIT_WINDOW = 60  # Seconds

# --- Singleton State ---
orchestrator: Optional[EnterpriseOrchestrator] = None

# --- Middleware: Rate Limiting ---
class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.request_counts = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        # Identify client by API Key or IP
        client_id = request.headers.get("x-api-key") or request.client.host
        now = time.time()
        
        # Clean up old history
        history = self.request_counts[client_id]
        history = [t for t in history if t > now - RATE_LIMIT_WINDOW]
        
        # Check Limit
        if len(history) >= RATE_LIMIT_LIMIT:
            logger.warning(f"🚫 Rate Limit Exceeded for {client_id}")
            return Response(content="Too Many Requests", status_code=429)
        
        # Record this request
        history.append(now)
        self.request_counts[client_id] = history
        
        return await call_next(request)

# --- Lifecycle Management ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    logger.info("⚡ Starting Nexus Orchestrator Service...")
    # Initialize heavy components (DB connections, Caches)
    orchestrator = EnterpriseOrchestrator()
    yield
    logger.info("🛑 Shutting down Service...")

# --- App Definition ---
app = FastAPI(title="Nexus Orchestrator", version="1.0.0", lifespan=lifespan)
app.add_middleware(RateLimitMiddleware)

# --- Security ---
async def verify_token(x_api_key: str = Header(...)):
    if x_api_key != API_SECRET:
        raise HTTPException(status_code=401, detail="Invalid API Key")

# --- Data Models ---
class RouteRequest(BaseModel):
    user_input: str
    project_id: str = "general"
    trace_id: Optional[str] = None
    simulation_mode: bool = False  # OPTIMIZATION: Dry Run

class RouteResponse(BaseModel):
    trace_id: str
    agent: str
    confidence: float
    status: str
    error: Optional[str] = None
    meta: Optional[str] = None

class FeedbackRequest(BaseModel):
    trace_id: str
    correct_agent: str
    was_correct: bool

# --- Endpoints ---

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "Nexus Orchestrator"}

@app.post("/route", response_model=RouteResponse, dependencies=[Depends(verify_token)])
async def route_task(req: RouteRequest):
    """
    Core Routing Endpoint.
    Handles Budget Checks, Hybrid Routing, and Audit Logging.
    """
    try:
        result = await orchestrator.handle_request(
            user_input=req.user_input,
            project_id=req.project_id,
            trace_id=req.trace_id,
            simulation_mode=req.simulation_mode
        )
        
        if result.get("status") == "blocked":
            raise HTTPException(status_code=402, detail=result.get("error"))
            
        return RouteResponse(**result)

    except BudgetExceededError as e:
        raise HTTPException(status_code=402, detail=str(e))
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Internal Orchestrator Error")

@app.post("/feedback", dependencies=[Depends(verify_token)])
async def ingest_feedback(req: FeedbackRequest):
    """
    Optimization: Feedback Loop.
    Ingests corrections to improve future semantic caching.
    """
    logger.info(f"Feedback received for {req.trace_id}: Correct? {req.was_correct}")
    
    # Log correction
    orchestrator.auditor.log_execution(
        request_id=req.trace_id,
        agent="HumanFeedback",
        status="Correction",
        cost_usd=0.0,
        metadata={"correct_agent": req.correct_agent, "was_correct": req.was_correct}
    )
    
    if not req.was_correct:
        # In a full implementation, this would trigger:
        # orchestrator.router.invalidate_cache(req.trace_id)
        logger.info("⚠️ Marked trace for Cache Invalidation/Fine-Tuning")
        
    return {"status": "accepted"}

@app.post("/system/prune", dependencies=[Depends(verify_token)])
async def trigger_pruning():
    """
    Optimization: Automated Maintenance.
    Triggers DB cleanup of old logs and stale cache.
    """
    try:
        # Execute the SQL function defined in Migration 006
        orchestrator.auditor.client.rpc("prune_system_logs").execute()
        logger.info("🧹 System Logs & Cache Pruned")
        return {"status": "success", "message": "Old logs deleted"}
    except Exception as e:
        logger.error(f"Pruning failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))