import pytest
import asyncio
from cortex_memory.src.skills.librarian import Librarian
from cortex_memory.src.skills.retriever import ContextRetriever
from cortex_memory.src.schemas import KnowledgeMetadata

@pytest.mark.asyncio
async def test_pii_and_expansion():
    lib = Librarian()
    ret = ContextRetriever()
    
    # 1. Ingest Sensitive Data
    sensitive_rule = "Contact admin@company.com or 555-0199 for access keys: sk-1234567890abcdef1234567890abcdef."
    meta = KnowledgeMetadata(source="manual", author_id="admin", hash="temp")
    
    await lib.learn_new_rule(sensitive_rule, category="Security", metadata=meta)
    
    # 2. Verify Scrubbing in DB (Indirectly via Retrieval)
    # We search for "access keys"
    context = await ret.assemble_context("How do I get access keys?")
    
    print(f"\n🛡️ Scrubbed Context:\n{context}")
    
    assert "admin@company.com" not in context
    assert "[EMAIL_REDACTED]" in context
    assert "sk-12345" not in context
    
    # 3. Verify Expansion
    # We ask "keys?" (very short). 
    # The expander should turn this into "How do I obtain API access keys..." which matches the rule.
    context_short = await ret.assemble_context("keys?")
    assert "[API_KEY_REDACTED]" in context_short or "Security" in context_short, "Query expansion failed to find the rule."

if __name__ == "__main__":
    asyncio.run(test_pii_and_expansion())