import pytest
import time
from genesis_core.src.connectors.notion_manager import NotionManager
from genesis_core.config.settings import settings
from genesis_core.src.utils.logger import get_logger

logger = get_logger("E2E_Test")

class TestAgentZero:
    """
    Simulates a User Workflow:
    1. User creates a request -> 'Ready'
    2. System (n8n) picks it up.
    3. System processes it.
    4. User checks if Status changed to 'In Review' and 'Output' is filled.
    """
    
    def setup_method(self):
        self.notion = NotionManager()
        # Ensure the DB exists
        ids = self.notion.provision_control_plane()
        self.db_id = ids["requests_db"]

    def test_summarizer_agent_lifecycle(self):
        # 1. Arrange: Create a Task
        task_title = "E2E Test: Summarize this text"
        brief_content = "Enterprise software architecture requires modularity, scalability, and security. We are building a system using Python and n8n."
        
        logger.info("Creating Test Ticket in Notion...")
        
        payload = {
            "parent": {"database_id": self.db_id},
            "properties": {
                "Task Name": {"title": [{"text": {"content": task_title}}]},
                "Brief": {"rich_text": [{"text": {"content": brief_content}}]},
                "Status": {"select": {"name": "Ready"}}, # Triggers the Agent
                "Agent": {"select": {"name": "Strategist"}}
            }
        }
        
        page = self.notion.client.pages.create(**payload)
        page_id = page["id"]
        logger.info(f"Ticket Created. ID: {page_id}. Waiting for Agent...")

        # 2. Act: Wait for Agent Execution (Polling loop)
        # Give n8n up to 60 seconds to pick it up (Polling interval is usually 1 min)
        max_retries = 12
        success = False
        
        for i in range(max_retries):
            time.sleep(5) # Wait 5s
            
            # Fetch latest state
            fresh_page = self.notion.client.pages.retrieve(page_id)
            status = fresh_page["properties"]["Status"]["select"]["name"]
            
            logger.info(f"Poll {i+1}/{max_retries}: Status = {status}")
            
            if status == "In Review":
                # 3. Assert: Check Output
                output_content = fresh_page["properties"]["Output"]["rich_text"]
                assert len(output_content) > 0, "Agent updated status but Output is empty!"
                
                text_result = output_content[0]["text"]["content"]
                logger.info(f"Agent Output received: {text_result}")
                
                assert "Enterprise" in text_result or "software" in text_result
                success = True
                break
            
            if status == "Error":
                error_log = fresh_page["properties"]["Error Logs"]["rich_text"]
                error_msg = error_log[0]["text"]["content"] if error_log else "Unknown"
                pytest.fail(f"Agent reported Error: {error_msg}")

        if not success:
            pytest.fail("Timeout: Agent did not process the ticket within 60 seconds.")

        # Cleanup (Optional)
        # self.notion.client.blocks.delete(block_id=page_id)