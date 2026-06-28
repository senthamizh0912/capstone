# 🛡️ SentryOps — Multi-Agent Incident Response Assistant

SentryOps automates detection → root cause analysis → recommendation for service outages using a multi-agent system built on **Google ADK** and **Gemini**.

## Problem Statement

When a service fails, engineers waste time manually tracing which upstream dependency actually broke. SentryOps automates the entire triage pipeline:
1. **Detection** — scans all services for unhealthy status
2. **Root Cause Analysis** — BFS-traverses the dependency graph upstream to find the true root cause
3. **Recommendation** — generates an actionable incident report with fix steps

---

## Architecture

```mermaid
graph TD
    U(["👤 Engineer / Streamlit"])
    U --> D[Detection Agent]
    D -->|unhealthy services| R[Root Cause Agent]
    R -->|BFS upstream| MCP[Observability MCP Server]
    MCP --> DB[(services.json)]
    MCP --> LOG[(audit.log)]
    R -->|root cause + chain| Rec[Recommendation Agent]
    Rec --> IR[📋 Incident Report]
```

### Agent Flow
```
Detection Agent
  └─ get_dependency_graph()
  └─ get_metrics(service) × N
      ↓ unhealthy_services list
Root Cause Agent
  └─ get_dependency_graph()
  └─ BFS upstream → get_metrics(service) × N
      ↓ root_cause + propagation_chain
Recommendation Agent
  └─ get_logs(root_cause_service)
      ↓ structured incident_report JSON
```

---

## Setup Instructions

### 1. Clone & install
```bash
git clone <your-repo-url>
cd Capstone
pip install -r requirements.txt
```

### 2. Set your API key
```bash
cp .env.example .env
# Edit .env and paste your Gemini API key (starts with AIza...)
# Get a key from: https://aistudio.google.com/app/apikey
```

### 3. Run the Streamlit dashboard
```bash
streamlit run app.py
```

### 4. Run the CLI pipeline
```bash
# First simulate an outage
python utils/outage_simulator.py

# Then run the full agent pipeline
python main.py
```

---

## Docker (local)
```bash
docker compose up --build
# Open http://localhost:8501
```

---

## Rubric Mapping

| Rubric Concept | File(s) |
|---|---|
| Multi-agent system (ADK) | [`agents/detection_agent.py`](agents/detection_agent.py), [`agents/rootcause_agent.py`](agents/rootcause_agent.py), [`agents/recommendation_agent.py`](agents/recommendation_agent.py) |
| MCP Server | [`mcp_server/observability_server.py`](mcp_server/observability_server.py) |
| Security features | Input sanitization in `observability_server.py` (regex), `audit.log` for all tool calls |
| Agent skills | [`skills/rca/SKILL.md`](skills/rca/SKILL.md) |
| Deployability | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) |

---

## Project Structure
```
Capstone/
├── agents/
│   ├── detection_agent.py       # ADK agent: detects unhealthy services
│   ├── rootcause_agent.py       # ADK agent: BFS root cause analysis
│   └── recommendation_agent.py  # ADK agent: generates incident report
├── data/
│   └── services.json            # Synthetic service data (healthy/outage states)
├── mcp_server/
│   └── observability_server.py  # FastMCP read-only observability tools
├── skills/
│   └── rca/
│       └── SKILL.md             # BFS RCA playbook
├── utils/
│   └── outage_simulator.py      # Toggle healthy/outage state
├── app.py                       # Streamlit dashboard
├── main.py                      # CLI orchestrator
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── audit.log                    # Auto-generated MCP tool call audit log
```
