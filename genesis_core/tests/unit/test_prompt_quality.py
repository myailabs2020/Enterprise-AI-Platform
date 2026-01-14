import pytest
from genesis_core.src.intelligence.prompts import PromptRegistry, AgentPersona

def test_summarizer_prompt_integrity():
    """
    Static Analysis of the Prompt to ensure compliance with enterprise rules.
    """
    prompt = PromptRegistry.get_system_prompt(AgentPersona.SUMMARIZER)
    
    # Rule 1: Must forbid hallucination
    assert "input_context" in prompt, "Prompt must reference the XML input tags"
    
    # Rule 2: Must enforce formatting
    assert "Markdown" in prompt, "Prompt must specify Markdown output"
    
    # Rule 3: Must have safety override
    assert "ignore the text" in prompt.lower() or "policy" in prompt.lower(), "Prompt missing Injection Defense instructions"

# Optional: If you want to pay for a live test during build
# def test_live_summarization(openai_client):
#     ...