# PrisM API Documentation# PrisM Backend API Documentation

**Base URL:** `http://localhost:8000`## Overview

## EndpointsThe PrisM Backend API is a FastAPI-based service that orchestrates AI-powered product management workflows. It provides asynchronous, job-based execution of complex multi-agent workflows with support for iterative refinement and granular result retrieval.

### 1. Run Workflow**Base URL:** `http://localhost:8000`

`POST /v1/workflows/run`

**Tech Stack:**

Start a workflow execution.

- Framework: FastAPI (Python)

**Request:**- Orchestration: LangGraph

````json- LLM Provider: OpenRouter with NVIDIA Nemotron models

{- Vector Store: ChromaDB (in-memory)

  "workflow_name": "ProductStrategy",- Jira Integration: Custom client with environment-based configuration

  "inputs": {

    "problem_brief": "Remote teams struggle with async communication",---

    "market_context": "15M SMBs, 60% have remote workers",

    "product_description": "AI task manager for distributed teams",## Endpoints

    "uncertainties": ["Integration speed", "User adoption"],

    "customer_needs": ["Better visibility", "Async tools"],### 1. Run a Workflow

    "business_goals": ["10k users in 6 months", "20% MoM growth"],

    "ideas": [**Endpoint:** `POST /v1/workflows/run`

      {"id": "smart_task", "title": "Smart task prioritization"},

      {"id": "ai_scheduler", "title": "AI meeting scheduler"}**Description:** Asynchronously starts a new workflow execution or re-runs a previous workflow with feedback for iterative refinement.

    ]

  }**Request Headers:**

}| Header | Value | Required |

```|--------|-------|----------|

| Content-Type | application/json | Yes |

**Response (202):**

```json**Request Body:**

{

  "job_id": "job-8b9a73c3"| Field                        | Type   | Required | Description                                                                         |

}| ---------------------------- | ------ | -------- | ----------------------------------------------------------------------------------- |

```| workflow_name                | string | Yes      | Name of the workflow to execute (e.g., "ProductStrategy", "MarketResearch", "GTM")  |

| inputs                       | object | Yes      | Input data for the workflow. Structure varies by workflow type.                     |

---| rerun_config                 | object | No       | Configuration for re-running a workflow with feedback                               |

| rerun_config.previous_job_id | string | No       | Job ID of the previous run to build upon                                            |

### 2. Check Status| rerun_config.feedback        | string | No       | Feedback to guide the refinement (e.g., "Make the market sizing more conservative") |

`GET /v1/workflows/status/{job_id}`

**Example Request:**

Poll for workflow status and results.

```json

**Running:**{

```json  "workflow_name": "ProductStrategy",

{  "inputs": {

  "job_id": "job-8b9a73c3",    "problem_brief": "Students struggle to keep track of assignments across multiple platforms",

  "status": "running",    "market_context": "US college students, $5/month subscription model",

  "current_step": "QuickMarketSizingAgent",    "product_description": "AI-powered student planner app",

  "outputs": null,    "uncertainties": [

  "error": null      "University integration speed",

}      "Student willingness to pay",

```      "Competition from big platforms"

    ],

**Complete:**    "customer_needs": [

```json      "Don't want to miss deadlines",

{      "Want all tasks in one place"

  "job_id": "job-8b9a73c3",    ],

  "status": "complete",    "business_goals": [

  "current_step": null,      "Increase weekly active users",

  "outputs": {      "Grow paid subscriptions"

    "BrainstormingAgent": [...],    ],

    "QuickMarketSizingAgent": {...},    "ideas": [

    "ScenarioPlanningAgent": {...},      { "id": "F1", "title": "Smart daily priority list" },

    "AlignmentAgent": [...]      { "id": "F2", "title": "Calendar sync with LMS deadlines" }

  },    ],

  "error": null    "n_ideas": 6

}  }

```}

````

---

**Example Re-run Request with Feedback:**

### 3. Get Agent Result

