import requests
import os
from genesis_core.config.settings import settings
from genesis_core.src.ops.workflow_builder import build_summarizer_workflow
from genesis_core.src.utils.logger import get_logger

logger = get_logger("N8nDeployer")

class N8nDeployer:
    def __init__(self):
        self.base_url = f"http://{settings.n8n_host}:5678/api/v1"
        self.auth = (settings.n8n_user, settings.n8n_pass)

    def _get_credential_id(self, cred_name: str) -> str:
        """Finds the internal ID of a credential by its name."""
        try:
            res = requests.get(f"{self.base_url}/credentials", auth=self.auth)
            res.raise_for_status()
            creds = res.json().get('data', [])
            for c in creds:
                if c['name'] == cred_name:
                    return c['id']
            raise ValueError(f"Credential '{cred_name}' not found in n8n.")
        except Exception as e:
            logger.error(f"Failed to fetch credentials: {e}")
            raise e

    def deploy_agent_zero(self):
        logger.info("🚀 Deploying Agent Zero to n8n...")
        
        # 1. Resolve IDs
        notion_id = self._get_credential_id("Notion Integration")
        openai_id = self._get_credential_id("OpenAI Account")
        supabase_id = self._get_credential_id("Supabase Connection") # Ensure this exists in n8n
        
        # 2. Build Workflow JSON
        workflow_json = build_summarizer_workflow(notion_id, openai_id, supabase_id)
        
        # 3. Check if exists (Upsert logic)
        workflows = requests.get(f"{self.base_url}/workflows", auth=self.auth).json().get('data', [])
        existing_id = None
        for w in workflows:
            if w['name'] == workflow_json['name']:
                existing_id = w['id']
                break
        
        # 4. Update or Create
        if existing_id:
            logger.info(f"Updating existing workflow: {existing_id}")
            res = requests.put(f"{self.base_url}/workflows/{existing_id}", json=workflow_json, auth=self.auth)
        else:
            logger.info("Creating new workflow")
            res = requests.post(f"{self.base_url}/workflows", json=workflow_json, auth=self.auth)
            
        res.raise_for_status()
        wf_id = res.json()['data']['id']
        
        # 5. Activate
        requests.post(f"{self.base_url}/workflows/{wf_id}/activate", auth=self.auth)
        logger.info(f"✅ Agent Zero Deployed & Active (ID: {wf_id})")

if __name__ == "__main__":
    deployer = N8nDeployer()
    deployer.deploy_agent_zero()