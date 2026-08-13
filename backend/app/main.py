import json
import os
import re
import textwrap
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple
from pathlib import Path
import requests
from requests.auth import HTTPBasicAuth

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Load environment variables from .env file in root directory
try:
    from dotenv import load_dotenv
    # Get the root directory (two levels up from app/main.py)
    root_dir = Path(__file__).parent.parent.parent
    env_path = root_dir / '.env'
    load_dotenv(dotenv_path=env_path)
    print(f"Loading .env from: {env_path}")
    print(f".env exists: {env_path.exists()}")
except ImportError:
    print("python-dotenv not installed, skipping .env file loading")

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - optional dependency for local dev
    OpenAI = None  # type: ignore

API_BASE_URL = os.getenv("NVIDIA_API_BASE_URL", "https://integrate.api.nvidia.com/v1")
API_KEY = os.getenv("NVIDIA_API_KEY")

if not API_KEY:
    print(
        "WARNING: NVIDIA_API_KEY is not set. The server will start and the graph "
        "will render, but any agent run will fail with HTTP 503. "
        "Set it in .env at the project root - see README 'Environment Setup'."
    )

# JIRA Configuration
JIRA_BASE_URL = os.getenv("JIRA_BASE_URL", "")
JIRA_EMAIL = os.getenv("JIRA_EMAIL", "")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN", "")

# Debug print to verify JIRA credentials are loaded
if JIRA_BASE_URL and JIRA_EMAIL and JIRA_API_TOKEN:
    print(f"✓ JIRA credentials loaded successfully")
    print(f"  Base URL: {JIRA_BASE_URL}")
    print(f"  Email: {JIRA_EMAIL}")
else:
    print("⚠ JIRA credentials not fully configured")
    print(f"  Base URL configured: {bool(JIRA_BASE_URL)}")
    print(f"  Email configured: {bool(JIRA_EMAIL)}")
    print(f"  API Token configured: {bool(JIRA_API_TOKEN)}")

SYSTEM_PROMPT = "You are a product strategist. Always respond with valid JSON."

FEATURE_STORE_PATH = os.getenv(
    "FEATURE_STORE_PATH",
    os.path.join(os.path.dirname(__file__), "data", "features.json"),
)

# Global offset for all node positions - adjust this to shift entire graph
GRAPH_OFFSET_X = -200.0
GRAPH_OFFSET_Y = 0


class AgentQueryRequest(BaseModel):
    agent_id: str
    prompt: str
    feature: Optional[str] = None
    parent_output: Optional[Any] = None
    derived_uncertainties: Optional[List[str]] = None
    derived_customer_needs: Optional[List[str]] = None
    derived_business_goals: Optional[List[str]] = None
    supporting_outputs: Optional[Dict[str, Any]] = None


class AgentNodeResponse(BaseModel):
    id: str
    label: str
    description: str
    workflow: str
    node_type: str
    focus: str
    position: Dict[str, float]
    input_instructions: str
    input_example: Dict[str, Any]


class AgentEdgeResponse(BaseModel):
    id: str
    source: str
    target: str
    label: str | None = None


class AgentQueryResponse(BaseModel):
    agent_id: str
    agent_label: str
    workflow: str
    output: Any
    raw: str


class AgentGraphResponse(BaseModel):
    nodes: List[AgentNodeResponse]
    edges: List[AgentEdgeResponse]


class StrategyPipelineRequest(BaseModel):
    feature: str
    n_ideas: Optional[int] = None
    uncertainties: Optional[List[str]] = None
    customer_needs: Optional[List[str]] = None
    business_goals: Optional[List[str]] = None


class StrategyPipelineResponse(BaseModel):
    feature: str
    agent_results: List[AgentQueryResponse]
    derived_uncertainties: List[str]
    derived_customer_needs: List[str]
    derived_business_goals: List[str]


class ConvergeRequest(BaseModel):
    feature: str
    agent_outputs: Dict[str, Any]


class ConvergeResponse(BaseModel):
    feature: str
    summary: AgentQueryResponse


class BranchConvergeBranch(BaseModel):
    output: Any
    status: Optional[str] = None
    title: Optional[str] = None
    node_id: Optional[str] = None
    raw: Optional[str] = None
    agent_label: Optional[str] = None
    workflow: Optional[str] = None


class BranchConvergeRequest(BaseModel):
    agent_id: str
    feature: str
    branch_outputs: List[BranchConvergeBranch]
    parent_output: Optional[Any] = None


AgentPromptBuilder = Callable[[Dict[str, Any]], str]


class FeatureCreateRequest(BaseModel):
    title: str
    description: str


class FeatureResponse(BaseModel):
    id: str
    title: str
    description: str
    created_at: str
    updated_at: Optional[str] = None
    agent_results: Optional[Dict[str, Any]] = None
    branch_runs: Optional[Dict[str, Any]] = None
    status_overrides: Optional[Dict[str, Any]] = None
    active_feature: Optional[str] = None
    jira_project_key: Optional[str] = None


class FeatureUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    agent_results: Optional[Dict[str, Any]] = None
    branch_runs: Optional[Dict[str, Any]] = None
    status_overrides: Optional[Dict[str, Any]] = None
    active_feature: Optional[str] = None
    jira_project_key: Optional[str] = None


class PipelineSelectionRequest(BaseModel):
    feature: str
    pipeline_id: str


class PipelineInfo(BaseModel):
    id: str
    name: str
    description: str
    agent_ids: List[str]


class JiraNotification(BaseModel):
    message: str
    jira_key: Optional[str] = None
    jira_url: Optional[str] = None
    success: bool


class FeatureUpdateResponse(BaseModel):
    feature: FeatureResponse
    jira_notifications: List[JiraNotification] = []


class FeatureCreateResponse(BaseModel):
    feature: FeatureResponse
    jira_project_created: bool = False
    jira_project_key: Optional[str] = None
    jira_project_url: Optional[str] = None
    jira_message: Optional[str] = None


