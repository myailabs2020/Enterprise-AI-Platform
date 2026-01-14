import pytest
from cortex_memory.src.skills.librarian import Librarian
from cortex_memory.src.skills.retriever import ContextRetriever
from cortex_memory.src.engine.vector_db import VectorDB

class TestEnterpriseMemory:
    
    def setup_method(self):
        self.librarian = Librarian()
        self.retriever = ContextRetriever()
        self.db = VectorDB()

    def test_scoped_retrieval(self):
        # 1. Ingest Conflicting Rules
        # HR Rule: "Deployments happen on Fridays."
        self.librarian.learn_new_rule("Deployments happen on Fridays.", category="HR")
        # Eng Rule: "NEVER deploy on Fridays."
        self.librarian.learn_new_rule("NEVER deploy on Fridays.", category="Engineering")
        
        # 2. Retrieve as Engineering Agent
        query = "When should we deploy?"
        
        # We expect the Engineering rule to be prioritized or isolated if we filter correctly
        # Currently the ContextRetriever fetches global + role. 
        # Let's verify role specificity.
        
        context_eng = self.retriever.assemble_context(query, agent_role="Engineering")
        
        print(f"\n🛠️ Engineering Context:\n{context_eng}")
        
        assert "NEVER deploy" in context_eng, "Engineering context missing specific rule"
        # Ideally, strict filtering might exclude HR, but RAG usually allows broad context.
        # Let's ensure the specific rule is present.

    def test_project_isolation(self):
        # 1. Add memory for Project X
        self.librarian.memorize_experience(
            "Fix login bug", "Updated auth.py", 
            {"project_id": "proj_X", "agent": "dev"}
        )
        
        # 2. Add memory for Project Y
        self.librarian.memorize_experience(
            "Fix login bug", "Updated login.js", 
            {"project_id": "proj_Y", "agent": "dev"}
        )
        
        # 3. Search scoped to Project X
        context_x = self.retriever.assemble_context("Fix login bug", project_id="proj_X")
        
        print(f"\n📂 Project X Context:\n{context_x}")
        
        assert "auth.py" in context_x
        assert "login.js" not in context_x, "Data Leakage! Project Y memory appeared in Project X context."