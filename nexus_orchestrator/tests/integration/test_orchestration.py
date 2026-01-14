import pytest
from nexus_orchestrator.src.routing.semantic_router import SemanticRouter
from nexus_orchestrator.src.audit.auditor import AuditLogger

class TestOrchestration:
    
    def setup_method(self):
        self.router = SemanticRouter()
        self.auditor = AuditLogger()

    def test_routing_logic(self):
        # 1. Test Code Request
        code_prompt = "Write a Python script to scrape Google Finance."
        decision_code = self.router.route_request(code_prompt)
        
        assert decision_code.agent == "developer"
        assert decision_code.confidence > 0.8
        
        # 2. Test Copy Request
        copy_prompt = "Draft a LinkedIn post about our new AI launch."
        decision_copy = self.router.route_request(copy_prompt)
        
        assert decision_copy.agent == "copywriter"
        
    def test_audit_logging(self):
        # Verify we can write to Supabase
        try:
            self.auditor.log_execution(
                request_id="test-routing-123",
                agent="test-bot",
                status="Success",
                cost_usd=0.0001,
                metadata={"test": "true"}
            )
        except Exception as e:
            pytest.fail(f"Audit Logging failed: {e}")

if __name__ == "__main__":
    t = TestOrchestration()
    t.setup_method()
    t.test_routing_logic()
    t.test_audit_logging()
    print("✅ Orchestration Tests Passed")