AGENT_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "brainstorm": {
        "node": {
            "id": "brainstorm",
            "label": "Idea Brainstormer",
            "description": "Generate structured product ideas from a brief, mirroring the notebook helper.",
            "workflow": "Project & Ideation",
            "node_type": "start",
            "focus": "Transform a short brief into several product ideas with risks and value props.",
            "position": {"x": -570.0 + GRAPH_OFFSET_X, "y": -110.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Describe the brief or adjustments you want in plain language. Mention constraints or how many ideas to explore if relevant.",
            "input_example": {
                "brief": "Students struggle to track assignments across many tools.",
                "n_ideas": 6,
            },
        },
        "fallback": [
            {
                "name": "Adaptive Agenda",
                "one_liner": "AI assistant that unifies LMS, email, and chat deadlines into one prioritized view.",
                "target_users": ["Full-time undergrads", "Busy student leaders"],
                "key_value": "Automatically syncs academic tasks and recommends daily focus blocks.",
                "key_risks": ["University integration hurdles", "Over-reliance on AI prioritization"],
            },
            {
                "name": "Group Pulse Tracker",
                "one_liner": "Shared workspace that tracks group projects and nudges teammates before deadlines slip.",
                "target_users": ["Project-heavy courses", "Student club officers"],
                "key_value": "Combines chat, tasks, and history so everyone sees the same status updates.",
                "key_risks": ["Adoption friction from incumbent tools", "Notification fatigue"],
            },
            {
                "name": "AutoSync Study Coach",
                "one_liner": "Personalized study coach that plans weekly focus blocks and adapts when schedules change.",
                "target_users": ["Students balancing work and school", "Neurodivergent learners"],
                "key_value": "Surfaces prioritized task lists, time estimates, and nudges when commitments slip.",
                "key_risks": ["Requires reliable calendar access", "Potential over-dependence on suggestions"],
            },
        ],
    },
    "market-sizing": {
        "node": {
            "id": "market-sizing",
            "label": "Market Sizing Estimator",
            "description": "Run TAM / SAM / SOM estimates from lightweight assumptions.",
            "workflow": "Project & Ideation",
            "node_type": "undiscovered",
            "focus": "Quantify opportunity using explicit assumptions and dollar estimates.",
            "position": {"x": -570.0 + GRAPH_OFFSET_X, "y": 90.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Share the product context and any new assumptions you want considered in plain language.",
            "input_example": {
                "context": "Product: AI-powered student planner app for US college students. Revenue model: $5/month subscription.",
            },
        },
        "fallback": {
            "assumptions": [
                "18M U.S. undergrads with 70% smartphone adoption for productivity apps",
                "20% of students would trial an AI planning assistant at $5/month",
                "Retention stabilizes at 45% after onboarding improvements",
            ],
            "numbers": {
                "tam": {
                    "value": 756000000.0,
                    "explanation": "18M students * $5/month * 7 months of active need per year.",
                },
                "sam": {
                    "value": 189000000.0,
                    "explanation": "Target 30% of campuses open to third-party tools with similar adoption assumptions.",
                },
                "som": {
                    "value": 25515000.0,
                    "explanation": "Assumes capturing 15% of SAM with 45% retention after the first year.",
                },
            },
        },
    },
    "scenario-planning": {
        "node": {
            "id": "scenario-planning",
            "label": "Scenario Planner",
            "description": "Explore best, base, and worst case futures for the concept.",
            "workflow": "Project & Ideation",
            "node_type": "undiscovered",
            "focus": "Surface drivers and implications for wildly different future states.",
            "position": {"x": -570.0 + GRAPH_OFFSET_X, "y": 290.0 + GRAPH_OFFSET_Y},
            "input_instructions": "List uncertainties or shifts you want stress-tested. Plain language is welcome.",
            "input_example": {
                "product_desc": "AI copilot for student productivity that helps track tasks and study plans.",
                "uncertainties": [
                    "Student willingness to pay",
                    "Third-party LMS integration approvals",
                ],
            },
        },
        "fallback": {
            "best_case": {
                "name": "Campus essential",
                "description": "Universities accelerate integrations and students embrace the assistant as a trusted planner.",
                "key_drivers": [
                    "Rapid LMS partnerships",
                    "Viral student communities",
                ],
                "product_implications": [
                    "Double down on integrations and campus ambassadors",
                    "Launch premium retention add-ons",
                ],
                "metrics_outlook": "Activation tops 60% with subscription conversion above 20%.",
            },
            "base_case": {
                "name": "Focused traction",
                "description": "Steady growth in tech-forward campuses while others lag due to procurement hurdles.",
                "key_drivers": [
                    "Selective campus onboarding",
                    "Word-of-mouth among study-heavy majors",
                ],
                "product_implications": [
                    "Prioritize self-serve onboarding",
                    "Invest in success playbooks for academic advisors",
                ],
                "metrics_outlook": "Activation ~40% with moderate subscription uptake.",
            },
            "worst_case": {
                "name": "Crowded shelf",
                "description": "Big platforms replicate core value while campuses tighten access to external tools.",
                "key_drivers": [
                    "Vendor lock-in from incumbents",
                    "Student privacy pushback",
                ],
                "product_implications": [
                    "Focus on differentiated planning intelligence",
                    "Develop offline-first workflows",
                ],
                "metrics_outlook": "Activation slips below 20% with churn pressure.",
            },
        },
    },
    "alignment-mapper": {
        "node": {
            "id": "alignment-mapper",
            "label": "Needs & Goals Mapper",
            "description": "Align customer needs with business goals to evaluate ideas.",
            "workflow": "Project & Ideation",
            "node_type": "undiscovered",
            "focus": "Reveal which ideas best serve customer pains and company objectives.",
            "position": {"x": -570.0 + GRAPH_OFFSET_X, "y": 490.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Share any new needs or goals. The agent will map how candidate ideas line up.",
            "input_example": {
                "customer_needs": [
                    "I don’t want to miss deadlines.",
                    "I need help prioritizing what to do today.",
                ],
                "business_goals": [
                    "Increase weekly active users.",
                    "Reduce churn in first 30 days.",
                ],
                "ideas": [
                    {"id": "F1", "title": "Smart daily priority list"},
                    {"id": "F2", "title": "Calendar sync with LMS deadlines"},
                ],
            },
        },
        "fallback": [
            {
                "id": "F1",
                "title": "Smart daily priority list",
                "supports_needs": ["I don’t want to miss deadlines."],
                "supports_goals": ["Increase weekly active users."],
                "alignment_score": "High",
                "comments": "Clear value for deadline management and retention.",
            }
        ],
    },
    "story-refinement": {
        "node": {
            "id": "story-refinement",
            "label": "Story Refinement Agent",
            "description": "Turn a rough user story into a development-ready artifact with criteria and questions.",
            "workflow": "Requirements & Development",
            "node_type": "undiscovered",
            "focus": "Produce refined user stories with acceptance criteria and clarifications.",
            "position": {"x": -90.0 + GRAPH_OFFSET_X, "y": -30.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Paste a rough user story or describe the capability. Mention any edge cases to explore.",
            "input_example": {
                "user_story": "As a student, I want a daily priority list so I can focus on what matters today.",
                "notes": "Consider calendar conflicts and overdue tasks.",
            },
        },
        "fallback": {
            "refined_story": "As a busy undergraduate, I need a consolidated daily plan that adapts to class deadlines so I stay on track without juggling multiple tools.",
            "acceptance_criteria": [
                "Given synced assignments, when the day starts then the student sees a prioritized list with time estimates.",
                "When a new deadline arrives mid-day, the plan reprioritizes and highlights the change.",
            ],
            "edge_cases": [
                "No assignments available for the day",
                "Multiple tasks with identical priority",
            ],
            "clarifying_questions": [
                "Do we block out calendar time automatically or only suggest time windows?",
                "How should conflicts with personal events be treated?",
            ],
            "development_notes": [
                "Ensure integrations gracefully handle partial data",
                "Provide analytics hooks for completion tracking",
            ],
        },
    },
    "backlog-prioritization": {
        "node": {
            "id": "backlog-prioritization",
            "label": "Backlog Prioritization Agent",
            "description": "Score backlog items with Now/Next/Later, impact, effort, and confidence.",
            "workflow": "Requirements & Development",
            "node_type": "undiscovered",
            "focus": "Recommend implementation order using stored feature backlog context.",
            "position": {"x": -90.0 + GRAPH_OFFSET_X, "y": 250.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Describe what kind of prioritization lens you want (e.g., focus on retention).",
            "input_example": {
                "guidance": "Highlight features that reduce churn for first 30 days.",
            },
        },
        "fallback": [
            {
                "id": "F1",
                "title": "Smart daily priority list",
                "priority": "Now",
                "impact": "High",
                "effort": "Medium",
                "confidence": 0.7,
                "rationale": "Directly addresses core student pain with clear demand signals.",
                "next_step": "Define MVP scope and partner campus pilot.",
            }
        ],
    },
    "competitor-analysis": {
        "node": {
            "id": "competitor-analysis",
            "label": "Competitor Analysis Agent",
            "description": "Structure notes about competitors into strengths, weaknesses, and gaps.",
            "workflow": "Customer & Market Research",
            "node_type": "undiscovered",
            "focus": "Clarify differentiation opportunities from messy research notes.",
            "position": {"x": 390.0 + GRAPH_OFFSET_X, "y": -30.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Drop in competitor notes or observations. Bullet lists are fine.",
            "input_example": {
                "notes": "Notion has collaborative docs but weak nudges. Google Tasks is lightweight but siloed.",
            },
        },
        "fallback": {
            "landscape_summary": "Established productivity suites own horizontal planning, leaving gaps in proactive academic guidance.",
            "competitors": [
                {
                    "name": "Notion",
                    "strengths": ["Flexible workspace", "Strong community templates"],
                    "weaknesses": ["No automated prioritization", "Setup requires power users"],
                    "differentiators": ["Position around academic-specific structure"],
                }
            ],
            "market_gaps": ["Trusted academic prioritization assistant", "Unified view of coursework obligations"],
            "opportunities": ["Bundle integrations with campus systems", "Offer advisor co-pilot mode"],
        },
    },
    "industry-trends": {
        "node": {
            "id": "industry-trends",
            "label": "Industry Trends Synthesis Agent",
            "description": "Cluster trend signals into themes plus risks and opportunities.",
            "workflow": "Customer & Market Research",
            "node_type": "undiscovered",
            "focus": "Turn scattered trend notes into actionable outlooks.",
            "position": {"x": 390.0 + GRAPH_OFFSET_X, "y": 250.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Share trend snippets, articles, or quotes. The agent will cluster them.",
            "input_example": {
                "signals": [
                    "Universities investing in AI advising tools",
                    "Students expecting mobile-first planning",
                ],
            },
        },
        "fallback": {
            "themes": [
                {
                    "name": "Institutional AI adoption",
                    "summary": "Campuses pilot AI copilots to scale advising.",
                    "signals": ["RFPs for advising assistants", "Partnership announcements"],
                }
            ],
            "risks": ["Heightened scrutiny on data privacy"],
            "opportunities": ["Offer transparent controls for administrators", "Provide compliance-ready audit trails"],
            "watch_signals": ["Policy shifts on AI in classrooms", "Competitor funding rounds"],
        },
    },
    "test-case-generator": {
        "node": {
            "id": "test-case-generator",
            "label": "Test Case Generator Agent",
            "description": "Generate manual tests, Gherkin scenarios, and automation ideas from a user story.",
            "workflow": "Prototyping & Testing",
            "node_type": "undiscovered",
            "focus": "Expand acceptance criteria into actionable test coverage.",
            "position": {"x": 870.0 + GRAPH_OFFSET_X, "y": -30.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Provide the user story or acceptance criteria to cover. Mention target platforms if relevant.",
            "input_example": {
                "user_story": "As a student I want a daily priority list so I can plan my day.",
                "acceptance_criteria": ["Show overdue tasks first", "Update when class schedule changes"],
            },
        },
        "fallback": {
            "manual_tests": [
                {
                    "title": "Prioritized list renders on login",
                    "steps": [
                        "Log in as student with pending tasks",
                        "Observe list sorted by urgency",
                    ],
                    "expected": "Tasks appear with priority badges and due times.",
                }
            ],
            "gherkin_scenarios": [
                "Given a synced calendar when a new assignment is added then the list reprioritizes the day",
            ],
            "automation_candidates": [
                "API smoke test for priority scoring endpoint",
            ],
            "coverage_notes": "Ensure edge cases for days without assignments and overlapping events are covered.",
        },
    },
    "design-iteration": {
        "node": {
            "id": "design-iteration",
            "label": "Design Iteration Agent",
            "description": "Transform feedback into an updated wireframe specification and rationale.",
            "workflow": "Prototyping & Testing",
            "node_type": "undiscovered",
            "focus": "Digest user feedback and outline the next design revision.",
            "position": {"x": 870.0 + GRAPH_OFFSET_X, "y": 250.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Paste feedback highlights or usability notes. Mention desired design goals.",
            "input_example": {
                "feedback": [
                    "Students want clearer color coding for urgency",
                    "Reviewers struggled to find completed tasks",
                ],
            },
        },
        "fallback": {
            "updated_wireframe": {
                "summary": "Introduce urgency color badges and completed-task drawer.",
                "key_sections": [
                    "Header shows today's load and next class",
                    "Main list groups critical vs upcoming",
                ],
            },
            "changelog": [
                {
                    "change": "Added color-coded urgency pill next to each task",
                    "rationale": "Usability tests showed students scanning for urgency first.",
                }
            ],
            "open_questions": ["Do accessibility guidelines permit these color contrasts?"],
            "next_steps": ["Prototype updated layout", "Run follow-up test with 5 students"],
        },
    },
    "gtm-strategy": {
        "node": {
            "id": "gtm-strategy",
            "label": "GTM Strategy Agent",
            "description": "Craft positioning, messaging, channels, and launch phases.",
            "workflow": "Go-to-Market Execution",
            "node_type": "undiscovered",
            "focus": "Shape the go-to-market approach tailored to each audience.",
            "position": {"x": 1350.0 + GRAPH_OFFSET_X, "y": -70.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Share the product direction and launch goals. Mention target audiences if known.",
            "input_example": {
                "feature_summary": "AI planner for campus students that unifies deadlines and schedules.",
                "audiences": ["Students", "Academic advisors", "University buyers"],
            },
        },
        "fallback": {
            "positioning": "The first student planner that harmonizes campus systems into one adaptive plan.",
            "personas": [
                {
                    "name": "Student self-starter",
                    "messaging": "Stay ahead of every deadline with smart nudges and advisor-approved plans.",
                }
            ],
            "channels": ["Campus ambassador program", "Social proof via student creators"],
            "launch_phases": [
                {
                    "phase": "Beta pilots",
                    "activities": ["Select 3 universities", "Gather testimonial stories"],
                }
            ],
            "enablement_assets": ["One-sheet for advisors", "FAQ for IT/security"],
        },
    },
    "release-notes": {
        "node": {
            "id": "release-notes",
            "label": "Release Notes Agent",
            "description": "Draft release notes tailored to different audiences from completed work.",
            "workflow": "Go-to-Market Execution",
            "node_type": "undiscovered",
            "focus": "Summarize feature updates for users, support, and technical teams.",
            "position": {"x": 1350.0 + GRAPH_OFFSET_X, "y": 130.0 + GRAPH_OFFSET_Y},
            "input_instructions": "List shipped features or fixes. Include context if a certain audience needs details.",
            "input_example": {
                "updates": [
                    "Added LMS sync for Canvas",
                    "Improved calendar conflict resolution",
                ],
            },
        },
        "fallback": {
            "audience_summaries": {
                "end_users": ["Canvas deadlines now sync automatically within minutes."],
                "support": ["Expect questions about first sync timing; provide troubleshooting doc link."],
                "technical": ["New sync service uses incremental polling every 5 minutes."],
            },
            "callouts": ["Known issue: Blackboard integration still in beta"],
            "next_actions": ["Publish blog post", "Update in-app announcement"],
        },
    },
    "stakeholder-communication": {
        "node": {
            "id": "stakeholder-communication",
            "label": "Stakeholder Communication Agent",
            "description": "Create concise launch or status updates tuned for executives or internal teams.",
            "workflow": "Go-to-Market Execution",
            "node_type": "undiscovered",
            "focus": "Translate progress into clear updates with audience-specific tone.",
            "position": {"x": 1350.0 + GRAPH_OFFSET_X, "y": 330.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Share the latest milestones, risks, and the audience (e.g., execs).",
            "input_example": {
                "audience": "executive",
                "highlights": ["Canvas sync pilot launched", "Retention cohort tracking live"],
            },
        },
        "fallback": {
            "audience": "executive",
            "headline": "Student planner pilot expanding after successful Canvas sync launch.",
            "status_bullets": [
                "Canvas integration live with 200 pilot students",
                "Early retention cohort showing +18% weekly activity",
            ],
            "risks": ["Need security review for Blackboard connector"],
            "asks": ["Approve budget for security audit"],
        },
    },
    "convergence-hub": {
        "node": {
            "id": "convergence-hub",
            "label": "Convergence Synthesizer",
            "description": "Combine all agent insights into a single north-star recommendation.",
            "workflow": "Project & Ideation",
            "node_type": "end",
            "focus": "Summarize the journey and highlight prioritized next moves.",
            "position": {"x": 1450.0 + GRAPH_OFFSET_X, "y": 630.0 + GRAPH_OFFSET_Y},
            "input_instructions": "Provide collected agent outputs when you're ready to synthesize.",
            "input_example": {
                "feature": "Unified student planner",
                "agent_outputs": {
                    "brainstorm": [
                        {"name": "Adaptive Agenda"},
                        {"name": "Group Pulse Tracker"},
                    ],
                    "market-sizing": {
                        "numbers": {
                            "tam": {"value": 756000000},
                        }
                    },
                    "scenario-planning": {
                        "best_case": {"name": "Campus staple"},
                        "base_case": {"name": "Steady growth"},
                        "worst_case": {"name": "Crowded market"},
                    },
                    "alignment-mapper": [
                        {
                            "id": "F1",
                            "title": "Smart daily priority list",
                            "alignment_score": "High",
                            "comments": "Reduces deadline risk.",
                        }
                    ],
                },
            },
        },
        "fallback": {
            "final_feature": "Unified student commitment navigator",
            "summary": "Consolidates campus tasks, deadlines, and collaboration cues into a single AI-prioritized flow.",
            "recommended_actions": [
                "Prototype cross-tool ingestion with calendar and LMS integrations",
                "Validate pricing and premium unlocks with early adopters",
                "Design onboarding that highlights daily planning value",
            ],
            "risks": [
                "Integration timelines slipping due to vendor approvals",
                "Overwhelming students with complex automation without guardrails",
            ],
            "outstanding_questions": [
                "Which campuses have the most urgent unmet needs?",
                "How to differentiate from incumbent productivity suites?",
            ],
            "next_steps": [
                "Secure two pilot universities for integration partnerships",
                "Run willingness-to-pay survey with target segments",
            ],
            "alignment_insights": "Focus on daily prioritization and official deadline sync to drive activation and retention.",
        },
    },
}



AGENT_EDGES: List[AgentEdgeResponse] = [
    AgentEdgeResponse(id="edge-1", source="brainstorm", target="market-sizing", label="size it"),
    AgentEdgeResponse(id="edge-2", source="market-sizing", target="scenario-planning", label="stress scenarios"),
    AgentEdgeResponse(id="edge-3", source="scenario-planning", target="alignment-mapper", label="align"),
    AgentEdgeResponse(id="edge-4", source="alignment-mapper", target="story-refinement", label="refine"),
    AgentEdgeResponse(id="edge-5", source="story-refinement", target="backlog-prioritization", label="prioritize"),
    AgentEdgeResponse(id="edge-6", source="backlog-prioritization", target="competitor-analysis", label="analyze market"),
    AgentEdgeResponse(id="edge-7", source="competitor-analysis", target="industry-trends", label="synthesize"),
    AgentEdgeResponse(id="edge-8", source="industry-trends", target="test-case-generator", label="test it"),
    AgentEdgeResponse(id="edge-9", source="test-case-generator", target="design-iteration", label="iterate"),
    AgentEdgeResponse(id="edge-10", source="design-iteration", target="gtm-strategy", label="prepare launch"),
    AgentEdgeResponse(id="edge-11", source="gtm-strategy", target="release-notes", label="announce"),
    # AgentEdgeResponse(id="edge-12", source="gtm-strategy", target="stakeholder-communication", label="brief stakeholders"),
    AgentEdgeResponse(id="edge-13", source="release-notes", target="stakeholder-communication", label="share status"),
    AgentEdgeResponse(id="edge-14", source="stakeholder-communication", target="convergence-hub", label="synthesize"),
]


# Pipeline definitions based on workflow categories
PIPELINE_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "project-ideation": {
        "id": "project-ideation",
        "name": "Project & Ideation",
        "description": "Generate and validate product ideas from concept to alignment",
        "agent_ids": ["brainstorm", "market-sizing", "scenario-planning", "alignment-mapper"],
        "color": "rgba(34, 197, 164, 0.36)",
    },
    "requirements-development": {
        "id": "requirements-development",
        "name": "Requirements & Development",
        "description": "Refine stories and prioritize development backlog",
        "agent_ids": ["story-refinement", "backlog-prioritization"],
        "color": "rgba(125, 211, 252, 0.28)",
    },
    "customer-market-research": {
        "id": "customer-market-research",
        "name": "Customer & Market Research",
        "description": "Analyze competition and synthesize market trends",
        "agent_ids": ["competitor-analysis", "industry-trends"],
        "color": "rgba(250, 204, 21, 0.28)",
    },
    "prototyping-testing": {
        "id": "prototyping-testing",
        "name": "Prototyping & Testing",
        "description": "Generate tests and iterate on design feedback",
        "agent_ids": ["test-case-generator", "design-iteration"],
        "color": "rgba(196, 181, 253, 0.3)",
    },
    "go-to-market": {
        "id": "go-to-market",
        "name": "Go-to-Market Execution",
        "description": "Plan launch strategy and communicate with stakeholders",
        "agent_ids": ["gtm-strategy", "release-notes", "stakeholder-communication"],
        "color": "rgba(253, 164, 175, 0.28)",
    },
    "full-pipeline": {
        "id": "full-pipeline",
        "name": "Full Strategy Pipeline",
        "description": "Run all agents from ideation to convergence",
        "agent_ids": ["brainstorm", "market-sizing", "scenario-planning", "alignment-mapper"],
        "color": "rgba(168, 162, 158, 0.36)",
    },
}



def _extract_json(raw_text: str) -> Any | None:
    if not raw_text:
        return None

    candidate = raw_text
    if "```" in raw_text:
        match = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", raw_text)
        if match:
            candidate = match.group(1)

    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _invoke_model(prompt_text: str) -> Tuple[str, Any | None]:
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail=(
                "NVIDIA_API_KEY is not set. Add it to .env at the project root "
                "and restart the backend. See README 'Environment Setup'."
            ),
        )
    if OpenAI is not None:
        client = OpenAI(api_key=API_KEY, base_url=API_BASE_URL)
        response = client.chat.completions.create(
            model="nvidia/llama-3.1-nemotron-ultra-253b-v1",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt_text},
            ],
            temperature=0.6,
            top_p=0.95,
            max_tokens=4096,
        )
        message = response.choices[0].message
        raw = getattr(message, "reasoning_content", None) or message.content  # type: ignore[attr-defined]
        if raw:
            parsed = _extract_json(raw)
            if parsed is not None:
                return raw, parsed
        return raw or "", None
    return "", None


def _split_freeform_items(text: str) -> List[str]:
    if not text:
        return []
    parts = re.split(r'(?:\n|\r|•|;|\?|!|\.|-\s+|\d+\.|"|,)', text)
    cleaned = [part.strip() for part in parts if part and part.strip()]
    return [item for item in cleaned if len(item) > 1]


def _infer_count_from_text(text: str, default: int = 6) -> int:
    match = re.search(r"(\d+)(?:\s+|-)ideas?", text, re.IGNORECASE)
    if not match:
        match = re.search(r"ideas?\s*(?:for|of)?\s*(\d+)", text, re.IGNORECASE)
    if match:
        try:
            value = int(match.group(1))
            return max(1, min(value, 12))
        except ValueError:  # pragma: no cover - defensive
            return default
    return default


def _ensure_feature_store() -> None:
    directory = os.path.dirname(FEATURE_STORE_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    if not os.path.exists(FEATURE_STORE_PATH):
        with open(FEATURE_STORE_PATH, "w", encoding="utf-8") as handle:
            json.dump({"features": []}, handle)


def _load_feature_records() -> List[Dict[str, Any]]:
    _ensure_feature_store()
    try:
        with open(FEATURE_STORE_PATH, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (json.JSONDecodeError, FileNotFoundError):
        payload = {}

    records = payload.get("features") if isinstance(payload, dict) else []
    if isinstance(records, list):
        return [record for record in records if isinstance(record, dict)]
    return []


def _dump_feature_records(records: List[Dict[str, Any]]) -> None:
    _ensure_feature_store()
    with open(FEATURE_STORE_PATH, "w", encoding="utf-8") as handle:
        json.dump({"features": records}, handle, indent=2)


def _safe_branch_runs(payload: Any) -> Dict[str, List[Dict[str, Any]]]:
    if not isinstance(payload, dict):
        return {}
    cleaned: Dict[str, List[Dict[str, Any]]] = {}
    for key, value in payload.items():
        if not isinstance(value, list):
            continue
        branch_entries: List[Dict[str, Any]] = []
        for entry in value:
            if isinstance(entry, dict):
                normalized = {
                    "node_id": entry.get("node_id"),
                    "status": entry.get("status"),
                    "node_type": entry.get("node_type"),
                    "title": entry.get("title"),
                    "response": entry.get("response"),
                }
                branch_entries.append(normalized)
        if branch_entries:
            cleaned[str(key)] = branch_entries
    return cleaned


def _safe_status_overrides(payload: Any) -> Dict[str, Dict[str, Any]]:
    if not isinstance(payload, dict):
        return {}
    cleaned: Dict[str, Dict[str, Any]] = {}
    for key, value in payload.items():
        if isinstance(value, dict):
            status = value.get("status")
            node_type = value.get("nodeType") or value.get("node_type")
            cleaned[str(key)] = {
                "status": status,
                "nodeType": node_type,
            }
    return cleaned


def _safe_agent_results(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return {}


def _coerce_feature(record: Dict[str, Any]) -> FeatureResponse:
    title = str(record.get("title") or "Unnamed feature").strip()
    description = str(record.get("description") or "").strip()
    if not description:
        description = title
    created_at = str(record.get("created_at") or datetime.utcnow().isoformat() + "Z")
    identifier = str(record.get("id") or uuid.uuid4().hex)
    updated_at = record.get("updated_at")
    if updated_at:
        updated_at = str(updated_at)
    agent_results = _safe_agent_results(record.get("agent_results"))
    branch_runs = _safe_branch_runs(record.get("branch_runs"))
    status_overrides = _safe_status_overrides(record.get("status_overrides"))
    active_feature = record.get("active_feature")
    if active_feature is not None:
        active_feature = str(active_feature)
    jira_project_key = record.get("jira_project_key")
    if jira_project_key is not None:
        jira_project_key = str(jira_project_key)

    return FeatureResponse(
        id=identifier,
        title=title,
        description=description,
        created_at=created_at,
        updated_at=updated_at,
        agent_results=agent_results or None,
        branch_runs=branch_runs or None,
        status_overrides=status_overrides or None,
        active_feature=active_feature or None,
        jira_project_key=jira_project_key or None,
    )


def _merge_feature_record(record: Dict[str, Any], payload: FeatureUpdateRequest) -> Dict[str, Any]:
    next_record = dict(record)

    if payload.title is not None:
        title = payload.title.strip()
        if not title:
            raise HTTPException(status_code=400, detail="Field 'title' cannot be empty.")
        next_record["title"] = title

    if payload.description is not None:
        description = payload.description.strip()
        if not description:
            raise HTTPException(status_code=400, detail="Field 'description' cannot be empty.")
        next_record["description"] = description

    if payload.agent_results is not None:
        agent_results = _safe_agent_results(payload.agent_results)
        next_record["agent_results"] = agent_results

    if payload.branch_runs is not None:
        branch_runs = _safe_branch_runs(payload.branch_runs)
        next_record["branch_runs"] = branch_runs

    if payload.status_overrides is not None:
        status_overrides = _safe_status_overrides(payload.status_overrides)
        next_record["status_overrides"] = status_overrides

    if payload.active_feature is not None:
        next_record["active_feature"] = payload.active_feature.strip()

    if payload.jira_project_key is not None:
        next_record["jira_project_key"] = payload.jira_project_key.strip()

    next_record["updated_at"] = datetime.utcnow().isoformat() + "Z"
    return next_record


def _choose_ideas_from_support(support: Any) -> List[Dict[str, Any]]:
    if isinstance(support, list):
        return _safe_list_of_dicts(support)
    return []


def _build_freeform_payload(agent_id: str, request: AgentQueryRequest, freeform: str) -> Dict[str, Any]:
    feature = (request.feature or "").strip()
    parent_output = request.parent_output
    supporting = request.supporting_outputs or {}
    supporting_ideas = _choose_ideas_from_support(parent_output)
    if not supporting_ideas and isinstance(supporting.get("brainstorm"), list):
        supporting_ideas = _safe_list_of_dicts(supporting["brainstorm"])

    if agent_id == "brainstorm":
        n_ideas = _infer_count_from_text(freeform)
        brief_sections = []
        if feature:
            brief_sections.append(feature)
        if freeform:
            if feature and freeform not in feature:
                brief_sections.append(f"Additional guidance: {freeform}")
            elif not feature:
                brief_sections.append(freeform)
        brief = "\n\n".join(section.strip() for section in brief_sections if section.strip())
        if not brief:
            brief = freeform or feature or "Refine the concept we previously discussed."
        return {"brief": brief, "n_ideas": n_ideas}

    if agent_id == "market-sizing":
        idea = _choose_primary_idea(supporting_ideas)
        context = _format_market_context(feature or "New product opportunity", idea)
        additions: List[str] = []
        if freeform:
            additions.append("Product manager guidance:\n" + freeform)
        if request.parent_output and isinstance(request.parent_output, dict):
            additions.append("Latest sizing baseline:\n" + json.dumps(request.parent_output, indent=2))
        if additions:
            context = f"{context}\n\n" + "\n\n".join(additions)
        return {"context": context}

    if agent_id == "scenario-planning":
        idea = _choose_primary_idea(supporting_ideas)
        product_desc = feature or idea.get("one_liner") or idea.get("name") or "Product concept"
        uncertainties = request.derived_uncertainties or []
        uncertainties = list(uncertainties)
        for item in _split_freeform_items(freeform):
            uncertainties.append(item)
        if not uncertainties:
            uncertainties = _default_uncertainties(feature or product_desc, idea)
        uncertainties = _unique_preserve_order([str(item) for item in uncertainties])[:6]
        return {"product_desc": product_desc, "uncertainties": uncertainties}

    if agent_id == "alignment-mapper":
        needs = request.derived_customer_needs or []
        goals = request.derived_business_goals or []
        needs = _unique_preserve_order(list(needs) + _split_freeform_items(freeform))[:6]
        goals = _unique_preserve_order(list(goals))[:6]
        ideas: List[Dict[str, str]] = []
        if supporting_ideas:
            for index, idea in enumerate(supporting_ideas[:4], start=1):
                title = str(idea.get("name") or idea.get("title") or f"Concept {index}")
                ideas.append({"id": f"F{index}", "title": title})
        if not ideas and isinstance(request.parent_output, list):
            for index, item in enumerate(_safe_list_of_dicts(request.parent_output)[:4], start=1):
                ideas.append({"id": f"F{index}", "title": str(item.get("title") or f"Concept {index}")})
        if not ideas:
            ideas = [
                {"id": "F1", "title": "Smart daily priority list"},
                {"id": "F2", "title": "Calendar sync with LMS deadlines"},
            ]
        if not needs:
            needs = _derive_customer_needs(feature or freeform or "Clarify user pains and desired outcomes.")
        if not goals:
            goals = _derive_business_goals(feature or freeform or "Drive adoption and retention.")
        return {
            "customer_needs": needs,
            "business_goals": goals,
            "ideas": ideas,
        }

    if agent_id == "story-refinement":
        parent_story = request.parent_output if isinstance(request.parent_output, dict) else {}
        base_story = ""
        if isinstance(parent_story, dict):
            base_story = str(
                parent_story.get("refined_story")
                or parent_story.get("user_story")
                or ""
            ).strip()
        story_candidate = freeform
        candidate_lower = story_candidate.lower()
        if candidate_lower.startswith("as ") or " i want " in candidate_lower or " so that " in candidate_lower:
            base_story = story_candidate
        if not base_story:
            base_story = feature or "As a user, I want to achieve an outcome so that I realize value."
        notes: List[str] = []
        if freeform and freeform != base_story:
            split_notes = _split_freeform_items(freeform)
            if split_notes:
                notes.extend(split_notes)
            else:
                notes.append(freeform)
        if supporting_ideas:
            primary = supporting_ideas[0]
            summary_parts: List[str] = []
            name = primary.get("name") or primary.get("title")
            if name:
                summary_parts.append(f"Primary concept: {name}")
            one_liner = primary.get("one_liner") or primary.get("key_value")
            if one_liner:
                summary_parts.append(str(one_liner))
            notes.extend(summary_parts)
        existing_acceptance = _extract_acceptance_list(parent_story)
        if not existing_acceptance and isinstance(supporting.get("story-refinement"), dict):
            existing_acceptance = _extract_acceptance_list(supporting["story-refinement"])
        return {
            "user_story": base_story,
            "notes": _unique_preserve_order(notes) or None,
            "existing_acceptance": existing_acceptance or None,
            "feature_context": feature or "",
        }

    if agent_id == "backlog-prioritization":
        backlog_items = _collect_backlog_items()
        if not backlog_items:
            backlog_items = [
                {
                    "id": uuid.uuid4().hex,
                    "title": (feature or "New opportunity").strip() or "New opportunity",
                    "description": (feature or freeform or "Prioritize this opportunity.").strip(),
                }
            ]
        guidance_text = freeform.strip() if freeform else ""
        return {
            "backlog_items": backlog_items,
            "guidance": guidance_text or None,
            "feature_context": feature or "",
        }

    if agent_id == "competitor-analysis":
        notes = _split_freeform_items(freeform)
        if not notes and supporting_ideas:
            for idea in supporting_ideas[:2]:
                title = idea.get("name") or idea.get("title")
                differentiator = idea.get("key_value") or idea.get("one_liner")
                if title and differentiator:
                    notes.append(f"{title}: {differentiator}")
        if not notes and feature:
            notes = [feature]
        if not notes:
            notes = ["Assess incumbent positioning and differentiation opportunities."]
        return {
            "notes": notes,
            "feature_context": feature or "",
        }

    if agent_id == "industry-trends":
        signals = _split_freeform_items(freeform)
        previous = supporting.get("industry-trends")
        if not signals and isinstance(previous, dict):
            themes = previous.get("themes")
            if isinstance(themes, list):
                for theme in themes:
                    if isinstance(theme, dict):
                        summary = theme.get("summary") or theme.get("name")
                        if summary:
                            signals.append(str(summary))
        if not signals:
            signals = _split_freeform_items(feature)
        if not signals:
            signals = ["Monitor institutional adoption of AI planning assistants."]
        return {
            "signals": signals,
            "feature_context": feature or "",
        }

    if agent_id == "test-case-generator":
        story_source = request.parent_output if isinstance(request.parent_output, dict) else {}
        if not story_source and isinstance(supporting.get("story-refinement"), dict):
            story_source = supporting["story-refinement"]
        user_story = str(
            (story_source.get("refined_story") if isinstance(story_source, dict) else None)
            or (story_source.get("user_story") if isinstance(story_source, dict) else None)
            or freeform
            or feature
            or "As a user, I want guidance so I stay on track."
        ).strip()
        acceptance = _extract_acceptance_list(story_source)
        extra_acceptance = _split_freeform_items(freeform)
        if extra_acceptance:
            acceptance = _unique_preserve_order((acceptance or []) + extra_acceptance)
        if not acceptance:
            acceptance = _split_freeform_items(feature)
        if not acceptance:
            acceptance = ["Surface the most urgent commitments first."]
        notes: List[str] = []
        if supporting_ideas:
            primary = supporting_ideas[0]
            risks = primary.get("key_risks")
            if isinstance(risks, list) and risks:
                notes.append("Risks to monitor: " + "; ".join(str(item) for item in risks[:3]))
        return {
            "user_story": user_story,
            "acceptance_criteria": acceptance,
            "notes": notes or None,
        }

    if agent_id == "design-iteration":
        feedback = _split_freeform_items(freeform)
        if not feedback and isinstance(request.parent_output, dict):
            previous_changes = request.parent_output.get("changelog")
            if isinstance(previous_changes, list):
                for change in previous_changes:
                    if isinstance(change, dict):
                        summary = change.get("change") or change.get("rationale")
                        if summary:
                            feedback.append(str(summary))
        if not feedback:
            feedback = ["Address learnings from the latest usability review."]
        prior_design = request.parent_output if isinstance(request.parent_output, dict) else supporting.get("design-iteration")
        current_state = ""
        if isinstance(prior_design, dict):
            wireframe = prior_design.get("updated_wireframe")
            if isinstance(wireframe, dict):
                current_state = str(wireframe.get("summary") or "")
        if not current_state and supporting_ideas:
            current_state = str(supporting_ideas[0].get("one_liner") or "")
        design_goals = _extract_acceptance_list(supporting.get("story-refinement") or {})
        return {
            "feedback": feedback,
            "current_state": current_state or feature or "",
            "design_goals": design_goals or None,
        }

    if agent_id == "gtm-strategy":
        convergence = supporting.get("convergence-hub")
        summary = ""
        if isinstance(convergence, dict):
            summary = str(convergence.get("summary") or convergence.get("final_feature") or "")
        if not summary and isinstance(request.parent_output, dict):
            summary = str(request.parent_output.get("summary") or request.parent_output.get("final_feature") or "")
        if not summary:
            summary = feature or "New product direction awaiting launch."
        audiences = _split_freeform_items(freeform)
        if not audiences:
            audiences = ["Students", "Internal stakeholders", "University buyers"]
        guidance: List[str] = []
        market = supporting.get("market-sizing")
        if isinstance(market, dict):
            numbers = market.get("numbers")
            if isinstance(numbers, dict):
                tam = numbers.get("tam")
                if isinstance(tam, dict) and tam.get("value") is not None:
                    guidance.append(f"Estimated TAM: {tam.get('value')}")
        if supporting_ideas:
            idea_name = supporting_ideas[0].get("name") or supporting_ideas[0].get("title")
            if idea_name:
                guidance.append(f"Lead concept: {idea_name}")
        if freeform:
            guidance.append(freeform)
        return {
            "feature_summary": summary,
            "audiences": audiences,
            "guidance": _unique_preserve_order(guidance) or None,
        }

    if agent_id == "release-notes":
        updates = _split_freeform_items(freeform)
        if not updates and isinstance(supporting.get("gtm-strategy"), dict):
            phases = supporting["gtm-strategy"].get("launch_phases")
            if isinstance(phases, list):
                for phase in phases:
                    if isinstance(phase, dict):
                        activities = phase.get("activities")
                        if isinstance(activities, list):
                            updates.extend(str(item) for item in activities[:2])
        if not updates:
            updates = _collect_recent_updates()[:8]
        upcoming: List[str] = []
        if isinstance(supporting.get("gtm-strategy"), dict):
            phases = supporting["gtm-strategy"].get("launch_phases")
            if isinstance(phases, list) and len(phases) > 1:
                for phase in phases[1:3]:
                    if isinstance(phase, dict):
                        title = str(phase.get("phase") or "").strip()
                        activities = phase.get("activities")
                        if isinstance(activities, list) and activities:
                            upcoming.append(f"{title or 'Next phase'}: {', '.join(str(item) for item in activities[:2])}")
                        elif title:
                            upcoming.append(title)
        return {
            "updates": updates or [feature or "Document recent progress."],
            "upcoming": [item for item in upcoming if item.strip()] or None,
        }

    if agent_id == "stakeholder-communication":
        audience = ""
        lowered = freeform.lower()
        if "exec" in lowered:
            audience = "executive"
        elif "support" in lowered:
            audience = "support"
        elif "sales" in lowered:
            audience = "sales"
        elif "marketing" in lowered:
            audience = "marketing"
        highlights_text = freeform
        if ":" in freeform and not audience:
            prefix, remainder = freeform.split(":", 1)
            if len(prefix.split()) <= 4:
                audience = prefix.strip().lower()
                highlights_text = remainder.strip()
        highlights = _split_freeform_items(highlights_text)
        if not highlights and isinstance(supporting.get("release-notes"), dict):
            audience_summaries = supporting["release-notes"].get("audience_summaries")
            if isinstance(audience_summaries, dict):
                for value in audience_summaries.values():
                    if isinstance(value, list):
                        highlights.extend(str(item) for item in value[:2])
        if not highlights:
            highlights = _collect_recent_updates()[:3]
        risks: List[str] = []
        release_notes = supporting.get("release-notes")
        if isinstance(release_notes, dict):
            callouts = release_notes.get("callouts")
            if isinstance(callouts, list):
                risks.extend(str(item) for item in callouts[:3])
        asks: List[str] = []
        if "ask" in lowered or "need" in lowered:
            asks = _split_freeform_items(highlights_text)
        previous_update = supporting.get("stakeholder-communication")
        if isinstance(previous_update, dict):
            prev_asks = previous_update.get("asks")
            if isinstance(prev_asks, list):
                asks.extend(str(item) for item in prev_asks if str(item).strip())
        if not audience:
            audience = "internal stakeholders"
        return {
            "audience": audience,
            "highlights": highlights or [feature or "Progress update"],
            "risks": _unique_preserve_order(risks) or None,
            "asks": _unique_preserve_order(asks) or None,
            "tone": "Concise and confident.",
        }

    instructions = AGENT_DEFINITIONS[agent_id]["node"]["input_instructions"]
    raise HTTPException(status_code=400, detail=f"Unable to interpret prompt for {agent_id}. {instructions}")


def _parse_request_payload(agent_id: str, request: AgentQueryRequest) -> Dict[str, Any]:
    payload = request.prompt
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        parsed = None

    if isinstance(parsed, dict):
        return parsed

    freeform = payload.strip()
    if not freeform:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    return _build_freeform_payload(agent_id, request, freeform)


def _fallback_branch_summary(branch_outputs: List[BranchConvergeBranch]) -> Dict[str, Any]:
    def _snippet(value: Any, limit: int = 160) -> str:
        text: str
        if isinstance(value, str):
            text = value.strip()
        else:
            try:
                text = json.dumps(value, ensure_ascii=False)
            except (TypeError, ValueError):  # pragma: no cover - defensive
                text = str(value)
        if len(text) > limit:
            return text[: limit - 1].rstrip() + "…"
        return text

    highlights: List[str] = []
    recommendations: List[str] = []
    cautions: List[str] = []

    status_counts: Dict[str, int] = {}

    for item in branch_outputs:
        snippet = _snippet(item.output)
        if not snippet:
            continue
        if len(highlights) < 4:
            highlights.append(snippet)
        elif len(recommendations) < 4:
            recommendations.append(snippet)
        else:
            cautions.append(snippet)

        status = (item.status or "unspecified").strip().lower() or "unspecified"
        status_counts[status] = status_counts.get(status, 0) + 1

    if not highlights:
        highlights.append("Capture concrete takeaways from future branch explorations.")
    if not recommendations:
        recommendations.append("Select the most compelling highlight and turn it into a pilot experiment.")
    if not cautions:
        cautions.append("Gather more evidence to de-risk the remaining unknowns.")

    if branch_outputs:
        summary = (
            f"Synthesized {len(branch_outputs)} branch exploration{'s' if len(branch_outputs) != 1 else ''}."
        )
        if status_counts:
            rollup = ", ".join(f"{count} {label}" for label, count in sorted(status_counts.items()))
            summary += f" Status rollup: {rollup}."
    else:
        summary = "No branch outputs were available to summarize."

    return {
        "summary": summary,
        "highlights": highlights[:4],
        "recommendations": recommendations[:4],
        "keep_in_mind": cautions[:4],
    }


def _branch_convergence_prompt(
    agent_id: str,
    feature: str,
    branch_outputs: List[BranchConvergeBranch],
    parent_output: Optional[Any],
) -> str:
    node_meta = AGENT_DEFINITIONS[agent_id]["node"]
    serialized_children_payload: List[Dict[str, Any]] = []
    status_counts: Dict[str, int] = {}
    for entry in branch_outputs:
        serialized_entry: Dict[str, Any] = {
            "output": entry.output,
        }
        if entry.title:
            serialized_entry["title"] = entry.title
        if entry.status:
            serialized_entry["status"] = entry.status
            status_key = entry.status.strip().lower()
            if status_key:
                status_counts[status_key] = status_counts.get(status_key, 0) + 1
        if entry.raw:
            serialized_entry["raw"] = entry.raw
        if entry.agent_label:
            serialized_entry["agent_label"] = entry.agent_label
        if entry.workflow:
            serialized_entry["workflow"] = entry.workflow
        serialized_children_payload.append(serialized_entry)

    serialized_children = json.dumps(serialized_children_payload, indent=2, ensure_ascii=False)
    parent_context = (
        json.dumps(parent_output, indent=2, ensure_ascii=False) if parent_output is not None else "null"
    )

    status_overview = "\n".join(
        f"- {label}: {count} branch{'es' if count != 1 else ''}"
        for label, count in sorted(status_counts.items())
    )
    if not status_overview:
        status_overview = "- Status updates were not provided for these branches."

    return textwrap.dedent(
        f"""
        You are a product strategist helping to converge exploratory branches for the {node_meta['label']} agent.

        Feature brief:
        {feature}

        Baseline output from the primary agent:
        {parent_context}

        Branch status rollup:
        {status_overview}

        Branch explorations generated with product manager guidance:
        {serialized_children}

        Produce a VALID JSON object with keys:
          - summary: paragraph weaving the best ideas together
          - highlights: array of the strongest insights or decisions to keep
          - recommendations: array of concrete next actions to pursue
          - keep_in_mind: array of cautions, tradeoffs, or open questions

        Stay faithful to the provided data and avoid introducing new assumptions.
        """
    ).strip()


def _execute_branch_convergence(request: BranchConvergeRequest) -> AgentQueryResponse:
    agent_id = request.agent_id
    if agent_id not in AGENT_DEFINITIONS:
        raise HTTPException(status_code=404, detail="Agent not found")

    feature = request.feature.strip()
    if not feature:
        raise HTTPException(status_code=400, detail="Field 'feature' cannot be empty.")

    branch_outputs = request.branch_outputs or []
    if not isinstance(branch_outputs, list) or not branch_outputs:
        raise HTTPException(
            status_code=400, detail="Field 'branch_outputs' must include at least one exploration to converge."
        )

    prompt_text = _branch_convergence_prompt(agent_id, feature, branch_outputs, request.parent_output)
    raw_response, parsed = _invoke_model(prompt_text)

    if parsed is None:
        parsed = _fallback_branch_summary(branch_outputs)
        if not raw_response:
            raw_response = json.dumps(parsed, indent=2)

    node_meta = AGENT_DEFINITIONS[agent_id]["node"]

    return AgentQueryResponse(
        agent_id=agent_id,
        agent_label=f"{node_meta['label']} Branch Summary",
        workflow=node_meta["workflow"],
        output=parsed,
        raw=raw_response,
    )


def _brainstorm_prompt(data: Dict[str, Any]) -> str:
    if "brief" not in data:
        raise HTTPException(status_code=400, detail="Field 'brief' is required for brainstorming.")

    brief = str(data["brief"]).strip()
    if not brief:
        raise HTTPException(status_code=400, detail="Field 'brief' cannot be empty.")

    n_ideas = data.get("n_ideas", 6)
    try:
        n_value = max(1, int(n_ideas))
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Field 'n_ideas' must be an integer.")

    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a product strategist.{context_section}
        Given the brief:
        {brief}

        1) Brainstorm {n_value} distinct product ideas.
        2) For each idea, respond as a JSON object with:
           - name
           - one_liner
           - target_users (array of short strings)
           - key_value (1–2 sentences)
           - key_risks (array of short bullets)

        Return VALID JSON ONLY as an array of ideas.
        """
    ).strip()


def _market_prompt(data: Dict[str, Any]) -> str:
    if "context" not in data:
        raise HTTPException(status_code=400, detail="Field 'context' is required for market sizing.")

    context = str(data["context"]).strip()
    if not context:
        raise HTTPException(status_code=400, detail="Field 'context' cannot be empty.")

    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a product strategist doing rough market sizing.{context_section}
        Context:
        {context}

        1) Make simple, explicit assumptions (as few as possible).
        2) Estimate:
           - TAM (Total Addressable Market)
           - SAM (Serviceable Available Market)
           - SOM (Serviceable Obtainable Market)
        3) Return a single JSON object with keys:
           - assumptions: array of strings
           - numbers: object with keys tam, sam, som, each having:
               - value (number, in dollars per year)
               - explanation (1–2 sentences)

        Be conservative and transparent. Respond with VALID JSON ONLY.
        """
    ).strip()


def _scenario_prompt(data: Dict[str, Any]) -> str:
    if "product_desc" not in data or "uncertainties" not in data:
        raise HTTPException(
            status_code=400,
            detail="Fields 'product_desc' and 'uncertainties' are required for scenario planning.",
        )

    product_desc = str(data["product_desc"]).strip()
    if not product_desc:
        raise HTTPException(status_code=400, detail="Field 'product_desc' cannot be empty.")

    uncertainties = data["uncertainties"]
    if not isinstance(uncertainties, list) or not uncertainties:
        raise HTTPException(status_code=400, detail="Field 'uncertainties' must be a non-empty array of strings.")

    lines = [f"- {str(item)}" for item in uncertainties if str(item).strip()]
    if not lines:
        raise HTTPException(status_code=400, detail="Field 'uncertainties' must contain descriptive strings.")

    joined_uncertainties = "\n".join(lines)
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are helping a product team with scenario planning.{context_section}
        Product:
        {product_desc}

        Key uncertainties:
        {joined_uncertainties}

        Generate three scenarios:
          - best_case
          - base_case
          - worst_case

        Return a JSON object with keys best_case, base_case, worst_case.
        Each scenario should have:
          - name
          - description (2–3 sentences)
          - key_drivers (array of strings)
          - product_implications (array of bullets about what to build / avoid)
          - metrics_outlook (short description of expected impact on key metrics like activation, retention, revenue)

        Respond with VALID JSON ONLY.
        """
    ).strip()


def _alignment_prompt(data: Dict[str, Any]) -> str:
    required_keys = {"customer_needs", "business_goals", "ideas"}
    if not required_keys.issubset(data):
        missing = ", ".join(sorted(required_keys - data.keys()))
        raise HTTPException(status_code=400, detail=f"Missing required fields: {missing}.")

    customer_needs = data["customer_needs"]
    business_goals = data["business_goals"]
    ideas = data["ideas"]

    if not isinstance(customer_needs, list) or not all(isinstance(item, str) for item in customer_needs):
        raise HTTPException(status_code=400, detail="'customer_needs' must be an array of strings.")
    if not isinstance(business_goals, list) or not all(isinstance(item, str) for item in business_goals):
        raise HTTPException(status_code=400, detail="'business_goals' must be an array of strings.")
    if not isinstance(ideas, list) or not all(isinstance(item, dict) for item in ideas):
        raise HTTPException(status_code=400, detail="'ideas' must be an array of objects with 'id' and 'title'.")

    needs_block = "\n        - ".join(customer_needs)
    goals_block = "\n        - ".join(business_goals)
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a product strategist.{context_section}
        Customer needs:
        - {needs_block}

        Business goals:
        - {goals_block}

        Product ideas (JSON array with id and title):
        {json.dumps(ideas, indent=2)}

        For each idea, output:
        - id
        - title
        - supports_needs: array of the customer needs it best supports (exact copies from the list)
        - supports_goals: array of the business goals it best supports (exact copies)
        - alignment_score: one of "High", "Medium", "Low", "None"
        - comments: 1–2 sentence explanation

        Respond with VALID JSON ONLY as an array.
        """
    ).strip()


def _story_refinement_prompt(data: Dict[str, Any]) -> str:
    if "user_story" not in data:
        raise HTTPException(status_code=400, detail="Field 'user_story' is required to refine a story.")

    user_story = str(data["user_story"]).strip()
    if not user_story:
        raise HTTPException(status_code=400, detail="Field 'user_story' cannot be empty.")

    notes = data.get("notes") or []
    if isinstance(notes, str):
        notes = [notes]
    notes = [str(item).strip() for item in notes if str(item).strip()]
    existing_acceptance = _extract_acceptance_list(data.get("existing_acceptance"))
    context = str(data.get("feature_context") or "").strip()

    notes_block = "\n        - " + "\n        - ".join(notes) if notes else "(none)"
    acceptance_block = (
        "\n        - " + "\n        - ".join(existing_acceptance)
        if existing_acceptance
        else "(none)"
    )
    context_block = context or "No additional context provided."

    return textwrap.dedent(
        f"""
        You are a product strategist acting as a requirements lead.

        Feature context:
        {context_block}

        Rough user story:
        {user_story}

        Existing acceptance criteria from previous drafts:
        {acceptance_block}

        Additional notes and edge cases to consider:
        {notes_block}

        Rewrite the story into a development-ready artifact and respond with VALID JSON including keys:
          - refined_story: updated user story statement
          - acceptance_criteria: array of concrete, testable criteria
          - edge_cases: array describing edge cases or failure modes to confirm
          - clarifying_questions: array of questions the team should resolve
          - development_notes: array of guidance for implementation or sequencing

        Keep the tone practical and specific.
        """
    ).strip()


def _backlog_prioritization_prompt(data: Dict[str, Any]) -> str:
    backlog_items = data.get("backlog_items")
    if not isinstance(backlog_items, list) or not backlog_items:
        raise HTTPException(status_code=400, detail="Field 'backlog_items' must include at least one backlog entry.")

    guidance = str(data.get("guidance") or "").strip()
    feature_context = str(data.get("feature_context") or "").strip()
    serialized_backlog = json.dumps(backlog_items, indent=2)
    guidance_block = guidance or "Prioritize with balanced impact, effort, and confidence."
    context_block = feature_context or "No additional feature context provided."

    return textwrap.dedent(
        f"""
        You are a product strategist prioritizing a delivery backlog.

        Portfolio context:
        {context_block}

        Backlog items (JSON):
        {serialized_backlog}

        Prioritization guidance from the product manager:
        {guidance_block}

        Return VALID JSON ONLY as an array where each item contains:
          - id
          - title
          - priority: one of Now, Next, Later
          - impact: High, Medium, Low
          - effort: High, Medium, Low
          - confidence: number between 0 and 1
          - rationale: short explanation
          - next_step: concrete action to advance the item
        """
    ).strip()


def _competitor_analysis_prompt(data: Dict[str, Any]) -> str:
    notes = data.get("notes")
    if isinstance(notes, str):
        notes = [notes]
    if not isinstance(notes, list) or not notes:
        raise HTTPException(status_code=400, detail="Field 'notes' must include competitor observations.")

    note_lines = [str(item).strip() for item in notes if str(item).strip()]
    if not note_lines:
        raise HTTPException(status_code=400, detail="Provide at least one competitor note to analyze.")
    notes_block = "\n        - " + "\n        - ".join(note_lines)

    feature_context = str(data.get("feature_context") or "").strip()
    context_block = feature_context or "No specific product context provided."

    return textwrap.dedent(
        f"""
        You are a market strategist structuring competitive research.

        Product focus:
        {context_block}

        Raw competitor notes:
        {notes_block}

        Produce a VALID JSON object with keys:
          - landscape_summary: paragraph describing the competitive landscape
          - competitors: array where each item has name, strengths, weaknesses, differentiators
          - market_gaps: array describing unmet needs or whitespace
          - opportunities: array of moves our product could make
        """
    ).strip()


def _industry_trends_prompt(data: Dict[str, Any]) -> str:
    signals = data.get("signals")
    if isinstance(signals, str):
        signals = [signals]
    if not isinstance(signals, list) or not signals:
        raise HTTPException(status_code=400, detail="Field 'signals' must include trend observations.")

    signal_lines = [str(item).strip() for item in signals if str(item).strip()]
    if not signal_lines:
        raise HTTPException(status_code=400, detail="Provide at least one signal to synthesize.")
    signals_block = "\n        - " + "\n        - ".join(signal_lines)

    feature_context = str(data.get("feature_context") or "").strip()
    context_block = feature_context or "No specific product context provided."

    return textwrap.dedent(
        f"""
        You are synthesizing industry and market trend signals.

        Product focus:
        {context_block}

        Trend signals:
        {signals_block}

        Respond with VALID JSON containing:
          - themes: array where each theme has name, summary, signals (array)
          - risks: array of risks emerging from the trends
          - opportunities: array of opportunities to pursue
          - watch_signals: array of signals we should continue to monitor
        """
    ).strip()



def _test_case_prompt(data: Dict[str, Any]) -> str:
    if "user_story" not in data:
        raise HTTPException(status_code=400, detail="Field 'user_story' is required to generate tests.")

    user_story = str(data["user_story"]).strip()
    if not user_story:
        raise HTTPException(status_code=400, detail="Field 'user_story' cannot be empty.")

    acceptance = _extract_acceptance_list(data.get("acceptance_criteria"))
    if not acceptance:
        raise HTTPException(status_code=400, detail="Provide at least one acceptance criterion to cover.")

    notes = data.get("notes") or []
    if isinstance(notes, str):
        notes = [notes]
    note_lines = [str(item).strip() for item in notes if str(item).strip()]
    notes_block = (
        "\n        - " + "\n        - ".join(note_lines)
        if note_lines
        else "(none)"
    )
    acceptance_block = "\n        - " + "\n        - ".join(acceptance)
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a QA lead creating comprehensive coverage.{context_section}
        User story:
        {user_story}

        Acceptance criteria to cover:
        {acceptance_block}

        Additional notes:
        {notes_block}

        Produce VALID JSON with keys:
          - manual_tests: array of objects each with title, steps (array), expected
          - gherkin_scenarios: array of Given/When/Then strings
          - automation_candidates: array of tests suited for automation
          - coverage_notes: sentence or short paragraph on remaining gaps
        """
    ).strip()



def _design_iteration_prompt(data: Dict[str, Any]) -> str:
    feedback = data.get("feedback")
    if isinstance(feedback, str):
        feedback = [feedback]
    if not isinstance(feedback, list) or not feedback:
        raise HTTPException(status_code=400, detail="Field 'feedback' must include observations to act on.")

    goals = data.get("design_goals")
    if isinstance(goals, str):
        goals = [goals]
    goals = [str(item).strip() for item in (goals or []) if str(item).strip()]

    current_state = str(data.get("current_state") or "").strip()
    feedback_lines = [str(item).strip() for item in feedback if str(item).strip()]
    feedback_block = "\n        - " + "\n        - ".join(feedback_lines)
    if not feedback_lines:
        raise HTTPException(status_code=400, detail="Provide at least one feedback point to iterate on.")

    goals_block = (
        "\n        - " + "\n        - ".join(goals)
        if goals
        else "No explicit goals provided."
    )
    current_state_block = current_state or "No description of the current design provided."
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a product designer turning research feedback into the next wireframe iteration.{context_section}
        Current experience summary:
        {current_state_block}

        Feedback to address:
        {feedback_block}

        Design goals:
        {goals_block}

        Respond with VALID JSON containing:
          - updated_wireframe: object with summary and key_sections (array)
          - changelog: array of objects {{change, rationale}}
          - open_questions: array of follow-up questions to validate
          - next_steps: array of concrete actions for the design team
        """
    ).strip()


def _gtm_strategy_prompt(data: Dict[str, Any]) -> str:
    feature_summary = str(data.get("feature_summary") or "").strip()
    if not feature_summary:
        raise HTTPException(status_code=400, detail="Field 'feature_summary' is required for GTM planning.")

    audiences = data.get("audiences")
    if isinstance(audiences, str):
        audiences = [audiences]
    audience_list = [str(item).strip() for item in (audiences or []) if str(item).strip()]
    if not audience_list:
        audience_list = ["Primary buyers", "End-users", "Internal teams"]
    audience_block = "\n        - " + "\n        - ".join(audience_list)

    guidance = data.get("guidance")
    if isinstance(guidance, list):
        guidance = "\n".join(str(item) for item in guidance)
    guidance_text = str(guidance or "Craft a phased launch plan grounded in personas and channels.").strip()
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are a go-to-market strategist preparing a launch plan.{context_section}
        Product summary:
        {feature_summary}

        Target audiences:
        {audience_block}

        Additional guidance:
        {guidance_text}

        Produce VALID JSON with keys:
          - positioning: short positioning statement
          - personas: array where each persona has name and messaging
          - channels: array describing channel strategies
          - launch_phases: array where each phase has phase and activities (array)
          - enablement_assets: array of deliverables required for launch
        """
    ).strip()


def _release_notes_prompt(data: Dict[str, Any]) -> str:
    updates = data.get("updates")
    if isinstance(updates, str):
        updates = [updates]
    if not isinstance(updates, list) or not updates:
        raise HTTPException(status_code=400, detail="Field 'updates' must include shipped changes.")

    update_lines = [str(item).strip() for item in updates if str(item).strip()]
    if not update_lines:
        raise HTTPException(status_code=400, detail="Provide at least one update to document.")
    updates_block = "\n        - " + "\n        - ".join(update_lines)

    upcoming = data.get("upcoming")
    if isinstance(upcoming, list):
        upcoming_lines = [str(item).strip() for item in upcoming if str(item).strip()]
        upcoming_block = (
            "\n        - " + "\n        - ".join(upcoming_lines)
            if upcoming_lines
            else "None"
        )
    else:
        upcoming_block = str(upcoming or "None").strip()
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are drafting multi-audience release notes.{context_section}
        Completed updates:
        {updates_block}

        Upcoming items or reminders:
        {upcoming_block}

        Respond with VALID JSON including:
          - audience_summaries: object with keys end_users, support, technical (each array of bullets)
          - callouts: array of important highlights or risks
          - next_actions: array of follow-up actions (e.g., docs, announcements)
        """
    ).strip()



def _stakeholder_prompt(data: Dict[str, Any]) -> str:
    audience = str(data.get("audience") or "").strip()
    if not audience:
        raise HTTPException(status_code=400, detail="Field 'audience' is required for stakeholder updates.")

    highlights = data.get("highlights")
    if isinstance(highlights, str):
        highlights = [highlights]
    highlight_lines = [str(item).strip() for item in (highlights or []) if str(item).strip()]
    if not highlight_lines:
        raise HTTPException(status_code=400, detail="Provide at least one highlight to share.")
    highlights_block = "\n        - " + "\n        - ".join(highlight_lines)

    risks = data.get("risks")
    if isinstance(risks, str):
        risks = [risks]
    risk_lines = [str(item).strip() for item in (risks or []) if str(item).strip()]
    risks_block = "\n        - " + "\n        - ".join(risk_lines) if risk_lines else "None"

    asks = data.get("asks")
    if isinstance(asks, str):
        asks = [asks]
    ask_lines = [str(item).strip() for item in (asks or []) if str(item).strip()]
    asks_block = "\n        - " + "\n        - ".join(ask_lines) if ask_lines else "None"

    tone = str(data.get("tone") or "Concise and confident.").strip()
    
    feature_context = data.get("feature_context", "")
    context_section = f"\nFEATURE CONTEXT: {feature_context}\n" if feature_context else ""

    return textwrap.dedent(
        f"""
        You are preparing a stakeholder communication for {audience}.{context_section}
        Highlights:
        {highlights_block}

        Risks or watch items:
        {risks_block}

        Asks / decisions needed:
        {asks_block}

        Desired tone:
        {tone}

        Respond with VALID JSON including:
          - audience: restate the intended audience
          - headline: compelling headline or subject line
          - status_bullets: array of bullet points to include
          - risks: array of risks to call out (may be empty)
          - asks: array of requests or decisions needed (may be empty)
        """
    ).strip()



def _convergence_prompt(data: Dict[str, Any]) -> str:
    if "feature" not in data or "agent_outputs" not in data:
        raise HTTPException(status_code=400, detail="Fields 'feature' and 'agent_outputs' are required to converge insights.")

    agent_outputs = data["agent_outputs"]
    if not isinstance(agent_outputs, dict):
        raise HTTPException(status_code=400, detail="Field 'agent_outputs' must be an object keyed by agent id.")

    serialized_outputs = json.dumps(agent_outputs, indent=2)
    feature = str(data["feature"]).strip()
    if not feature:
        raise HTTPException(status_code=400, detail="Field 'feature' cannot be empty.")

    return textwrap.dedent(
        f"""
        You are a lead product strategist synthesizing multi-agent research.

        Feature brief:
        {feature}

        Agent outputs (JSON):
        {serialized_outputs}

        Produce a single JSON object with keys:
          - final_feature: short, compelling title for the product direction
          - summary: 2-3 sentence narrative threading the insights together
          - recommended_actions: array of concrete next steps for the product team
          - risks: array describing the largest remaining risks or concerns
          - outstanding_questions: array of questions to validate with stakeholders or users
          - next_steps: array outlining immediate actions for the next sprint or workshop
          - alignment_insights: sentence connecting decisions back to needs/goals

        Respond with VALID JSON ONLY.
        """
    ).strip()


PROMPT_BUILDERS: Dict[str, AgentPromptBuilder] = {
    "brainstorm": _brainstorm_prompt,
    "market-sizing": _market_prompt,
    "scenario-planning": _scenario_prompt,
    "alignment-mapper": _alignment_prompt,
    "story-refinement": _story_refinement_prompt,
    "backlog-prioritization": _backlog_prioritization_prompt,
    "competitor-analysis": _competitor_analysis_prompt,
    "industry-trends": _industry_trends_prompt,
    "test-case-generator": _test_case_prompt,
    "design-iteration": _design_iteration_prompt,
    "gtm-strategy": _gtm_strategy_prompt,
    "release-notes": _release_notes_prompt,
    "stakeholder-communication": _stakeholder_prompt,
    "convergence-hub": _convergence_prompt,
}


def _normalize_output(agent_id: str, parsed: Any) -> Any:
    if parsed is None:
        return AGENT_DEFINITIONS[agent_id]["fallback"]
    return parsed


def _execute_agent(agent_id: str, payload_data: Dict[str, Any]) -> AgentQueryResponse:
    builder = PROMPT_BUILDERS.get(agent_id)
    if not builder:
        raise HTTPException(status_code=500, detail="Agent prompt builder missing")

    prompt_text = builder(payload_data)

    raw_response, parsed = _invoke_model(prompt_text)
    normalized_output = _normalize_output(agent_id, parsed)

    if parsed is None and isinstance(normalized_output, (dict, list)):
        raw_response = raw_response or json.dumps(normalized_output)

    node_meta = AGENT_DEFINITIONS[agent_id]["node"]

    return AgentQueryResponse(
        agent_id=agent_id,
        agent_label=node_meta["label"],
        workflow=node_meta["workflow"],
        output=normalized_output,
        raw=raw_response,
    )


def _safe_list_of_dicts(candidate: Any) -> List[Dict[str, Any]]:
    if isinstance(candidate, list):
        return [item for item in candidate if isinstance(item, dict)]
    return []


def _choose_primary_idea(ideas: List[Dict[str, Any]]) -> Dict[str, Any]:
    if ideas:
        return ideas[0]
    fallback = AGENT_DEFINITIONS["brainstorm"]["fallback"][0]
    return fallback


def _collect_backlog_items(limit: int = 12) -> List[Dict[str, Any]]:
    records = _load_feature_records()
    sorted_records = sorted(
        records,
        key=lambda item: str(item.get("updated_at") or item.get("created_at") or ""),
        reverse=True,
    )
    snapshot: List[Dict[str, Any]] = []
    for record in sorted_records:
        title = str(record.get("title") or "Untitled feature").strip() or "Untitled feature"
        description = str(record.get("description") or "").strip()
        identifier = str(record.get("id") or "").strip() or uuid.uuid4().hex
        status_overrides = record.get("status_overrides")
        status_summary: Dict[str, int] = {}
        if isinstance(status_overrides, dict):
            for override in status_overrides.values():
                if isinstance(override, dict):
                    status = str(override.get("status") or "").strip().lower()
                    if status:
                        status_summary[status] = status_summary.get(status, 0) + 1
        agent_results = record.get("agent_results")
        recent_agents: List[str] = []
        if isinstance(agent_results, dict):
            recent_agents = list(agent_results.keys())[:6]
        snapshot.append(
            {
                "id": identifier,
                "title": title,
                "description": description,
                "status_summary": status_summary or None,
                "recent_agents": recent_agents or None,
                "updated_at": record.get("updated_at") or record.get("created_at"),
            }
        )
        if len(snapshot) >= limit:
            break
    return snapshot


def _collect_recent_updates(limit: int = 12) -> List[str]:
    updates: List[str] = []
    for record in _load_feature_records():
        title = str(record.get("title") or "Unnamed feature").strip()
        description = str(record.get("description") or "").strip()
        if description and title:
            updates.append(f"{title}: {description}")
        elif title:
            updates.append(title)
        elif description:
            updates.append(description)
        if len(updates) >= limit:
            break
    return updates


def _extract_acceptance_list(source: Any) -> List[str]:
    if isinstance(source, dict):
        raw = source.get("acceptance_criteria") or source.get("acceptanceCriteria")
        if isinstance(raw, list):
            return [str(item).strip() for item in raw if str(item).strip()]
    if isinstance(source, list):
        return [str(item).strip() for item in source if str(item).strip()]
    return []


def _format_market_context(feature: str, idea: Dict[str, Any]) -> str:
    target_users = idea.get("target_users") or []
    if isinstance(target_users, list):
        target_str = ", ".join(str(user) for user in target_users if str(user).strip())
    else:
        target_str = str(target_users)

    key_value = idea.get("key_value") or ""
    one_liner = idea.get("one_liner") or ""
    name = idea.get("name") or "Concept"

    lines = [
        f"Product: {name} - {one_liner}",
        f"Value proposition: {key_value}",
    ]
    if target_str:
        lines.append(f"Target users: {target_str}")
    lines.append(f"Feature prompt: {feature}")
    return "\n".join(lines)


def _default_uncertainties(feature: str, idea: Dict[str, Any]) -> List[str]:
    name = idea.get("name", "the concept")
    return [
        f"Will the primary users of {name} adopt it quickly enough to matter?",
        "How smoothly can we integrate with incumbent tools or data sources?",
        f"Can we defend {name} against well-funded competitors responding to this problem?",
        f"What is the most convincing proof that {feature.strip()} is solved?",
    ]


def _derive_customer_needs(feature: str) -> List[str]:
    parts = re.split(r"[\.;\n]+", feature)
    cleaned = [part.strip() for part in parts if part.strip()]
    if not cleaned:
        return ["Clarify user pains and desired outcomes."]
    needs: List[str] = []
    for part in cleaned:
        sentence = part
        if not sentence.endswith("."):
            sentence = f"{sentence}."
        needs.append(sentence)
    return _unique_preserve_order(needs)[:5]


def _derive_business_goals(feature: str) -> List[str]:
    goals = [
        "Increase activation and weekly engagement for the target segment.",
        "Demonstrate measurable retention lift within the first month of usage.",
        "Validate a monetization path that fits the audience's willingness to pay.",
    ]
    if "revenue" in feature.lower():
        goals.append("Unlock incremental revenue streams tied to the new capability.")
    if "integration" in feature.lower():
        goals.append("Secure strategic integrations that remove onboarding friction.")
    return _unique_preserve_order(goals)[:5]


def _unique_preserve_order(values: List[str]) -> List[str]:
    seen: set[str] = set()
    unique: List[str] = []
    for value in values:
        normalized = value.strip()
        if not normalized:
            continue
        lowered = normalized.lower()
        if lowered not in seen:
            seen.add(lowered)
            unique.append(normalized)
    return unique


def _run_strategy_pipeline(payload: StrategyPipelineRequest) -> Tuple[
    List[AgentQueryResponse],
    List[str],
    List[str],
    List[str],
]:
    feature = payload.feature.strip()
    if not feature:
        raise HTTPException(status_code=400, detail="Field 'feature' cannot be empty.")

    n_ideas = payload.n_ideas or 6
    if n_ideas <= 0:
        n_ideas = 6

    brainstorm_response = _execute_agent("brainstorm", {"brief": feature, "n_ideas": n_ideas})
    brainstorm_ideas = _safe_list_of_dicts(brainstorm_response.output)
    primary_idea = _choose_primary_idea(brainstorm_ideas)

    derived_uncertainties = payload.uncertainties or _default_uncertainties(feature, primary_idea)
    derived_uncertainties = _unique_preserve_order([str(item) for item in derived_uncertainties])[:6]
    if not derived_uncertainties:
        derived_uncertainties = _default_uncertainties(feature, primary_idea)

    market_context = _format_market_context(feature, primary_idea)
    market_response = _execute_agent("market-sizing", {"context": market_context})

    scenario_payload = {
        "product_desc": f"{primary_idea.get('name', 'Concept')} - {primary_idea.get('one_liner', '')}",
        "uncertainties": derived_uncertainties,
    }
    scenario_response = _execute_agent("scenario-planning", scenario_payload)

    derived_customer_needs = payload.customer_needs or _derive_customer_needs(feature)
    derived_customer_needs = _unique_preserve_order([str(item) for item in derived_customer_needs])[:6]
    if not derived_customer_needs:
        derived_customer_needs = _derive_customer_needs(feature)

    derived_business_goals = payload.business_goals or _derive_business_goals(feature)
    derived_business_goals = _unique_preserve_order([str(item) for item in derived_business_goals])[:6]
    if not derived_business_goals:
        derived_business_goals = _derive_business_goals(feature)

    alignment_ideas: List[Dict[str, str]] = []
    for index, idea in enumerate(brainstorm_ideas[:3], start=1):
        title = str(idea.get("name") or f"Concept {index}")
        alignment_ideas.append({"id": f"F{index}", "title": title})
    if not alignment_ideas:
        alignment_ideas = [
            {"id": "F1", "title": "Smart daily priority list"},
            {"id": "F2", "title": "Calendar sync with LMS deadlines"},
        ]

    alignment_payload = {
        "customer_needs": derived_customer_needs,
        "business_goals": derived_business_goals,
        "ideas": alignment_ideas,
    }
    alignment_response = _execute_agent("alignment-mapper", alignment_payload)

    results = [
        brainstorm_response,
        market_response,
        scenario_response,
        alignment_response,
    ]

    return results, derived_uncertainties, derived_customer_needs, derived_business_goals


# JIRA Integration Functions
def _get_jira_account_id() -> Optional[str]:
    """Get the Jira account ID for the authenticated user"""
    if not all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN]):
        return None
    
    try:
        auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
        response = requests.get(
            f"{JIRA_BASE_URL}/rest/api/3/myself",
            headers={"Accept": "application/json"},
            auth=auth,
            timeout=10
        )
        
        if response.status_code == 200:
            user_data = response.json()
            account_id = user_data.get("accountId")
            print(f"✓ Retrieved Jira account ID: {account_id}")
            return account_id
        else:
            print(f"Failed to get Jira account ID: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"Error getting Jira account ID: {e}")
        return None


def _create_jira_project(feature_title: str, feature_description: str) -> Optional[Dict[str, Any]]:
    """Create a new JIRA project for a feature and return project info"""
    if not all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN]):
        print("JIRA credentials not configured, skipping project creation")
        return None
    
    try:
        # Get account ID first
        account_id = _get_jira_account_id()
        if not account_id:
            print("Could not get Jira account ID, skipping project creation")
            return None
        
        # Generate a project key from the feature title (max 10 chars, uppercase, alphanumeric)
        # Remove special characters and take first letters of words
        words = re.sub(r'[^a-zA-Z0-9\s]', '', feature_title).split()
        if not words:
            project_key = "PRISM"
        else:
            # Take first 2-3 letters from each word until we have 4-10 characters
            project_key = ""
            for word in words:
                if len(project_key) >= 10:
                    break
                chars_to_take = min(3, len(word), 10 - len(project_key))
                project_key += word[:chars_to_take].upper()
            
            # Ensure minimum length of 2 characters
            if len(project_key) < 2:
                project_key = (project_key + "PR")[:10]
        
        # Ensure uniqueness by adding a number if needed
        base_key = project_key[:8]  # Leave room for 2-digit suffix if needed
        project_key = base_key
        
        # Create the project using API v3
        project_data = {
            "key": project_key,
            "name": feature_title[:80],  # JIRA project name max length
            "projectTypeKey": "software",
            "projectTemplateKey": "com.pyxis.greenhopper.jira:gh-simplified-agility-scrum",
            "description": feature_description[:255] if feature_description else f"Project for feature: {feature_title}",
            "leadAccountId": account_id,
            "assigneeType": "PROJECT_LEAD"
        }
        
        auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
        response = requests.post(
            f"{JIRA_BASE_URL}/rest/api/3/project",
            json=project_data,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json"
            },
            auth=auth,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            result = response.json()
            created_key = result.get("key", project_key)
            project_id = result.get("id")
            project_url = f"{JIRA_BASE_URL}/browse/{created_key}"
            print(f"✓ Created JIRA project: {created_key} (ID: {project_id})")
            return {
                "key": created_key,
                "id": project_id,
                "url": project_url,
                "name": feature_title[:80]
            }
        else:
            print(f"Failed to create JIRA project: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Error creating JIRA project: {e}")
        return None


