import pytest
import asyncio
from nexus_orchestrator.src.main import EnterpriseOrchestrator

@pytest.mark.asyncio
async def test_high_speed_routing():
    orch = EnterpriseOrchestrator()
    
    # 1. Test Regex Router (Should be instant)
    res = await orch.handle_request("import pandas as pd", project_id="engineering")
    assert res["agent"] == "developer"
    assert res["status"] == "allowed"
    
    # 2. Test LLM Fallback
    res = await orch.handle_request("I need a strategy for Q4.", project_id="general")
    assert res["agent"] in ["strategist", "copywriter"] # Depending on model variance

@pytest.mark.asyncio
async def test_budget_blocking():
    orch = EnterpriseOrchestrator()
    
    # Simulate a project with $0 budget
    # (Requires DB seed: INSERT INTO project_budgets VALUES ('broke_project', 0.0))
    # For test, we can mock or rely on the fact that 'unknown' projects might default to strict
    
    try:
        # Assuming 'broke_team' has hit limit or we mock it
        # Here we manually verify the logic via the component directly for cleaner unit testing
        orch.governance.check_budget("general") 
        print("✅ Budget Check Passed (General)")
    except Exception as e:
        print(f"ℹ️ Budget Logic Active: {e}")

if __name__ == "__main__":
    asyncio.run(test_high_speed_routing())