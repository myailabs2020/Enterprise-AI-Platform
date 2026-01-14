from typing import Dict, Optional, Any
from notion_client import Client, APIResponseError
from tenacity import (
    retry, 
    stop_after_attempt, 
    wait_exponential, 
    retry_if_exception_type,
    before_sleep_log
)
from genesis_core.config.settings import settings
from genesis_core.src.utils.logger import get_logger

# Initialize Enterprise JSON Logger
logger = get_logger("NotionManager")

class NotionManager:
    """
    Enterprise connector for Notion.
    Features:
    - Idempotency: Won't create duplicate databases.
    - Resilience: Automatic retries on API timeouts/failures.
    - Observability: Structured logging for all actions.
    """

    def __init__(self):
        try:
            self.client = Client(auth=settings.notion_token)
            self.parent_id = settings.notion_parent_page_id
            # Verify connectivity immediately
            self.client.users.me()
            logger.info("Notion Client Initialized Successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Notion Client: {str(e)}")
            raise e

    @retry(
        retry=retry_if_exception_type(APIResponseError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    def _safe_create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Internal wrapper to handle API flakiness.
        Retries up to 3 times with exponential backoff (4s, 8s, 10s).
        """
        return self.client.databases.create(**payload)

    def _find_database(self, title_query: str) -> Optional[str]:
        """
        Checks if a database with the specific title already exists 
        under the configured Parent Page to prevent duplication.
        """
        try:
            # Search for databases with matching title
            response = self.client.search(
                query=title_query, 
                filter={"property": "object", "value": "database"}
            )
            results = response.get("results", [])

            # Strict Filter: Must match title exactly AND be child of the correct Parent Page
            target_parent = self.parent_id.replace("-", "")
            
            for db in results:
                # Check parent consistency
                parent = db.get("parent", {})
                if parent.get("type") == "page_id":
                    db_parent_id = parent.get("page_id", "").replace("-", "")
                    
                    if db_parent_id == target_parent:
                        # Double check title match (search is fuzzy)
                        db_title = db.get("title", [{}])[0].get("text", {}).get("content", "")
                        if db_title == title_query:
                            return db["id"]
            
            return None
        except Exception as e:
            logger.error(f"Error searching for database '{title_query}': {str(e)}")
            raise e

    def ensure_database(self, title: str, schema: Dict[str, Any]) -> str:
        """
        Idempotent provisioner.
        Returns existing DB ID if found, otherwise creates a new one.
        """
        existing_id = self._find_database(title)
        
        if existing_id:
            logger.info(f"Database exists", extra={"db_title": title, "db_id": existing_id, "action": "skip"})
            return existing_id
        
        logger.info(f"Provisioning new Database", extra={"db_title": title, "action": "create"})
        
        payload = {
            "parent": {"type": "page_id", "page_id": self.parent_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": schema
        }
        
        try:
            db = self._safe_create(payload)
            new_id = db['id']
            logger.info(f"Database Created Successfully", extra={"db_title": title, "db_id": new_id})
            return new_id
        except Exception as e:
            logger.critical(f"Failed to create database {title}", extra={"error": str(e)})
            raise e

    def provision_control_plane(self) -> Dict[str, str]:
        """
        Sets up the core databases required for the AI Platform.
        Returns a dictionary of created Database IDs.
        """
        logger.info("Starting Control Plane Provisioning...")
        
        # 1. Requests Queue (The Input Layer)
        requests_schema = {
            "Task Name": {"title": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "Inbox", "color": "default"},
                        {"name": "Ready", "color": "blue"},
                        {"name": "Processing", "color": "yellow"},
                        {"name": "In Review", "color": "orange"},
                        {"name": "Approved", "color": "green"},
                        {"name": "Rejected", "color": "gray"},
                        {"name": "Error", "color": "red"}
                    ]
                }
            },
            "Agent": {
                "select": {
                    "options": [
                        {"name": "Router", "color": "gray"},
                        {"name": "Strategist", "color": "purple"},
                        {"name": "Developer", "color": "brown"},
                        {"name": "Copywriter", "color": "pink"}
                    ]
                }
            },
            "Brief": {"rich_text": {}},
            "Output": {"rich_text": {}},
            "Feedback": {"rich_text": {}},
            "Error Logs": {"rich_text": {}}
        }
        
        req_id = self.ensure_database("AI Requests Queue", requests_schema)

        # 2. System Logs (The Telemetry Layer)
        logs_schema = {
            "Request ID": {"title": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "Success", "color": "green"}, 
                        {"name": "Fail", "color": "red"}
                    ]
                }
            },
            "Agent Name": {"rich_text": {}},
            "Cost ($)": {"number": {"format": "dollar"}},
            "Timestamp": {"date": {}},
            "Metadata": {"rich_text": {}} # JSON string storage
        }
        
        log_id = self.ensure_database("AI System Logs", logs_schema)

        logger.info("Provisioning Complete", extra={"requests_db": req_id, "logs_db": log_id})
        
        return {
            "requests_db": req_id,
            "logs_db": log_id
        }

if __name__ == "__main__":
    # Smoke Test when running file directly
    try:
        manager = NotionManager()
        ids = manager.provision_control_plane()
        print(f"✅ Provisioning Success: {ids}")
    except Exception as e:
        print(f"❌ Provisioning Failed: {e}")