def _get_jira_project_key(feature_record: Dict[str, Any]) -> Optional[str]:
    """Get the JIRA project key for a feature, using stored key if available"""
    return feature_record.get("jira_project_key")


def _should_create_jira_ticket(agent_id: str) -> bool:
    """Determine if this agent type should create JIRA tickets"""
    jira_enabled_agents = {
        "story-refinement",  # Creates user stories
        "backlog-prioritization",  # Creates prioritized tasks
        "test-case-generator",  # Creates test tasks
        "design-iteration",  # Creates design tasks
        "gtm-strategy",  # Creates GTM tasks
        "release-notes",  # Creates release documentation tasks
    }
    return agent_id in jira_enabled_agents


def _text_to_adf(text: str) -> Dict[str, Any]:
    """Convert plain text to Atlassian Document Format (ADF)"""
    # Split by newlines and create paragraphs
    lines = text.split('\n')
    content = []
    
    for line in lines:
        if line.strip():
            # Check if it's a bullet point
            if line.strip().startswith('- ') or line.strip().startswith('* '):
                content.append({
                    "type": "bulletList",
                    "content": [{
                        "type": "listItem",
                        "content": [{
                            "type": "paragraph",
                            "content": [{"type": "text", "text": line.strip()[2:]}]
                        }]
                    }]
                })
            else:
                # Regular paragraph
                content.append({
                    "type": "paragraph",
                    "content": [{"type": "text", "text": line.strip()}]
                })
    
    if not content:
        content = [{
            "type": "paragraph",
            "content": [{"type": "text", "text": text}]
        }]
    
    return {
        "type": "doc",
        "version": 1,
        "content": content
    }


