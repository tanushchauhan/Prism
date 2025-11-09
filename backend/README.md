# PrisM Backend

**AI-Powered Product Management Workflows**

FastAPI backend with 11 production-ready workflows covering strategy, research, requirements, prototyping, GTM, and team automation. Built with Google Gemini and LangGraph.

## 🚀 Quick Start

```bash
# 1. Setup
cd app
pip install -r requirements.txt

# 2. Configure (.env in root directory)
GEMINI_API_KEY=your-key-here
JIRA_BASE_URL=https://your-instance.atlassian.net  # Optional
JIRA_EMAIL=your-email@example.com                   # Optional
JIRA_API_TOKEN=your-token                            # Optional

# 3. Run
python main.py
# or: uvicorn main:app --reload

# Server runs at http://localhost:8000
# Docs: http://localhost:8000/docs
```

## 🔧 Workflows

| Workflow             | Description                                | Agents |
| -------------------- | ------------------------------------------ | ------ |
| **ProductStrategy**  | Brainstorm ideas, size markets, align OKRs | 4      |
| **MarketResearch**   | Analyze feedback, competitors, trends      | 4      |
| **Requirements**     | Tickets → Stories → Jira                   | 3      |
| **Prototyping**      | Wireframes → HTML → Test cases             | 3      |
| **GTM**              | Personas → Strategy → Release notes        | 4      |
| **BacklogGrooming**  | Cluster and prioritize tickets             | 1      |
| **SprintPlanning**   | Generate sprint plans                      | 1      |
| **CrossTeam**        | Align cross-team updates                   | 1      |
| **MeetingCopilot**   | Extract insights from notes                | 1      |
| **OKRAlignment**     | Align backlog to OKRs                      | 1      |
| **MetricsReporting** | Generate metrics reports                   | 1      |

## 📡 API Examples

### Run a Workflow

```bash
curl -X POST http://localhost:8000/v1/workflows/run \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_name": "ProductStrategy",
    "inputs": {
      "problem_brief": "Remote teams struggle with async communication",
      "market_context": "15M SMBs, 60% have remote workers",
      "product_description": "AI task manager for distributed teams",
      "uncertainties": ["University integration speed"],
      "customer_needs": ["Better visibility into team tasks"],
      "business_goals": ["Achieve 10k users in 6 months"],
      "ideas": [
        {"id": "smart_task_prioritization", "title": "Smart task prioritization"},
        {"id": "ai_meeting_scheduler", "title": "AI meeting scheduler"}
      ]
    }
  }'

# Response: {"job_id": "job-8b9a73c3"}
```

### Check Status

```bash
curl http://localhost:8000/v1/workflows/status/job-8b9a73c3

# Running: {"status": "running", "current_step": "QuickMarketSizingAgent"}
# Complete: {"status": "complete", "outputs": {...}}
```

### Get Specific Agent Result

```bash
curl http://localhost:8000/v1/workflows/results/job-8b9a73c3/agent/QuickMarketSizingAgent

# Response:
{
  "assumptions": ["9M SMBs with remote workers", "$50/employee/month"],
  "numbers": {
    "tam": {"value": 5400000000, "explanation": "9M SMBs × 150 avg employees × $50/mo × 12"},
    "sam": {"value": 1350000000, "explanation": "25% early adopters"},
    "som": {"value": 270000000, "explanation": "20% of SAM"}
  }
}
```

### Create Jira Stories

```bash
curl -X POST http://localhost:8000/v1/workflows/run \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_name": "Requirements",
    "inputs": {
      "raw_tickets": [
        {"id": "T-1", "title": "Add dark mode", "body": "Users want dark mode"},
        {"id": "T-2", "title": "Slack integration", "body": "Connect to Slack"}
      ],
      "backlog_items": [
        {"id": "T-1", "title": "Add dark mode", "description": "Implement dark theme"},
        {"id": "T-2", "title": "Slack integration", "description": "Two-way sync"}
      ],
      "project_key": "PRISM"
    }
  }'

# Creates real Jira stories with keys: PRISM-6, PRISM-7
```

Full API docs: **[api_documentation.md](./api_documentation.md)**

## � Testing

```bash
# Run test suite
cd scripts
python test_api_workflow.py

# Setup Jira (creates PRISM project + dummy stories)
python setup_jira.py
```

## 📚 Project Structure

```
app/
├── main.py           # FastAPI routes, job management
├── workflows.py      # LangGraph workflow definitions
├── schemas.py        # Pydantic models
├── state.py          # Workflow state
├── agents/           # AI agents (strategy, research, requirements, etc.)
├── tools/            # LangChain tools (Jira, web)
└── utils/            # Jira client

scripts/
├── test_api_workflow.py    # Interactive workflow tester
└── setup_jira.py           # Jira setup automation
```

## 🤝 Built With

- **FastAPI** - Web framework
- **LangGraph** - Workflow orchestration
- **Google Gemini** - LLM (gemini-2.5-flash-lite)
- **Pydantic** - Data validation
- **Jira API** - Ticket management

---

Made for **HackUTD 2025** 🎯

## 🔌 Jira Integration

The Jira client is fully self-contained in `utils/jira_client.py`:

```python
from app.utils.jira_client import JiraClient

# Initialize
client = JiraClient()  # Uses env vars

# Query stories
stories = client.get_all_stories(project_keys=["PROJ"])

# Create story
success, result = client.safe_create_story(
    project_key="PROJ",
    summary="Add user authentication",
    change_summary="Implement OAuth2 login flow",
)
```

## 📊 Monitoring & Debugging

### Job Store

All jobs are stored in-memory in `main.py`:

```python
job_store.jobs = {
    "job-abc123": {
        "job_id": "job-abc123",
        "workflow_name": "MarketResearch",
        "status": "complete",
        "outputs": {...},
        ...
    }
}
```

For production, replace with Redis or a database.

### Logging

Add logging to agents for debugging:

```python
import logging
logger = logging.getLogger(__name__)

def agent_function(state: GraphState) -> GraphState:
    logger.info(f"Agent started with inputs: {state['inputs']}")
    # ... agent logic
    logger.info(f"Agent completed with outputs: {state['outputs']}")
    return state
```

## 🚢 Production Considerations

### Performance

- [ ] Replace in-memory job store with Redis
- [ ] Add caching for LLM responses
- [ ] Implement rate limiting for OpenRouter API
- [ ] Add connection pooling for Jira API

### Security

- [ ] Add API authentication (JWT tokens)
- [ ] Validate and sanitize all inputs
- [ ] Use secrets management (AWS Secrets Manager, etc.)
- [ ] Enable HTTPS in production

### Scalability

- [ ] Deploy with Kubernetes for horizontal scaling
- [ ] Use task queue (Celery, RQ) for workflow execution
- [ ] Add database for persistent job storage
- [ ] Implement webhook callbacks for job completion

### Monitoring

- [ ] Add Prometheus metrics
- [ ] Set up error tracking (Sentry)
- [ ] Implement structured logging
- [ ] Create health check endpoints

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests (create tests/ directory)
pytest tests/
```

Example test:

```python
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_list_workflows():
    response = client.get("/v1/workflows/available")
    assert response.status_code == 200
    data = response.json()
    assert len(data["workflows"]) == 11
```
