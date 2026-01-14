import pytest
import time
from genesis_core.infrastructure.supabase.migration_runner import get_db_connection

def test_financial_tracking():
    """
    Verify that the system is recording real dollar amounts, not placeholders.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Check the latest log
    cur.execute("""
        SELECT tokens_used, cost_usd 
        FROM agent_logs 
        WHERE agent_name = 'Summarizer' 
        ORDER BY created_at DESC 
        LIMIT 1
    """)
    row = cur.fetchone()
    
    if not row:
        pytest.skip("No logs found yet. Run the E2E flow first.")
        
    tokens, cost = row
    
    print(f"\n💰 Telemetry Check: Tokens={tokens}, Cost=${cost:.6f}")
    
    assert tokens > 0, "Tokens Used should be > 0"
    assert cost > 0.0, "Cost should be > $0.00"
    assert cost < 0.10, "Cost shouldn't be absurdly high for a summary"
    
    conn.close()