`GET /v1/workflows/results/{job_id}/agent/{agent_name}````json

{

Retrieve specific agent output. "workflow_name": "ProductStrategy",

"inputs": {

**Example:** `/v1/workflows/results/job-8b9a73c3/agent/QuickMarketSizingAgent` "problem_brief": "Students struggle to keep track of assignments across multiple platforms"

},

**Response:** "rerun_config": {

````json "previous_job_id": "job-12345-abcde",

{    "feedback": "The market sizing seems too optimistic. Please use more conservative assumptions and focus on initial TAM in top-tier universities only."

  "assumptions": [  }

    "9M SMBs with remote workers",}

    "$50/employee/month average spend"```

  ],

  "numbers": {**Response (202 Accepted):**

    "tam": {

      "value": 5400000000,| Field  | Type   | Description                                      |

      "explanation": "9M SMBs × 150 avg employees × $50/mo × 12 months"| ------ | ------ | ------------------------------------------------ |

    },| job_id | string | Unique identifier for the workflow execution job |

    "sam": {

      "value": 1350000000,```json

      "explanation": "25% early adopters"{

    },  "job_id": "job-a1b2c3d4-e5f6-7890-abcd-ef1234567890"

    "som": {}

      "value": 270000000,```

      "explanation": "20% of SAM achievable"

    }**Error Responses:**

  }

}- **400 Bad Request:** Invalid workflow name or missing required inputs

````

`````json

---{

  "detail": "Unknown workflow: InvalidWorkflow. Available: ['ProductStrategy', 'MarketResearch', ...]"

### 4. List Workflows}

`GET /v1/workflows/available````



Get all available workflows.---



**Response:**### 2. Get Workflow Status and Results

```json

{**Endpoint:** `GET /v1/workflows/status/{job_id}`

  "workflows": [

    {**Description:** Pollable endpoint to check the status of a workflow execution and retrieve complete results upon completion.

      "name": "ProductStrategy",

      "description": "Brainstorm ideas, size markets, plan scenarios, align with goals",**URL Parameters:**

      "required_inputs": ["problem_brief", "market_context", "product_description", ...]

    },| Parameter | Type   | Required | Description                               |

    {| --------- | ------ | -------- | ----------------------------------------- |

      "name": "MarketResearch",| job_id    | string | Yes      | The job ID returned from the run endpoint |

      "description": "Synthesize feedback, analyze competitors, identify trends",

      "required_inputs": ["feedback_items", "competitors", "trend_notes"]**Example Request:**

    },

    ...```

  ]GET /v1/workflows/status/job-a1b2c3d4-e5f6-7890-abcd-ef1234567890

}```

`````

**Response (200 OK) - Running:**

---

| Field | Type | Description |

## Workflow Examples| ------------ | ------ | -------------------------------------------------- |

| job_id | string | The job identifier |

### ProductStrategy| status | string | Current status: "running", "complete", or "failed" |

**4 Agents:** Brainstorming → Market Sizing → Scenario Planning → Alignment| current_step | string | Name of the agent currently executing (nullable) |

| outputs | object | null when running |

````json| error        | string | null when running successfully                     |

{

  "workflow_name": "ProductStrategy",```json

  "inputs": {{

    "problem_brief": "Remote teams struggle with async communication",  "job_id": "job-a1b2c3d4-e5f6-7890-abcd-ef1234567890",

    "market_context": "15M SMBs, 60% have remote workers",  "status": "running",

    "product_description": "AI task manager for distributed teams",  "current_step": "QuickMarketSizingAgent",

    "uncertainties": ["University integration speed"],  "outputs": null,

    "customer_needs": ["Better visibility into team tasks"],  "error": null

    "business_goals": ["Achieve 10k users in 6 months"],}

    "ideas": [```

      {"id": "smart_task_prioritization", "title": "Smart task prioritization"},

      {"id": "ai_meeting_scheduler", "title": "AI meeting scheduler"}**Response (200 OK) - Completed:**

    ]

  }```json

}{

```  "job_id": "job-a1b2c3d4-e5f6-7890-abcd-ef1234567890",

  "status": "complete",

**Output Structure:**  "current_step": null,