def _create_jira_ticket(agent_id: str, agent_output: Any, feature_title: str, feature_description: str, project_key: str) -> Optional[Dict[str, Any]]:
    """Create a JIRA ticket based on agent output"""
    if not all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN]):
        print("JIRA credentials not configured, skipping ticket creation")
        return None
    
    if not project_key:
        print("No JIRA project key provided, skipping ticket creation")
        return None
    
    try:
        auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
        headers = {"Content-Type": "application/json"}
        
        # Build ticket based on agent type
        summary = ""
        description = f"*Feature:* {feature_title}\n\n{feature_description}\n\n"
        issue_type = "Task"
        
        if agent_id == "story-refinement":
            if isinstance(agent_output, dict):
                summary = f"User Story: {agent_output.get('refined_story', feature_title)[:100]}"
                description += f"*Refined Story:*\n{agent_output.get('refined_story', '')}\n\n"
                description += f"*Acceptance Criteria:*\n"
                for criteria in agent_output.get('acceptance_criteria', []):
                    description += f"- {criteria}\n"
                description += f"\n*Edge Cases:*\n"
                for edge in agent_output.get('edge_cases', []):
                    description += f"- {edge}\n"
                issue_type = "Story"
                
        elif agent_id == "backlog-prioritization":
            if isinstance(agent_output, list) and agent_output:
                item = agent_output[0]
                summary = f"[{item.get('priority', 'Now')}] {item.get('title', feature_title)[:100]}"
                description += f"*Priority:* {item.get('priority', 'Now')}\n"
                description += f"*Impact:* {item.get('impact', 'Medium')}\n"
                description += f"*Effort:* {item.get('effort', 'Medium')}\n"
                description += f"*Rationale:* {item.get('rationale', '')}\n"
                description += f"*Next Step:* {item.get('next_step', '')}\n"
                
        elif agent_id == "test-case-generator":
            summary = f"Test Coverage: {feature_title[:80]}"
            if isinstance(agent_output, dict):
                description += f"*Manual Tests:*\n"
                for test in agent_output.get('manual_tests', [])[:3]:
                    description += f"- {test.get('title', '')}\n"
                description += f"\n*Gherkin Scenarios:*\n"
                for scenario in agent_output.get('gherkin_scenarios', [])[:3]:
                    description += f"- {scenario}\n"
                issue_type = "Test"
                
        elif agent_id == "design-iteration":
            summary = f"Design: {feature_title[:90]}"
            if isinstance(agent_output, dict):
                wireframe = agent_output.get('updated_wireframe', {})
                description += f"*Design Summary:*\n{wireframe.get('summary', '')}\n\n"
                description += f"*Changes:*\n"
                for change in agent_output.get('changelog', [])[:3]:
                    description += f"- {change.get('change', '')}: {change.get('rationale', '')}\n"
                issue_type = "Design"
                
        elif agent_id == "gtm-strategy":
            summary = f"GTM: {feature_title[:95]}"
            if isinstance(agent_output, dict):
                description += f"*Positioning:* {agent_output.get('positioning', '')}\n\n"
                description += f"*Launch Phases:*\n"
                for phase in agent_output.get('launch_phases', [])[:3]:
                    description += f"- {phase.get('phase', '')}\n"
                
        elif agent_id == "release-notes":
            summary = f"Release Notes: {feature_title[:85]}"
            if isinstance(agent_output, dict):
                summaries = agent_output.get('audience_summaries', {})
                description += f"*End Users:*\n"
                for note in summaries.get('end_users', [])[:2]:
                    description += f"- {note}\n"
                issue_type = "Documentation"
        
        if not summary:
            summary = f"{agent_id}: {feature_title[:100]}"
        
        # Convert description to ADF format for API v3
        description_adf = _text_to_adf(description)
        
        # Create the JIRA issue using API v3
        jira_payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": description_adf,
                "issuetype": {"name": issue_type},
            }
        }
        
        response = requests.post(
            f"{JIRA_BASE_URL}/rest/api/3/issue",
            auth=auth,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json"
            },
            json=jira_payload,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            issue_data = response.json()
            return {
                "key": issue_data.get("key"),
                "url": f"{JIRA_BASE_URL}/browse/{issue_data.get('key')}",
                "id": issue_data.get("id")
            }
        else:
            print(f"JIRA API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Error creating JIRA ticket: {e}")
        return None


