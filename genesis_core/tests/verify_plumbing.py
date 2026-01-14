import os
import pytest
from supabase import create_client, Client
from dotenv import load_dotenv

# Load env variables
load_dotenv()

def test_supabase_connection():
    """
    Goal: Verify we can write to and read from the database.
    This confirms Networking + Credentials + RLS Policies.
    """
    url: str = os.environ.get("SUPABASE_URL")
    key: str = os.environ.get("SUPABASE_KEY")
    
    if not url or not key:
        pytest.fail("❌ Supabase Credentials missing in .env")

    supabase: Client = create_client(url, key)

    # 1. Attempt Insert
    data = {
        "agent_name": "Test_Bot_Probe",
        "status": "Connectivity Check",
        "cost_usd": 0.0,
        "error_message": "None"
    }
    
    try:
        response = supabase.table("agent_logs").insert(data).execute()
        assert len(response.data) > 0
        print("\n✅ Supabase Write Success")
    except Exception as e:
        pytest.fail(f"❌ Supabase Write Failed: {str(e)}")

    # 2. Attempt Read
    try:
        read_response = supabase.table("agent_logs").select("*").limit(1).execute()
        assert len(read_response.data) > 0
        print("✅ Supabase Read Success")
    except Exception as e:
        pytest.fail(f"❌ Supabase Read Failed: {str(e)}")

if __name__ == "__main__":
    # Simple manual run wrapper
    print("🔍 Starting Plumbing Verification...")
    try:
        test_supabase_connection()
        print("🎉 ALL SYSTEMS GO. Infrastructure is ready for Phase 2.")
    except Exception as e:
        print(f"💀 System Check Failed: {e}")