from aegis_ops.src.prompts.manager import PromptManager

def generate_user_guide():
    pm = PromptManager()
    
    agents = ["developer", "copywriter", "router"]
    
    md_content = """# 📘 Enterprise AI User Guide

Welcome to the Company AI Platform. This system uses specialized agents to handle your requests.

## 🤖 Active Agents
"""

    for agent in agents:
        prompt = pm.get_system_prompt(agent)
        # Get description from DB (simplified here)
        
        md_content += f"""
### **{agent.capitalize()} Agent**
- **Role:** Handles {agent} tasks.
- **Current Personality:**
> *{prompt}*
---
"""

    md_content += """
## 📝 How to Use
1. **Notion:** Create a ticket in the `Requests` database.
2. **Status:** Set status to `Ready`.
3. **Wait:** The `Router` will assign an agent automatically.
4. **Budget:** Projects have daily limits. Check `System Logs` if blocked.

## 🚨 Troubleshooting
- **402 Payment Required:** Project budget exceeded.
- **429 Too Many Requests:** Slow down ticket creation.
"""

    with open("USER_GUIDE.md", "w") as f:
        f.write(md_content)
    
    print("✅ Generated USER_GUIDE.md")

if __name__ == "__main__":
    generate_user_guide()