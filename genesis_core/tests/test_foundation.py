import pytest
from genesis_core.config.settings import settings
from genesis_core.infrastructure.supabase.migration_runner import get_db_connection
from genesis_core.src.connectors.notion_manager import NotionManager

@pytest.fixture
def db_connection():
    conn = get_db_connection()
    yield conn
    conn.close()

def test_environment_config():
    """Verify settings loaded correctly."""
    assert settings.env in ["development", "staging", "production"]
    assert settings.supabase_key is not None

def test_database_schema(db_connection):
    """Verify migrations ran and tables exist."""
    cur = db_connection.cursor()
    cur.execute("SELECT to_regclass('public.knowledge_base');")
    assert cur.fetchone()[0] == 'knowledge_base'
    
    cur.execute("SELECT to_regclass('public.agent_logs');")
    assert cur.fetchone()[0] == 'agent_logs'

def test_notion_connectivity():
    """Verify Notion API is reachable."""
    manager = NotionManager()
    user = manager.client.users.me()
    assert user["object"] == "user"