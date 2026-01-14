
#  Enterprise AI Cortex
### A Persistent, Self-Improving Organizational Brain

**Cortex** is an enterprise-grade AI orchestration platform designed to move beyond ephemeral "chatbots" into stateful, persistent workflow automation. It features long-term vector memory, intelligent request routing, financial governance, and self-improving feedback loops.

---

##  System Architecture

The platform is modularized into four core domains:

```mermaid
graph TD
    User(User in Notion) <-->|Read/Write| NotionAPI
    NotionAPI <-->|Polling/Webhooks| N8N[N8N Orchestrator]
    
    subgraph "The Nervous System (Nexus)"
        N8N <-->|HTTP| API[Nexus Microservice]
        API -->|Route| Router[Hybrid Router]
        API -->|Guard| Budget[Circuit Breaker]
        API -->|Audit| Logger[Audit System]
    end
    
    subgraph "The Brain (Cortex Memory)"
        API <-->|RAG| Memory[Vector Store]
        Memory <-->|Embed| OpenAI
        Memory <-->|Persist| Supabase[(Supabase DB)]
    end
    
    subgraph "Operations (Aegis)"
        Ops[Backup & Docs] --> N8N
        Ops --> Supabase
    end
```

| Module | Directory | Purpose |
| :--- | :--- | :--- |
| **Genesis Core** | `genesis_core/` | Infrastructure, Database Schemas, Notion connectors, and CI/CD. |
| **Agent Zero** | `genesis_core/tests/e2e` | MVP testing and baseline validation logic. |
| **Cortex Memory** | `cortex_memory/` | RAG Engine, Embeddings, PII Scrubbing, and Vector Database interactions. |
| **Nexus Orchestrator** | `nexus_orchestrator/` | FastAPI Microservice for Routing, Governance, and Observability. |
| **Aegis Ops** | `aegis_ops/` | Hardening, Automated Backups, Prompt Registry, and Documentation. |

---

##  Features

*   ** Long-Term Memory:** Remembers SOPs, Brand Guidelines, and Past Work using Hybrid Search (Vector + Metadata).
*   ** Intelligent Routing:** Uses Regex > Semantic Cache > LLM Cascade to route tasks to the best agent (Developer, Copywriter, Strategist).
*   ** Financial Governance:** Circuit breakers prevent budget overruns per project.
*   ** Feedback Loop:** Automatically learns from human edits in Notion to improve future outputs.
*   ** Enterprise Security:** PII Redaction, Input Sanitization, and Rate Limiting.
*   ** Observability:** Full audit trails of every token used and dollar spent.

---

##  Prerequisites

*   **Python 3.10+**
*   **Docker & Docker Compose**
*   **Supabase Project** (PostgreSQL + pgvector)
*   **Notion Integration Token**
*   **OpenAI API Key**

---

##  Installation & Deployment

### 1. Environment Configuration
Create a `.env` file in the root directory:

```ini
# --- Infrastructure (Supabase) ---
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
SUPABASE_DB_CONNECTION_STRING=postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres

# --- Interface (Notion) ---
NOTION_TOKEN=secret_your_notion_integration_token
NOTION_PARENT_PAGE_ID=your_page_id_for_dashboard

# --- Intelligence (OpenAI) ---
OPENAI_API_KEY=sk-proj-...

# --- Orchestration (Nexus) ---
NEXUS_API_KEY=secure-random-string-for-internal-api
N8N_HOST=http://localhost:5678
N8N_API_KEY=your-n8n-generated-key

# --- Observability ---
OBSERVABILITY_PROVIDER=helicone # Optional
```

### 2. Infrastructure Setup (Genesis)
Initialize the database and Notion dashboard.

```bash
# Install Core Dependencies
pip install -r genesis_core/requirements.txt

# Run SQL Migrations (Idempotent)
python genesis_core/infrastructure/supabase/migration_runner.py

# Provision Notion Dashboard (Requests & Logs DBs)
python -c "from genesis_core.src.connectors.notion_manager import NotionManager; NotionManager().provision_control_plane()"
```

### 3. Deploy the Brain (Cortex)
Set up the vector store and embedding engines.

```bash
pip install -r cortex_memory/requirements.txt
# (Optional) Run integration test to verify RAG
pytest cortex_memory/tests/integration/test_final_brain.py
```

### 4. Start the Orchestrator (Nexus)
Launch the FastAPI microservice.

```bash
# Build Docker Image
docker build -f nexus_orchestrator/Dockerfile -t nexus_api .

# Run Service
docker run -d -p 8000:8000 --env-file .env --name nexus_api nexus_api
```

### 5. Deploy N8N Workflows
Push the optimized workflows to the n8n instance.

```bash
# Start N8N
docker-compose -f genesis_core/infrastructure/n8n/docker-compose.yml up -d

# Deploy Workflows Programmatically
python nexus_orchestrator/src/ops/n8n_deployer.py
```

---

##  Usage Guide

### The Core Loop
1.  **Request:** Go to the **AI Requests Queue** in Notion. Create a new page.
    *   *Title:* "Draft SQL query for monthly churn"
    *   *Status:* `Ready`
    *   *Project:* `Engineering`
2.  **Processing:**
    *   **Nexus** detects the request via n8n.
    *   **Circuit Breaker** checks the `Engineering` budget.
    *   **Router** assigns it to the `Developer Agent`.
    *   **Cortex** retrieves the "SQL Style Guide" from Memory.
3.  **Output:** The Agent writes the SQL into the page body and sets Status to `In Review`.
4.  **Feedback:**
    *   *Scenario A:* You like it. Set Status to `Approved`. -> **System Memorizes it.**
    *   *Scenario B:* You fix a bug. Set Status to `Approved`. -> **System Memorizes YOUR fix.**

### Maintenance (Aegis Ops)

*   **Backup Workflows:**
    ```bash
    python aegis_ops/src/backup/n8n_backup.py
    ```
*   **Update Prompts:**
    Do not change code. Update the `prompt_registry` table in Supabase. The system fetches the latest version automatically.
*   **Generate User Guide:**
    