import os
import json
import requests
import datetime
from pathlib import Path

# Config
N8N_HOST = os.getenv("N8N_HOST", "http://localhost:5678")
N8N_API_KEY = os.getenv("N8N_API_KEY") # You need to create an API Key in n8n Settings
BACKUP_DIR = Path("workflows/backups")

def backup_workflows():
    if not N8N_API_KEY:
        print("⚠️ N8N_API_KEY not found. Skipping backup.")
        return

    headers = {"X-N8N-API-KEY": N8N_API_KEY}
    
    print(f"💾 Starting Backup from {N8N_HOST}...")
    
    try:
        # 1. Fetch All Workflows
        url = f"{N8N_HOST}/api/v1/workflows"
        res = requests.get(url, headers=headers)
        res.raise_for_status()
        workflows = res.json().get('data', [])
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        save_path = BACKUP_DIR / timestamp
        save_path.mkdir(parents=True, exist_ok=True)
        
        # 2. Save Individual Files
        for wf in workflows:
            wf_id = wf['id']
            wf_name = wf['name'].replace(" ", "_").replace("/", "-")
            
            # Get Full Details
            detail_res = requests.get(f"{url}/{wf_id}", headers=headers)
            wf_data = detail_res.json()
            
            filename = save_path / f"{wf_name}.json"
            with open(filename, "w", encoding='utf-8') as f:
                json.dump(wf_data, f, indent=2)
            
            print(f"   ✅ Saved: {wf_name}")
            
        print(f"🎉 Backup Complete. Location: {save_path}")
        
    except Exception as e:
        print(f"❌ Backup Failed: {e}")

if __name__ == "__main__":
    backup_workflows()