```json  "outputs": {

{    "BrainstormingAgent": [

  "BrainstormingAgent": [      {

    {        "name": "TaskFlow Campus",

      "name": "Global Sync",        "one_liner": "AI-powered task aggregator for college students",

      "one_liner": "Intelligent async task manager for distributed teams",        "target_users": ["College students", "Graduate students"],

      "target_users": ["Remote teams", "Global project managers"],        "key_value": "Automatically pulls assignments from LMS, email, and calendar into one prioritized view",

      "key_value": "Reduces meeting overhead by highlighting dependencies",        "key_risks": [

      "key_risks": ["Dependency detection complexity", "User adoption"]          "University LMS integration complexity",

    }          "Privacy concerns"

  ],        ]

  "QuickMarketSizingAgent": {      }

    "assumptions": [...],    ],

    "numbers": {"tam": {...}, "sam": {...}, "som": {...}}    "QuickMarketSizingAgent": {

  },      "assumptions": [

  "ScenarioPlanningAgent": {        "~20M college students in the US",

    "best_case": {...},        "~30% would use a productivity app",

    "base_case": {...},        "$5/month subscription"

    "worst_case": {...}      ],

  },      "numbers": {

  "AlignmentAgent": [        "tam": {

    {          "value": 1200000000,

      "id": "smart_task_prioritization",          "explanation": "20M students × $5/mo × 12 months = $1.2B annually"

      "title": "Smart task prioritization",        },

      "supports_needs": ["Better visibility into team tasks"],        "sam": {

      "supports_goals": ["Achieve 10k users in 6 months"],          "value": 360000000,

      "alignment_score": "High",          "explanation": "30% adoption × TAM = $360M"

      "comments": "Directly addresses core user need"        },

    }        "som": {

  ]          "value": 18000000,

}          "explanation": "Conservative 5% market share in year 1 = $18M"

```        }

      }

---    },

    "ScenarioPlanningAgent": {

### MarketResearch      "best_case": {

**4 Agents:** Feedback Synthesis → Competitor Analysis → Trends → Executive Brief        "name": "Rapid University Adoption",

        "description": "Universities quickly allow integrations and promote our app to students",

```json        "key_drivers": ["University partnerships", "Strong word-of-mouth"],

{        "product_implications": [

  "workflow_name": "MarketResearch",          "Build institutional admin tools",

  "inputs": {          "Focus on compliance features"

    "feedback_items": [        ],

      {"id": "C1", "source": "NPS survey", "segment": "New users", "feedback": "Dashboard is confusing"}        "metrics_outlook": "70% student activation, 40% paid conversion"

    ],      },

    "competitors": [      "base_case": {

      {"name": "Notion", "notes": "Strong free tier, very flexible"}        "name": "Steady Organic Growth",

    ],        "description": "Moderate adoption through student networks and campus ambassadors",

    "trend_notes": [        "key_drivers": [

      "Remote work here to stay - 60% of companies now hybrid",          "Grassroots marketing",

      "Teams want deeper integrations with communication tools"          "Feature parity with competitors"

    ]        ],

  }        "product_implications": [

}          "Invest in viral features",

```          "Maintain strong free tier"

        ],

---        "metrics_outlook": "40% activation, 20% paid conversion"

      },

### Requirements      "worst_case": {

**3 Agents:** Ticket → Story → Backlog Prioritization → Jira Creation        "name": "Competitive Squeeze",

        "description": "Major platforms add similar features, limiting our differentiation",

```json        "key_drivers": ["Big tech competition", "Slow university adoption"],

{        "product_implications": [

  "workflow_name": "Requirements",          "Focus on niche segments",

  "inputs": {          "Build unique AI features"

    "raw_tickets": [        ],

      {"id": "T-1", "title": "Add dark mode", "body": "Users want dark mode"},        "metrics_outlook": "20% activation, 10% paid conversion"

      {"id": "T-2", "title": "Slack integration", "body": "Connect to Slack"}      }

    ],    },

    "backlog_items": [    "AlignmentAgent": [

      {"id": "T-1", "title": "Add dark mode", "description": "Implement dark theme"},      {

      {"id": "T-2", "title": "Slack integration", "description": "Two-way sync"}        "id": "F1",

    ],        "title": "Smart daily priority list",

    "project_key": "PRISM"        "supports_needs": [

  }          "Don't want to miss deadlines",

}          "Want all tasks in one place"

```        ],

        "supports_goals": ["Increase weekly active users"],

**Output:**        "alignment_score": "High",