app = FastAPI(title="Prism Product Strategy Agents API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/v1/agents/graph", response_model=AgentGraphResponse)
def get_agent_graph() -> AgentGraphResponse:
    nodes = [AgentNodeResponse(**definition["node"]) for definition in AGENT_DEFINITIONS.values()]
    return AgentGraphResponse(nodes=nodes, edges=AGENT_EDGES)


@app.post("/v1/agents/query", response_model=AgentQueryResponse)
def query_agent(payload: AgentQueryRequest) -> AgentQueryResponse:
    agent_id = payload.agent_id
    if agent_id not in AGENT_DEFINITIONS:
        raise HTTPException(status_code=404, detail="Agent not found")

    if not payload.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    parsed_payload = _parse_request_payload(agent_id, payload)
    return _execute_agent(agent_id, parsed_payload)


@app.post("/v1/agents/pipeline", response_model=StrategyPipelineResponse)
def run_pipeline(payload: StrategyPipelineRequest) -> StrategyPipelineResponse:
    results, uncertainties, customer_needs, business_goals = _run_strategy_pipeline(payload)

    return StrategyPipelineResponse(
        feature=payload.feature.strip(),
        agent_results=results,
        derived_uncertainties=uncertainties,
        derived_customer_needs=customer_needs,
        derived_business_goals=business_goals,
    )


