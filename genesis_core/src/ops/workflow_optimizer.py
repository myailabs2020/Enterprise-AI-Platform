from genesis_core.src.ops.workflow_builder import build_summarizer_workflow

# Update the build function in workflow_builder.py to reflect the JSON structure changes above.
# Then run the deployer again.

if __name__ == "__main__":
    print("Optimization Plan:")
    print("1. Added 'Lock: Set Processing' node to prevent race conditions.")
    print("2. Added 'Adapter' code node to decouple Notion schema.")
    print("3. Added 'Cost Calculator' set node for financial telemetry.")
    print("4. Updated Prompts with XML defenses.")
    print("\nRun 'python genesis_core/src/ops/n8n_deployer.py' to apply upgrades.")