import pytest
from cortex_memory.src.skills.librarian import Librarian
from cortex_memory.src.skills.retriever import ContextRetriever

class TestBrainActivation:
    
    def setup_method(self):
        self.librarian = Librarian()
        self.retriever = ContextRetriever()

    def test_learning_loop(self):
        # 1. Teach the AI a specific, unique rule
        unique_rule = "PROTOCOL-778: Always start summaries with the word 'Greetings'."
        self.librarian.learn_new_rule(unique_rule, category="Test Protocol")
        
        # 2. Query the Brain
        query = "Summarize this document for me."
        context = self.retriever.assemble_context(query)
        
        # 3. Verify Retrieval
        print(f"\n🧠 Retrieved Context:\n{context}")
        assert "PROTOCOL-778" in context, "Brain failed to recall the newly learned rule."

    def test_feedback_loop(self):
        # 1. Store a past success
        req = "Write a python function to add numbers"
        res = "def add(a,b): return a+b"
        self.librarian.memorize_experience(req, res, {"agent": "coder"})
        
        # 2. Query with similar intent
        query = "I need a python script for math"
        context = self.retriever.assemble_context(query)
        
        # 3. Verify Episodic Memory
        print(f"\n🧠 Retrieved Past Work:\n{context}")
        assert "def add(a,b)" in context, "Brain failed to recall past code snippet."

if __name__ == "__main__":
    # Manual run for debugging
    t = TestBrainActivation()
    t.setup_method()
    try:
        t.test_learning_loop()
        print("✅ Rule Learning Passed")
        t.test_feedback_loop()
        print("✅ Feedback Loop Passed")
    except Exception as e:
        print(f"❌ Failed: {e}")