@app.post("/v1/agents/converge", response_model=ConvergeResponse)
def converge_agents(payload: ConvergeRequest) -> ConvergeResponse:
    feature = payload.feature.strip()
    if not feature:
        raise HTTPException(status_code=400, detail="Field 'feature' cannot be empty.")

    agent_outputs = payload.agent_outputs or {}
    if not isinstance(agent_outputs, dict):  # pragma: no cover - defensive
        raise HTTPException(status_code=400, detail="Field 'agent_outputs' must be an object.")

    required = {"brainstorm", "market-sizing", "scenario-planning", "alignment-mapper"}
    missing = sorted(key for key in required if key not in agent_outputs)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing agent outputs for convergence: {', '.join(missing)}.",
        )

    convergence_payload = {"feature": feature, "agent_outputs": agent_outputs}
    summary = _execute_agent("convergence-hub", convergence_payload)

    return ConvergeResponse(feature=feature, summary=summary)


@app.post("/v1/agents/branch-converge", response_model=AgentQueryResponse)
def converge_agent_branches(payload: BranchConvergeRequest) -> AgentQueryResponse:
    return _execute_branch_convergence(payload)


@app.get("/v1/pipelines", response_model=List[PipelineInfo])
def list_pipelines() -> List[PipelineInfo]:
    """Get all available pipelines"""
    pipelines = []
    for pipeline_id, pipeline_def in PIPELINE_DEFINITIONS.items():
        pipelines.append(PipelineInfo(
            id=pipeline_def["id"],
            name=pipeline_def["name"],
            description=pipeline_def["description"],
            agent_ids=pipeline_def["agent_ids"],
        ))
    return pipelines


