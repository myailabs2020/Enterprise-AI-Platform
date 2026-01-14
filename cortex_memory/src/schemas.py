from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal

class MemoryMetadata(BaseModel):
    """
    Strict Schema for what can be stored in the Brain.
    """
    source: Literal["notion", "slack", "email", "manual"]
    project_id: str = "general"
    agent_author: Optional[str] = None
    hash: Optional[str] = None
    chunk_index: int = 0
    
    @field_validator('project_id')
    def project_must_be_lowercase(cls, v):
        return v.lower()

class KnowledgeMetadata(BaseModel):
    """
    Schema for SOPs/Rules
    """
    version: str = "1.0"
    author_id: str
    hash: str
    valid_until: Optional[str] = None