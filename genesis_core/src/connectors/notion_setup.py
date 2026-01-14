import os
from notion_client import Client
from dotenv import load_dotenv

class NotionBootstrapper:
    def __init__(self):
        load_dotenv()
        self.notion = Client(auth=os.getenv("NOTION_TOKEN"))
        self.parent_page_id = os.getenv("NOTION_PARENT_PAGE_ID") # Create a blank page and get its ID

    def create_db_requests(self):
        print("🔨 Creating 'Requests' Database...")
        payload = {
            "parent": {"type": "page_id", "page_id": self.parent_page_id},
            "title": [{"type": "text", "text": {"content": "AI Requests Queue"}}],
            "properties": {
                "Task Name": {"title": {}},
                "Status": {
                    "select": {
                        "options": [
                            {"name": "Inbox", "color": "default"},
                            {"name": "Ready", "color": "blue"},
                            {"name": "Processing", "color": "yellow"},
                            {"name": "In Review", "color": "orange"},
                            {"name": "Approved", "color": "green"},
                            {"name": "Error", "color": "red"}
                        ]
                    }
                },
                "Agent": {
                    "select": {
                        "options": [
                            {"name": "Router", "color": "gray"},
                            {"name": "Strategist", "color": "purple"},
                            {"name": "Developer", "color": "brown"}
                        ]
                    }
                },
                "Brief": {"rich_text": {}},
                "Output": {"rich_text": {}},
                "Feedback": {"rich_text": {}}
            }
        }
        db = self.notion.databases.create(**payload)
        print(f"✅ Created Requests DB: {db['id']}")
        return db['id']

    def create_db_logs(self):
        print("🔨 Creating 'System Logs' Database...")
        payload = {
            "parent": {"type": "page_id", "page_id": self.parent_page_id},
            "title": [{"type": "text", "text": {"content": "AI System Logs"}}],
            "properties": {
                "Request ID": {"title": {}},
                "Status": {"select": {"options": [{"name": "Success", "color": "green"}, {"name": "Fail", "color": "red"}]}},
                "Cost ($)": {"number": {"format": "dollar"}},
                "Timestamp": {"date": {}}
            }
        }
        db = self.notion.databases.create(**payload)
        print(f"✅ Created Logs DB: {db['id']}")
        return db['id']