@app.post("/v1/pipelines/run", response_model=StrategyPipelineResponse)
def run_pipeline(payload: PipelineSelectionRequest) -> StrategyPipelineResponse:
    """Run a specific pipeline with selected agents"""
    feature = payload.feature.strip()
    if not feature:
        raise HTTPException(status_code=400, detail="Field 'feature' cannot be empty.")
    
    pipeline_id = payload.pipeline_id
    if pipeline_id not in PIPELINE_DEFINITIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid pipeline_id '{pipeline_id}'. Available: {', '.join(PIPELINE_DEFINITIONS.keys())}",
        )
    
    pipeline_def = PIPELINE_DEFINITIONS[pipeline_id]
    agent_ids = pipeline_def["agent_ids"]
    
    # Run pipeline with selected agents
    results: List[AgentQueryResponse] = []
    parent_output: Any = None
    
    for agent_id in agent_ids:
        if agent_id not in AGENT_DEFINITIONS:
            continue
            
        agent_def = AGENT_DEFINITIONS[agent_id]
        
        # Build a simple payload for each agent, always including feature context
        if agent_id == "brainstorm":
            payload_data = {"brief": feature, "n_ideas": 6, "feature_context": feature}
        elif agent_id == "market-sizing":
            if parent_output and isinstance(parent_output, list) and parent_output:
                idea = parent_output[0]
                payload_data = {"context": f"Product: {idea.get('name', 'Product')} - {idea.get('one_liner', feature)}", "feature_context": feature}
            else:
                payload_data = {"context": f"Product: {feature}. Revenue model: subscription.", "feature_context": feature}
        elif agent_id == "scenario-planning":
            payload_data = {
                "product_desc": feature,
                "uncertainties": ["User adoption rate", "Integration complexity", "Market competition"],
                "feature_context": feature
            }
        elif agent_id == "alignment-mapper":
            ideas = []
            if parent_output and isinstance(parent_output, list):
                ideas = [{"id": f"F{i+1}", "title": item.get("name", f"Idea {i+1}")} for i, item in enumerate(parent_output[:3])]
            else:
                ideas = [{"id": "F1", "title": feature}]
            
            payload_data = {
                "customer_needs": ["I need this to work smoothly", "I want quick results"],
                "business_goals": ["Increase user engagement", "Reduce churn"],
                "ideas": ideas,
                "feature_context": feature
            }
        elif agent_id == "story-refinement":
            payload_data = {
                "user_story": f"As a user, I want {feature} so I can achieve my goals.",
                "notes": "Consider edge cases and performance.",
                "feature_context": feature
            }
        elif agent_id == "backlog-prioritization":
            payload_data = {
                "backlog_items": [{"id": "1", "title": feature}],
                "guidance": "Focus on high-impact, low-effort items",
                "feature_context": feature
            }
        elif agent_id == "competitor-analysis":
            payload_data = {
                "notes": ["Competitor A has good UX", "Competitor B has pricing advantage"],
                "feature_context": feature
            }
        elif agent_id == "industry-trends":
            payload_data = {
                "signals": ["AI adoption increasing", "Mobile-first expectations"],
                "feature_context": feature
            }
        elif agent_id == "test-case-generator":
            payload_data = {
                "user_story": f"As a user, I want {feature}",
                "acceptance_criteria": ["Should work correctly", "Should be fast"],
                "feature_context": feature
            }
        elif agent_id == "design-iteration":
            payload_data = {
                "feedback": ["Users want better colors", "Navigation is confusing"],
                "design_goals": ["Improve usability"],
                "feature_context": feature
            }
        elif agent_id == "gtm-strategy":
            payload_data = {
                "feature_summary": feature,
                "audiences": ["End users", "Business stakeholders"],
                "feature_context": feature
            }
        elif agent_id == "release-notes":
            payload_data = {
                "updates": [f"Launched {feature}", "Bug fixes and improvements"],
                "feature_context": feature
            }
        elif agent_id == "stakeholder-communication":
            payload_data = {
                "audience": "executive",
                "highlights": [f"{feature} is live", "Positive early feedback"],
                "feature_context": feature
            }
        else:
            payload_data = {"context": feature, "feature_context": feature}
        
        try:
            result = _execute_agent(agent_id, payload_data)
            results.append(result)
            parent_output = result.output
        except Exception as e:
            print(f"Error executing agent {agent_id}: {e}")
            continue
    
    # Derive context (simplified for pipeline mode)
    uncertainties = _default_uncertainties(feature, {}) if results else []
    customer_needs = _derive_customer_needs(feature)
    business_goals = _derive_business_goals(feature)
    
    return StrategyPipelineResponse(
        feature=feature,
        agent_results=results,
        derived_uncertainties=uncertainties[:5],
        derived_customer_needs=customer_needs,
        derived_business_goals=business_goals,
    )


