import json
from aegis_ops.src.prompts.manager import PromptManager

def build_orchestration_workflow(notion_cred_id: str, openai_cred_id: str):
    """
    Generates the Enterprise N8N Workflow JSON.
    
    Architecture:
    [Notion Trigger] -> [HTTP: Call Orchestrator API] -> [Switch: Agent?] -> [Agent Nodes]
    
    This 'Thin Client' approach delegates logic to the Python Service.
    """
    pm = PromptManager()
    
    # Fetch live prompts
    dev_prompt = pm.get_system_prompt("developer")
    writer_prompt = pm.get_system_prompt("copywriter")    
    # 1. Trigger
    notion_trigger = {
        "parameters": {
            "pollTimes": {"item": [{"mode": "everyMinute"}]},
            "event": "pagedUpdated"
        },
        "name": "Notion Trigger",
        "type": "n8n-nodes-base.notionTrigger",
        "typeVersion": 1,
        "position": [100, 300],
        "credentials": {"notionApi": {"id": notion_cred_id, "name": "Notion"}}
    }

    # 2. HTTP Request to Nexus Orchestrator (The Microservice)
    # OPTIMIZATION: Delegates Routing, Budgeting, and Auditing to Python
    orchestrator_node = {
        "parameters": {
            "method": "POST",
            "url": "http://nexus_orchestrator:8000/route",
            "sendHeaders": True,
            "headerParameters": {
                "parameters": [
                    {"name": "x-api-key", "value": "{{ $env.NEXUS_API_KEY }}"},
                    {"name": "Content-Type", "value": "application/json"}
                ]
            },
            "sendBody": True,
            "bodyParameters": {
                "parameters": [
                    {
                        "name": "user_input",
                        "value": "={{ $node[\"Notion Trigger\"].json.properties.Brief.rich_text[0].plain_text }}"
                    },
                    {
                        "name": "project_id",
                        "value": "={{ $node[\"Notion Trigger\"].json.properties.Project.select.name || 'general' }}"
                    },
                    {
                        "name": "trace_id",
                        "value": "={{ $node[\"Notion Trigger\"].json.id }}"
                    }
                ]
            },
            "options": {}
        },
        "name": "API: Nexus Router",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 3,
        "position": [350, 300]
    }

    # 3. Switch Node (Routes based on API Response)
    switch_node = {
        "parameters": {
            "dataType": "string",
            "value1": "={{ $json.agent }}", # Parsed from API response
            "rules": {
                "rules": [
                    {"value2": "developer", "output": 0},
                    {"value2": "copywriter", "output": 1},
                    {"value2": "strategist", "output": 2}
                ]
            },
            "fallbackOutput": 3 # General/Error
        },
        "name": "Agent Switch",
        "type": "n8n-nodes-base.switch",
        "typeVersion": 1,
        "position": [600, 300]
    }

    # 4. Agent: Developer (Heavy Code Model)
    dev_agent = {
        "parameters": {
            "model": "gpt-4o", 
            "messages": {
                "values": [
                    {"role": "system", "content": dev_prompt},
                    {"role": "user", "content": "={{ $node[\"Notion Trigger\"].json.properties.Brief.rich_text[0].plain_text }}"}
                ]
            }
        },
        "name": "Agent: Developer",
        "type": "n8n-nodes-base.openAiChat",
        "position": [850, 100],
        "credentials": {"openAiApi": {"id": openai_cred_id, "name": "OpenAI"}}
    }

    # 5. Agent: Copywriter (Creative Model)
    writer_agent = {
        "parameters": {
            "model": "gpt-4o",
            "messages": {
                "values": [
                    {"role": "system", "content": writer_prompt },
                    {"role": "user", "content": "={{ $node[\"Notion Trigger\"].json.properties.Brief.rich_text[0].plain_text }}"}
                ]
            }
        },
        "name": "Agent: Copywriter",
        "type": "n8n-nodes-base.openAiChat",
        "position": [850, 300],
        "credentials": {"openAiApi": {"id": openai_cred_id, "name": "OpenAI"}}
    }

    # 6. Fallback (General)
    general_agent = {
        "parameters": {
            "model": "gpt-4o-mini",
            "messages": {
                "values": [
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": "={{ $node[\"Notion Trigger\"].json.properties.Brief.rich_text[0].plain_text }}"}
                ]
            }
        },
        "name": "Agent: General",
        "type": "n8n-nodes-base.openAiChat",
        "position": [850, 500],
        "credentials": {"openAiApi": {"id": openai_cred_id, "name": "OpenAI"}}
    }

    # Construct the JSON Structure
    workflow = {
        "name": "Nexus Enterprise Orchestration",
        "nodes": [
            notion_trigger, 
            orchestrator_node, 
            switch_node, 
            dev_agent, 
            writer_agent, 
            general_agent
        ],
        "connections": {
            "Notion Trigger": {
                "main": [[{"node": "API: Nexus Router", "type": "main", "index": 0}]]
            },
            "API: Nexus Router": {
                "main": [[{"node": "Agent Switch", "type": "main", "index": 0}]]
            },
            "Agent Switch": {
                "main": [
                    [{"node": "Agent: Developer", "type": "main", "index": 0}],
                    [{"node": "Agent: Copywriter", "type": "main", "index": 0}],
                    [{"node": "Agent: General", "type": "main", "index": 0}], # Strategist (Not impl yet)
                    [{"node": "Agent: General", "type": "main", "index": 0}]  # Fallback
                ]
            }
        }
    }
    
    return workflow

if __name__ == "__main__":
    # Test generation
    wf = build_orchestration_workflow("NOTION_ID", "OPENAI_ID")
    print(json.dumps(wf, indent=2))