```json        "comments": "Directly addresses core user need and drives daily engagement"

{      },

  "TicketToStoryAgent": [      {

    {        "id": "F2",

      "id": "T-1",        "title": "Calendar sync with LMS deadlines",

      "user_story": "As a user, I want to switch to dark mode to reduce eye strain",        "supports_needs": ["Don't want to miss deadlines"],

      "acceptance_criteria": [        "supports_goals": [

        "Given I am on any page",          "Increase weekly active users",

        "When I click dark mode toggle",          "Grow paid subscriptions"

        "Then interface switches to dark colors"        ],

      ]        "alignment_score": "High",

    }        "comments": "Solves critical pain point and can be premium feature"

  ],      }

  "BacklogPrioritizationAgent": {    ]

    "items": [  },

      {  "error": null

        "id": "T-2",}

        "title": "Slack integration",```

        "priority_label": "Next",

        "impact": "High",**Response (200 OK) - Failed:**

        "effort": "High",

        "confidence": "Medium",```json

        "rationale": "Significantly enhances productivity by streamlining workflows"{

      }  "job_id": "job-a1b2c3d4-e5f6-7890-abcd-ef1234567890",

    ],  "status": "failed",

    "ordering": ["T-2", "T-1"]  "current_step": null,

  },  "outputs": null,

  "JiraStoryCreationAgent": [  "error": "BrainstormingAgent: Missing required input: problem_brief"

    {}

      "original_id": "T-1",```

      "jira_key": "PRISM-6",

      "jira_url": "https://prism-hackutd.atlassian.net/browse/PRISM-6"**Error Responses:**

    },

    {- **404 Not Found:** Job ID does not exist

      "original_id": "T-2",

      "jira_key": "PRISM-7",```json

      "jira_url": "https://prism-hackutd.atlassian.net/browse/PRISM-7"{

    }  "detail": "Job not found: job-invalid-id"

  ]}

}```

````

---

---

### 3. Get Granular Agent Result

### Prototyping

**3 Agents:** Wireframe Spec → HTML Mockup → Test Cases**Endpoint:** `GET /v1/workflows/results/{job_id}/agent/{agent_name}`

````json**Description:** Retrieves the specific output of a single agent from a completed workflow run. This allows the frontend to render individual node results on demand without fetching the entire workflow output.

{

  "workflow_name": "Prototyping",**URL Parameters:**

  "inputs": {

    "page_goal": "User dashboard showing task overview and team activity",| Parameter  | Type   | Required | Description                                                          |

    "key_elements": ["Task list", "Team status", "Quick actions", "Notifications"],| ---------- | ------ | -------- | -------------------------------------------------------------------- |

    "constraints": "Mobile-friendly, accessible",| job_id     | string | Yes      | The job ID of the completed workflow                                 |

    "user_story": "As a PM, I want to see my team's tasks organized by priority",| agent_name | string | Yes      | The exact name of the agent (e.g., "CustomerFeedbackSynthesisAgent") |

    "acceptance_criteria": [

      "Given I am logged in as a PM",**Example Request:**

      "When I view the dashboard",

      "Then I should see tasks sorted by priority"```

    ]GET /v1/workflows/results/job-a1b2c3d4-e5f6-7890-abcd-ef1234567890/agent/QuickMarketSizingAgent

  }```

}

```**Response (200 OK):**



---Returns the raw JSON output of the specified agent:



### GTM```json

**4 Agents:** Persona Development → GTM Strategy → Release Notes → Stakeholder Comm{

  "assumptions": [

```json    "~20M college students in the US",

{    "~30% would use a productivity app",

  "workflow_name": "GTM",    "$5/month subscription"

  "inputs": {  ],

    "product_context": "AI-powered task management for remote teams",  "numbers": {

    "segments": [    "tam": {

      {"name": "Remote managers", "needs": ["Team visibility", "Progress tracking"]}      "value": 1200000000,

    ],      "explanation": "20M students × $5/mo × 12 months = $1.2B annually"

    "research_snippets": ["60% of teams now hybrid", "Async-first becoming standard"],    },

    "product_brief": "Launch AI scheduling and Slack integration",    "sam": {

    "launch_goal": "Beta launch to 1000 users in Q1",      "value": 360000000,

    "features": [      "explanation": "30% adoption × TAM = $360M"

      {"name": "AI scheduler", "benefit": "Automated meeting coordination"},    },

      {"name": "Slack sync", "benefit": "Real-time task updates"}    "som": {

    ],      "value": 18000000,

    "launch_status": "In development, targeting Q1 2025"      "explanation": "Conservative 5% market share in year 1 = $18M"

  }    }

}  }

```}

````

---

**Error Responses:**

### BacklogGrooming

**1 Agent:** Cluster and prioritize tickets- **404 Not Found:** Job ID does not exist

`json`json

{{

"workflow_name": "BacklogGrooming", "detail": "Job not found: job-invalid-id"

"inputs": {}

    "raw_tickets": [```

      {"id": "T-1", "source": "Support", "title": "Dark mode", "body": "Add dark theme"},

      {"id": "T-2", "source": "Sales", "title": "SSO login", "body": "Enterprise SSO"}- **400 Bad Request:** Job is not yet complete

    ]

}```json

}{

````"detail": "Job is not complete yet. Status: running"

}

---```



### MeetingCopilot- **404 Not Found:** Agent name not found in job outputs

**1 Agent:** Extract insights from notes

```json

```json{

{  "detail": "Agent 'InvalidAgent' not found in job outputs. Available: ['BrainstormingAgent', 'QuickMarketSizingAgent', ...]"

  "workflow_name": "MeetingCopilot",}

  "inputs": {```

    "meeting_notes": "Sprint planning meeting. Discussed Q1 priorities. Team raised concerns about timeline. Action: Review velocity assumptions."

  }---

}

```### 4. List Available Workflows



---**Endpoint:** `GET /v1/workflows/available`



### OKRAlignment**Description:** Provides the frontend with a list of all runnable workflows, their descriptions, and required inputs. This enables dynamic workflow discovery and UI generation.

**1 Agent:** Align backlog to OKRs

**Example Request:**

```json

{```

  "workflow_name": "OKRAlignment",GET /v1/workflows/available

  "inputs": {```

    "okrs": [

      {"objective": "Increase user engagement", "key_results": ["20% DAU growth"]}**Response (200 OK):**

    ],

    "backlog_items": [| Field     | Type  | Description                                    |

      {"id": "B-1", "title": "Add notifications", "description": "Push notifications"}| --------- | ----- | ---------------------------------------------- |

    ]| workflows | array | List of available workflow information objects |

  }

}Each workflow object contains:

````

| Field | Type | Description |

---| --------------- | ------ | ---------------------------------------------------- |

| name | string | Workflow identifier used in run requests |

## Error Responses| description | string | Human-readable description of what the workflow does |

| required_inputs | array | List of required input field names |

**400 Bad Request:**

`json`json

{{

"detail": "Unknown workflow: InvalidWorkflow. Available: [...]" "workflows": [

} {

````"name": "ProductStrategy",

      "description": "Brainstorm ideas, size markets, plan scenarios, and align with goals.",

**404 Not Found:**      "required_inputs": [

```json        "problem_brief",

{        "market_context",

  "detail": "Job not found: job-invalid-id"        "product_description",

}        "uncertainties",

```        "customer_needs",

        "business_goals",

**500 Internal Server Error:**        "ideas"

```json      ]

{    },

  "detail": "BrainstormingAgent: Missing required input: problem_brief"    {

}      "name": "MarketResearch",

```      "description": "Synthesize customer feedback, analyze competitors, identify trends, and create executive brief.",

      "required_inputs": ["feedback_items", "competitors", "trend_notes"]

---    },

    {

## Frontend Integration Tips      "name": "Requirements",

      "description": "Convert tickets to stories, refine, prioritize, and create in Jira.",

1. **Polling:** Poll `/status/{job_id}` every 1-2 seconds while `status === "running"`      "required_inputs": ["raw_tickets", "project_key"]

2. **Timeout:** Set 5-minute timeout for complex workflows    },

3. **Granular Loading:** Use `/results/{job_id}/agent/{agent_name}` to load individual nodes    {

4. **Error Display:** Show `error` field from status response      "name": "Prototyping",

5. **Iterative Refinement:** Store `job_id` and allow users to provide feedback      "description": "Generate wireframes, HTML mockups, and test cases.",

      "required_inputs": [

---        "page_goal",

        "key_elements",

## Environment Setup        "user_story",

        "acceptance_criteria"

```bash      ]

# .env (in root directory)    },

GEMINI_API_KEY=your-key-here    {

GEMINI_MODEL=gemini-2.5-flash-lite      "name": "GTM",

      "description": "Develop personas, create GTM strategy, write release notes, and communicate with stakeholders.",

# Optional: For Jira workflows      "required_inputs": [

JIRA_BASE_URL=https://your-instance.atlassian.net        "product_context",

JIRA_EMAIL=your-email@example.com        "segments",

JIRA_API_TOKEN=your-token        "research_snippets",

```        "product_brief",

        "launch_goal",

---        "features",

        "launch_status"

Built with FastAPI + LangGraph + Google Gemini for **HackUTD 2025** 🚀      ]

    },
    {
      "name": "BacklogGrooming",
      "description": "Cluster tickets and generate canonical stories with priorities.",
      "required_inputs": ["raw_tickets"]
    },
    {
      "name": "SprintPlanning",
      "description": "Generate sprint plan with goal, rationale, and risks.",
      "required_inputs": ["selected_items", "team_velocity"]
    },
    {
      "name": "CrossTeamAlignment",
      "description": "Create cross-team alignment report from team updates.",
      "required_inputs": ["team_updates"]
    },
    {
      "name": "MeetingCopilot",
      "description": "Extract insights from meeting notes: summary, decisions, actions.",
      "required_inputs": ["meeting_notes"]
    },
    {
      "name": "OKRAlignment",
      "description": "Align backlog items to OKRs and identify gaps.",
      "required_inputs": ["okrs", "backlog_items"]
    },
    {
      "name": "MetricsReporting",
      "description": "Generate metrics report with insights and recommendations.",
      "required_inputs": ["metrics_data", "time_period"]
    }
  ]
}
````

---

## Common Workflow Input Structures

### ProductStrategy Workflow

```json
{
  "problem_brief": "string - Description of the problem/opportunity",
  "market_context": "string - Market context for sizing",
  "product_description": "string - Product description",
  "uncertainties": ["array of strings - Key uncertainties"],
  "customer_needs": ["array of strings - Customer needs"],
  "business_goals": ["array of strings - Business goals"],
  "ideas": [{ "id": "string", "title": "string" }],
  "n_ideas": "number - Optional, defaults to 6"
}
```

### MarketResearch Workflow

```json
{
  "feedback_items": [
    {
      "id": "string",
      "source": "string",
      "segment": "string",
      "feedback": "string"
    }
  ],
  "competitors": [
    {
      "name": "string",
      "notes": "string"
    }
  ],
  "trend_notes": ["array of strings - Trend observations"]
}
```

### Requirements Workflow

```json
{
  "raw_tickets": [
    {
      "id": "string",
      "title": "string",
      "body": "string"
    }
  ],
  "project_key": "string - Jira project key (e.g., 'PROJ')"
}
```

### BacklogGrooming Workflow

```json
{
  "raw_tickets": [
    {
      "id": "string",
      "source": "string",
      "title": "string",
      "body": "string"
    }
  ]
}
```

### MeetingCopilot Workflow

```json
{
  "meeting_notes": "string - Raw meeting transcript or notes"
}
```

---

## Environment Variables

The backend requires the following environment variables:

| Variable           | Description            | Required                 |
| ------------------ | ---------------------- | ------------------------ |
| OPENROUTER_API_KEY | API key for OpenRouter | Yes                      |
| JIRA_BASE_URL      | Jira instance URL      | Yes (for Jira workflows) |
| JIRA_EMAIL         | Jira user email        | Yes (for Jira workflows) |
| JIRA_API_TOKEN     | Jira API token         | Yes (for Jira workflows) |

**Example .env file:**

```
OPENROUTER_API_KEY=sk-or-v1-abc123...
JIRA_BASE_URL=https://your-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-jira-api-token
```

---

## Running the Backend

### Installation

```bash
cd app
pip install -r requirements.txt
```

### Start the Server

```bash
# Development mode with auto-reload
python main.py

# Or with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Access API Documentation

Once running, visit:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Workflow Architecture

All workflows follow a consistent pattern:

1. **Client submits workflow request** → Receives `job_id`
2. **Backend executes workflow asynchronously** → Updates job status
3. **Client polls status endpoint** → Checks progress
4. **On completion** → Client retrieves full outputs or individual agent results
5. **For iteration** → Client submits re-run request with feedback

Each workflow is implemented as a LangGraph state machine where:

- **State** contains inputs, outputs, errors, and feedback
- **Agents** are nodes that process state and produce outputs
- **Edges** define the execution order
- **Outputs** are keyed by agent name for granular retrieval

---

## Error Handling

All errors follow FastAPI's standard error response format:

```json
{
  "detail": "Human-readable error message"
}
```

Common HTTP status codes:

- **200 OK:** Successful request
- **202 Accepted:** Workflow started successfully
- **400 Bad Request:** Invalid input or workflow configuration
- **404 Not Found:** Resource (job or agent) not found
- **500 Internal Server Error:** Unexpected server error

---

## Notes for Frontend Integration

1. **Polling Strategy:** Poll the status endpoint every 1-2 seconds while `status === "running"`
2. **Timeout Handling:** Implement reasonable timeouts (e.g., 5 minutes for complex workflows)
3. **Error Display:** Show user-friendly error messages from the `error` field
4. **Granular Rendering:** Use the agent-specific endpoint to load individual results on-demand
5. **Iterative Refinement:** Store previous `job_id` and allow users to provide feedback for re-runs

---

## Version History

- **v1.0.0** - Initial release with 11 workflows and 4 core API endpoints