@app.get("/v1/features", response_model=List[FeatureResponse])
def list_features() -> List[FeatureResponse]:
    records = [_coerce_feature(record) for record in _load_feature_records()]
    return sorted(records, key=lambda item: item.created_at, reverse=True)


@app.post("/v1/features", response_model=FeatureCreateResponse)
def create_feature(payload: FeatureCreateRequest) -> FeatureCreateResponse:
    title = payload.title.strip()
    description = payload.description.strip()

    if not title:
        raise HTTPException(status_code=400, detail="Field 'title' cannot be empty.")
    if not description:
        raise HTTPException(status_code=400, detail="Field 'description' cannot be empty.")

    records = _load_feature_records()
    created_at = datetime.utcnow().isoformat() + "Z"
    feature_id = uuid.uuid4().hex
    
    # Create JIRA project for this feature
    jira_project_info = _create_jira_project(title, description)
    jira_project_key = None
    jira_project_created = False
    jira_project_url = None
    jira_message = None
    
    if jira_project_info:
        jira_project_key = jira_project_info.get("key")
        jira_project_url = jira_project_info.get("url")
        jira_project_created = True
        jira_message = f"Created JIRA project {jira_project_key}"
        print(f"✓ JIRA project created for feature '{title}': {jira_project_key}")
    else:
        jira_message = "JIRA project creation skipped (credentials not configured or error occurred)"
        print(f"⚠ JIRA project not created for feature '{title}'")
    
    record = {
        "id": feature_id,
        "title": title,
        "description": description,
        "created_at": created_at,
        "updated_at": created_at,
        "agent_results": {},
        "branch_runs": {},
        "status_overrides": {},
        "active_feature": description,
        "jira_project_key": jira_project_key,
    }
    records.append(record)
    _dump_feature_records(records)
    
    return FeatureCreateResponse(
        feature=_coerce_feature(record),
        jira_project_created=jira_project_created,
        jira_project_key=jira_project_key,
        jira_project_url=jira_project_url,
        jira_message=jira_message
    )


@app.patch("/v1/features/{feature_id}", response_model=FeatureUpdateResponse)
def update_feature(feature_id: str, payload: FeatureUpdateRequest) -> FeatureUpdateResponse:
    records = _load_feature_records()
    jira_notifications: List[JiraNotification] = []
    
    for index, record in enumerate(records):
        if str(record.get("id")) == feature_id:
            # Get the JIRA project key for this feature
            jira_project_key = _get_jira_project_key(record)
            
            # Debug logging
            print(f"DEBUG: Feature ID: {feature_id}")
            print(f"DEBUG: Feature title: {record.get('title')}")
            print(f"DEBUG: JIRA project key from record: {jira_project_key}")
            
            # If no JIRA project exists, try to create one now
            if not jira_project_key:
                print(f"INFO: No JIRA project for feature, attempting to create one...")
                feature_title = str(record.get("title", "Unnamed Feature"))
                feature_description = str(record.get("description", ""))
                
                jira_project_info = _create_jira_project(feature_title, feature_description)
                if jira_project_info:
                    jira_project_key = jira_project_info.get("key")
                    # Update the record with the new project key
                    record["jira_project_key"] = jira_project_key
                    print(f"✓ Created JIRA project on-demand: {jira_project_key}")
                    
                    # Add notification about project creation
                    jira_notifications.append(JiraNotification(
                        message=f"Created JIRA project {jira_project_key} for this feature",
                        jira_key=jira_project_key,
                        jira_url=jira_project_info.get("url"),
                        success=True
                    ))
                else:
                    print(f"WARNING: Failed to create JIRA project for feature {feature_id}")
            
            # Check for newly approved nodes
            old_status_overrides = _safe_status_overrides(record.get("status_overrides", {}))
            new_status_overrides = _safe_status_overrides(payload.status_overrides) if payload.status_overrides else {}
            
            # Detect which nodes were just approved
            for agent_id, new_status_data in new_status_overrides.items():
                old_status_data = old_status_overrides.get(agent_id, {})
                old_status = old_status_data.get("status", "")
                new_status = new_status_data.get("status", "")
                
                # If status changed to "approved" and this agent should create JIRA tickets
                if new_status == "approved" and old_status != "approved" and _should_create_jira_ticket(agent_id):
                    # Get the agent output
                    agent_results = _safe_agent_results(record.get("agent_results", {}))
                    agent_output = agent_results.get(agent_id, {}).get("output") if agent_results.get(agent_id) else None
                    
                    if agent_output and jira_project_key:
                        feature_title = str(record.get("title", "Unnamed Feature"))
                        feature_description = str(record.get("description", ""))
                        
                        # Create JIRA ticket
                        jira_result = _create_jira_ticket(agent_id, agent_output, feature_title, feature_description, jira_project_key)
                        
                        if jira_result:
                            agent_label = AGENT_DEFINITIONS.get(agent_id, {}).get("node", {}).get("label", agent_id)
                            jira_notifications.append(JiraNotification(
                                message=f"Created JIRA ticket for {agent_label}",
                                jira_key=jira_result.get("key"),
                                jira_url=jira_result.get("url"),
                                success=True
                            ))
                        else:
                            agent_label = AGENT_DEFINITIONS.get(agent_id, {}).get("node", {}).get("label", agent_id)
                            jira_notifications.append(JiraNotification(
                                message=f"Failed to create JIRA ticket for {agent_label}",
                                success=False
                            ))
                    elif not jira_project_key:
                        agent_label = AGENT_DEFINITIONS.get(agent_id, {}).get("node", {}).get("label", agent_id)
                        jira_notifications.append(JiraNotification(
                            message=f"No JIRA project for {agent_label} - feature has no project key",
                            success=False
                        ))
            
            # Merge the update
            next_record = _merge_feature_record(record, payload)
            records[index] = next_record
            _dump_feature_records(records)
            
            return FeatureUpdateResponse(
                feature=_coerce_feature(next_record),
                jira_notifications=jira_notifications
            )

    raise HTTPException(status_code=404, detail="Feature not found")


@app.get("/v1/features/{feature_id}", response_model=FeatureResponse)
def get_feature(feature_id: str) -> FeatureResponse:
    records = _load_feature_records()
    for index, record in enumerate(records):
        if str(record.get("id")) == feature_id:
            normalized = _coerce_feature(record)
            snapshot = normalized.dict()
            if record != snapshot:
                records[index] = snapshot
                _dump_feature_records(records)
            return normalized

    raise HTTPException(status_code=404, detail="Feature not found")


@app.get("/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)