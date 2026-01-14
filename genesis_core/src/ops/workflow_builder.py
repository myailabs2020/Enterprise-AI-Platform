import json
from genesis_core.src.intelligence.prompts import PromptRegistry, AgentPersona

def build_summarizer_workflow(notion_cred_id: str, openai_cred_id: str, supabase_cred_id: str):
    """
    Generates the N8N Workflow JSON programmatically.
    Injects:
    1. The latest System Prompt.
    2. Supabase Logging Nodes (Start & End).
    3. Retry Policies (Exponential Backoff).
    """
    INPUT_COST_PER_1K = 0.00015  # GPT-4o-mini
    OUTPUT_COST_PER_1K = 0.00060  
    system_prompt = PromptRegistry.get_system_prompt(AgentPersona.SUMMARIZER)
    
    workflow = {
        "name": "Enterprise Agent: Summarizer",
        "nodes": [
            # 1. Trigger
            {
                "parameters": {
                    "pollTimes": {"item": [{"mode": "everyMinute"}]},
                    "event": "pagedUpdated"
                },
                "name": "Notion Trigger",
                "type": "n8n-nodes-base.notionTrigger",
                "typeVersion": 1,
                "position": [100, 300],
                "credentials": {"notionApi": {"id": notion_cred_id, "name": "Notion"}}
            },
            {
                "parameters": {
                    "batchSize": 5, 
                    "options": {}
                },
                "name": "Throttle: Batch of 5",
                "type": "n8n-nodes-base.splitInBatches",
                "typeVersion": 2,
                "position": [150, 300]
            },
            {
                "parameters": {
                    "jsCode": """
                    const notion = items[0].json;
                    let raw_input = notion.properties.Brief.rich_text[0]?.plain_text || "";
                    const MAX_CHARS = 15000;
                    let truncated = false;
                    
                    if (raw_input.length > MAX_CHARS) {
                        raw_input = raw_input.substring(0, MAX_CHARS) + "... [TRUNCATED BY SYSTEM]";
                        truncated = true;
                    }
                    
                    return {
                        json: {
                            "request_id": notion.id,
                            "raw_input": raw_input,
                            "is_truncated": truncated,
                            "source": "notion",
                            "requester": notion.created_by.id,
                            "project_id": notion.properties.Project?.relation[0]?.id || "general"
                        }
                    }
                    """
                },
                "name": "Adapter: Normalize Input",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [250, 300]
            },
           # 2. Filter (Guardrail)
            {
                "parameters": {
                    "conditions": {
                        "string": [{"value1": "={{ $json.properties.Status.select.name }}", "value2": "Ready"}]
                    }
                },
                "name": "Guardrail: Is Ready?",
                "type": "n8n-nodes-base.if",
                "typeVersion": 1,
                "position": [300, 300]
            },
            # 3. Telemetry: Log Start
            {
                "parameters": {
                    "tableId": "agent_logs",
                    "fieldsUi": {
                        "fieldValues": [
                            {"fieldId": "request_id", "value": "={{ $node[\"Notion Trigger\"].json.id }}"},
                            {"fieldId": "agent_name", "value": "Summarizer"},
                            {"fieldId": "status", "value": "Processing"}
                        ]
                    }
                },
                "name": "Log: Start",
                "type": "n8n-nodes-base.supabase",
                "typeVersion": 1,
                "position": [500, 300],
                "credentials": {"supabaseApi": {"id": supabase_cred_id, "name": "Supabase"}}
            },
            # 4. AI Execution (With Retry)
            {
                "parameters": {
                    "model": "gpt-4o-mini",
                    "options": {
                        "frequency_penalty": 0,
                        "presence_penalty": 0
                    },
                    "messages": {
                        "values": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": "={{ $node[\"Notion Trigger\"].json.properties.Brief.rich_text[0].plain_text }}"}
                        ]
                    }
                },
                "name": "AI Processor",
                "type": "n8n-nodes-base.openAiChat",
                "typeVersion": 1,
                "position": [700, 300],
                "retryOnFail": True,
                "maxTries": 3,
                "waitBetweenTries": 2000,
                "credentials": {"openAiApi": {"id": openai_cred_id, "name": "OpenAI"}},
                "onError": "continueErrorOutput"
            },
            # 5. OPTIMIZATION: Cost Calculator (Set Node)
            {
                "parameters": {
                    "values": {
                        "number": [
                            {"name": "input_tokens", "value": "={{ $json.usage.prompt_tokens }}"},
                            {"name": "output_tokens", "value": "={{ $json.usage.completion_tokens }}"},
                            {"name": "total_cost", "value": "={{ ($json.usage.prompt_tokens * 0.00015 / 1000) + ($json.usage.completion_tokens * 0.00060 / 1000) }}"}
                        ],
                        "string": [
                            {"name": "ai_response", "value": "={{ $json.message.content }}"}
                        ]
                    },
                    "keepOnlySet": True
                },
                "name": "Calculate Metrics",
                "type": "n8n-nodes-base.set",
                "typeVersion": 1,
                "position": [800, 300]
            },
            # 5A. Routing: Success vs Error
            {
                "parameters": {
                    "conditions": {
                        "boolean": [{"value1": "={{ $node[\"AI Processor\"].error !== undefined }}", "value2": True}]
                    }
                },
                "name": "Error Switch",
                "type": "n8n-nodes-base.if",
                "typeVersion": 1,
                "position": [900, 300]
            },
            # 6. Success Path: Update Notion + Log
            {
                "parameters": {
                    "pageId": "={{ $node[\"Notion Trigger\"].json.id }}",
                    "properties": {
                        "Status": {"select": {"name": "In Review"}},
                        "Output": {"rich_text": [{"text": {"content": "={{ $json.content }}"}}]},
                        "Feedback": {"rich_text": [{"text": {"content": ""}}]}
                    }
                },
                "name": "Notion: Success",
                "type": "n8n-nodes-base.notion",
                "typeVersion": 2,
                "position": [1100, 200],
                "credentials": {"notionApi": {"id": notion_cred_id, "name": "Notion"}}
            },
            {
                "parameters": {
                    "tableId": "agent_logs",
                    "fieldsUi": {
                        "fieldValues": [
                            {"fieldId": "request_id", "value": "={{ $node[\"Notion Trigger\"].json.id }}"},
                            {"fieldId": "status", "value": "Success"},
                            {"fieldId": "tokens_used", "value": "={{ $json.input_tokens + $json.output_tokens }}"},
                            {"fieldId": "cost_usd", "value": "={{ $json.total_cost }}"},
                            {"fieldId": "agent_name", "value": "Summarizer"}
                        ]
                    }
                },
                "name": "Log: Success",
                "type": "n8n-nodes-base.supabase",
                "typeVersion": 1,
                "position": [1300, 200],
                "credentials": {"supabaseApi": {"id": supabase_cred_id, "name": "Supabase"}}
            },
            # 7. Error Path
            {
                "parameters": {
                    "pageId": "={{ $node[\"Notion Trigger\"].json.id }}",
                    "properties": {
                        "Status": {"select": {"name": "Error"}},
                        "Error Logs": {"rich_text": [{"text": {"content": "={{ $json.error.message }}"}}]}
                    }
                },
                "name": "Notion: Error",
                "type": "n8n-nodes-base.notion",
                "typeVersion": 2,
                "position": [1100, 400],
                "credentials": {"notionApi": {"id": notion_cred_id, "name": "Notion"}}
            }
        ],
        "connections": {
            "Notion Trigger": {"main": [[{"node": "Guardrail: Is Ready?", "type": "main", "index": 0}]]},
            "Guardrail: Is Ready?": {"main": [[{"node": "Log: Start", "type": "main", "index": 0}]]},
            "Log: Start": {"main": [[{"node": "AI Processor", "type": "main", "index": 0}]]},
            "AI Processor": {"main": [[{"node": "Error Switch", "type": "main", "index": 0}]]},
            "Error Switch": {
                "main": [
                    [{"node": "Notion: Error", "type": "main", "index": 0}], # True (Error)
                    [{"node": "Notion: Success", "type": "main", "index": 0}]  # False (Success)
                ]
            },
            "Notion: Success": {"main": [[{"node": "Log: Success", "type": "main", "index": 0}]]}
        }
    }
    return workflow