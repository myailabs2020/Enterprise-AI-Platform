from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # App Config
    env: str = Field("development", pattern="^(development|staging|production)$")
    
    # Supabase (The Brain)
    supabase_url: str
    supabase_key: str
    supabase_db_connection_string: str = Field(..., description="Postgres connection string for migrations")
    supabase_pool_string: str = Field(None, description="Transaction Pool (6543) for Application Logic")

    
    # Notion (The Interface)
    notion_token: str
    notion_parent_page_id: str

    # Orchestrator
    n8n_user: str
    n8n_pass: str
    n8n_host: str = "localhost"
    n8n_encryption_key: str = Field(..., description="Fixed key to decrypt n8n credentials")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()