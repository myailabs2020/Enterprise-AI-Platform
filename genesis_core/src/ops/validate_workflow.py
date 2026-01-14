import json
import os
import sys

def validate_json_structure():
    path = "genesis_core/workflows/definitions/agent_zero_summarizer.json"
    
    with open(path, 'r') as f:
        data = json.load(f)

    # Enterprise Check: Ensure Error Handling Exists
    has_error_logic = False
    for node in data['nodes']:
        if node['name'] == "Check Error" or node.get("onError") == "continueErrorOutput":
            has_error_logic = True
    
    if not has_error_logic:
        print("❌ Critical: Workflow missing Error Handling logic.")
        sys.exit(1)
        
    print(f"✅ Workflow '{data['name']}' passes static analysis.")

if __name__ == "__main__":
    validate_json_structure()