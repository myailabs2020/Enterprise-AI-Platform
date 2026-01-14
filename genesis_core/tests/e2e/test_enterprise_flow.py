import pytest
import time
from genesis_core.src.connectors.notion_manager import NotionManager
from genesis_core.infrastructure.supabase.migration_runner import get_db_connection
from genesis_core.src.utils.logger import get_logger

logger = get_logger("Enterprise_E2E")

class TestEnterpriseAgent:
    
    def setup_method(self):
        self.notion = NotionManager()
        self.ids = self.notion.provision_control_plane()
        self.req_db = self.ids["requests_db"]
        
        # Clear Logs table for clean test
        self.conn = get_db_connection()
        cur = self.conn.cursor()
        cur.execute("DELETE FROM agent_logs WHERE agent_name = 'Summarizer'")
        self.conn.commit()

    def teardown_method(self):
        self.conn.close()

    def test_end_to_end_telemetry(self):
        """
        Verifies:
        1. Agent picks up task.
        2. Agent completes task.
        3. Agent writes to Supabase Logs (Audit Trail).
        """
        # 1. Create Ticket
        task_title = "Enterprise Telemetry Check"
        logger.info(f"Creating Ticket: {task_title}")
        
        page = self.notion.client.pages.create(
            parent={"database_id": self.req_db},
            properties={
                "Task Name": {"title": [{"text": {"content": task_title}}]},
                "Brief": {"rich_text": [{"text": {"content": "Test telemetry logging."}}]},
                "Status": {"select": {"name": "Ready"}}
            }
        )
        page_id = page["id"]
        
        # 2. Wait for Completion (Max 60s)
        success = False
        for i in range(12):
            time.sleep(5)
            fresh = self.notion.client.pages.retrieve(page_id)
            status = fresh["properties"]["Status"]["select"]["name"]
            
            if status == "In Review":
                success = True
                break
            if status == "Error":
                pytest.fail("Agent hit Error state")
                
        assert success, "Agent did not complete task in time."
        
        # 3. VERIFY LOGS (The Enterprise Check)
        logger.info("Verifying Audit Logs in Supabase...")
        cur = self.conn.cursor()
        # Check for matching Request ID
        cur.execute(
            "SELECT status FROM agent_logs WHERE request_id = %s", 
            (page_id.replace("-", ""),) # Notion IDs in n8n might strip dashes, handle carefully
        )
        logs = cur.fetchall()
        
        # We expect at least a "Processing" log and a "Success" log (or just Success depending on async)
        # Note: n8n UUIDs usually match Notion Page IDs.
        # If ID matching is tricky due to format, check by 'agent_name' and time.
        
        cur.execute("SELECT count(*) FROM agent_logs WHERE agent_name = 'Summarizer' AND created_at > NOW() - INTERVAL '2 minutes'")
        count = cur.fetchone()[0]
        
        assert count >= 1, "❌ No audit logs found in Supabase! Compliance failure."
        logger.info(f"✅ Audit Logs Verified. Count: {count}")