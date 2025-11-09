"""Agent catalog and simulated responses for Prism workflows."""
from __future__ import annotations

from typing import Dict, List, Optional

from app.schemas import (
    AgentEdge,
    AgentGraphResponse,
    AgentNode,
    AgentQueryResponse,
)

# Metadata for each workflow and its agents. This mirrors the workflows defined in
# ``app.workflows`` but exposes additional presentation details for the frontend.
# ``node_type`` values map directly to the custom node styling in the React app.
AGENT_WORKFLOWS: List[Dict[str, object]] = [
    {
        "id": "ProductStrategy",
        "label": "Product Strategy & Ideation",
        "description": "Generate and evaluate product directions from a problem brief.",
        "agents": [
            {
                "id": "BrainstormingAgent",
                "label": "Brainstorming Agent",
                "description": "Creates divergent solution ideas tailored to the supplied problem brief.",
                "focus": "fresh product concepts and positioning angles",
                "node_type": "start",
            },
            {
                "id": "QuickMarketSizingAgent",
                "label": "Market Sizing Agent",
                "description": "Estimates TAM/SAM/SOM so ideas can be prioritised on market impact.",
                "focus": "market sizing assumptions and dollar estimates",
                "node_type": "undiscovered",
            },
            {
                "id": "ScenarioPlanningAgent",
                "label": "Scenario Planning Agent",
                "description": "Explores best, base and worst case launch scenarios across uncertainties.",
                "focus": "scenario trade-offs and resilience checks",
                "node_type": "conquered",
            },
            {
                "id": "AlignmentAgent",
                "label": "Alignment Agent",
                "description": "Summarises organisational alignment and risks that need stakeholder buy-in.",
                "focus": "cross-functional alignment signals",
                "node_type": "end",
            },
        ],
    },
    {
        "id": "MarketResearch",
        "label": "Customer & Market Research",
        "description": "Synthesize qualitative and quantitative research inputs for opportunity sizing.",
        "agents": [
            {
                "id": "CustomerFeedbackSynthesisAgent",
                "label": "Feedback Synthesis Agent",
                "description": "Clusters interviews or survey snippets into themes, pain points and delighters.",
                "focus": "customer sentiment patterns",
                "node_type": "start",
            },
            {
                "id": "CompetitorAnalysisAgent",
                "label": "Competitor Analysis Agent",
                "description": "Benchmarks the product against the competitive landscape and gaps.",
                "focus": "differentiation and table stakes",
                "node_type": "undiscovered",
            },
            {
                "id": "IndustryTrendsSynthesisAgent",
                "label": "Industry Trends Agent",
                "description": "Connects macro trends and signals to product opportunities and risks.",
                "focus": "emerging market shifts",
                "node_type": "conquered",
            },
            {
                "id": "ExecutiveInsightsBriefAgent",
                "label": "Executive Brief Agent",
                "description": "Produces an executive-ready brief summarising insights and strategic calls.",
                "focus": "executive-ready communication",
                "node_type": "end",
            },
        ],
    },
    {
        "id": "Requirements",
        "label": "Requirements & Development",
        "description": "Translate product discovery into actionable engineering backlogs.",
        "agents": [
            {
                "id": "TicketToStoryAgent",
                "label": "Ticket-to-Story Agent",
                "description": "Converts raw tickets or feedback into INVEST-compliant user stories.",
                "focus": "story framing and personas",
                "node_type": "start",
            },
            {
                "id": "StoryRefinementAgent",
                "label": "Story Refinement Agent",
                "description": "Improves the story narrative, surfaces edge cases and clarifying questions.",
                "focus": "story polish and validation",
                "node_type": "undiscovered",
            },
            {
                "id": "BacklogPrioritizationAgent",
                "label": "Backlog Prioritisation Agent",
                "description": "Scores backlog items on impact vs effort to create an ordered view.",
                "focus": "impact vs. effort prioritisation",
                "node_type": "conquered",
            },
            {
                "id": "JiraStoryCreationAgent",
                "label": "Jira Automation Agent",
                "description": "Drafts Jira-ready stories with fields and acceptance criteria populated.",
                "focus": "handoff-ready ticket details",
                "node_type": "end",
            },
        ],
    },
    {
        "id": "Prototyping",
        "label": "Prototyping & Testing",
        "description": "Accelerate validation by generating design artefacts and quality gates.",
        "agents": [
            {
                "id": "WireframeSpecGeneratorAgent",
                "label": "Wireframe Spec Agent",
                "description": "Outlines core screens, flows and guardrails before design resources engage.",
                "focus": "structure of the experience",
                "node_type": "start",
            },
            {
                "id": "HTMLMockupGeneratorAgent",
                "label": "HTML Mockup Agent",
                "description": "Creates lightweight HTML mock-ups for rapid feedback sessions.",
                "focus": "interactive mock-ups",
                "node_type": "undiscovered",
            },
            {
                "id": "TestCaseGeneratorAgent",
                "label": "Test Case Agent",
                "description": "Generates functional and edge case test scenarios tied to acceptance criteria.",
                "focus": "quality and validation coverage",
                "node_type": "conquered",
            },
            {
                "id": "DesignIterationAgent",
                "label": "Design Iteration Agent",
                "description": "Summarises feedback, highlights learnings and proposes the next design cycle.",
                "focus": "iterative design improvements",
                "node_type": "end",
            },
        ],
    },
    {
        "id": "GTM",
        "label": "Go-To-Market Execution",
        "description": "Support launch readiness with personas, positioning and comms materials.",
        "agents": [
            {
                "id": "PersonaDevelopmentAgent",
                "label": "Persona Development Agent",
                "description": "Crafts detailed personas capturing motivations, JTBD and objections.",
                "focus": "target persona clarity",
                "node_type": "start",
            },
            {
                "id": "GTMStrategyAgent",
                "label": "GTM Strategy Agent",
                "description": "Builds go-to-market plans with channels, sequencing and measurement.",
                "focus": "launch sequencing and channels",
                "node_type": "undiscovered",
            },
            {
                "id": "ReleaseNotesAgent",
                "label": "Release Notes Agent",
                "description": "Drafts customer-facing release notes and enablement blurbs.",
                "focus": "value-led messaging",
                "node_type": "conquered",
            },
            {
                "id": "StakeholderCommunicationAgent",
                "label": "Stakeholder Comms Agent",
                "description": "Summarises updates for leadership and cross-functional stakeholders.",
                "focus": "stakeholder alignment",
                "node_type": "end",
            },
        ],
    },
    {
        "id": "Automation",
        "label": "Delivery Automation",
        "description": "Operational copilots that keep teams synchronised and focused on outcomes.",
        "agents": [
            {
                "id": "BacklogGroomingAgent",
                "label": "Backlog Grooming Agent",
                "description": "Groups duplicate tickets and surfaces canonical stories with statuses.",
                "focus": "backlog hygiene",
                "node_type": "island",
            },
            {
                "id": "SprintPlanningAgent",
                "label": "Sprint Planning Agent",
                "description": "Produces sprint goals, rationale and risk registers from candidate items.",
                "focus": "sprint objectives",
                "node_type": "island",
            },
            {
                "id": "CrossTeamAlignmentAgent",
                "label": "Cross-Team Alignment Agent",
                "description": "Condenses updates from multiple teams into a single alignment brief.",
                "focus": "cross-team dependencies",
                "node_type": "island",
            },
            {
                "id": "MeetingCopilotAgent",
                "label": "Meeting Copilot Agent",
                "description": "Extracts summaries, decisions and actions from meeting transcripts.",
                "focus": "decision capture",
                "node_type": "island",
            },
            {
                "id": "OKRBacklogAlignmentAgent",
                "label": "OKR Alignment Agent",
                "description": "Maps backlog items to OKRs and flags investment gaps.",
                "focus": "okr traceability",
                "node_type": "island",
            },
            {
                "id": "MetricsReportingAgent",
                "label": "Metrics Reporting Agent",
                "description": "Turns raw dashboards into narrative insights and recommended actions.",
                "focus": "storytelling with metrics",
                "node_type": "island",
            },
        ],
    },
]

# Registry for quick lookups when serving query responses.
AGENT_REGISTRY: Dict[str, Dict[str, str]] = {}
for workflow in AGENT_WORKFLOWS:
    for agent in workflow["agents"]:  # type: ignore[index]
        AGENT_REGISTRY[agent["id"]] = {
            "label": agent["label"],
            "description": agent["description"],
            "workflow": workflow["label"],
            "focus": agent["focus"],
            "node_type": agent["node_type"],
        }


def get_agent_graph() -> AgentGraphResponse:
    """Return the full agent graph with layout metadata for the frontend."""
    nodes: List[AgentNode] = []
    edges: List[AgentEdge] = []

    column_spacing = 240
    row_spacing = 150
    start_x = 120
    start_y = 80

    for column_index, workflow in enumerate(AGENT_WORKFLOWS):
        agents: List[Dict[str, str]] = workflow["agents"]  # type: ignore[assignment]
        for row_index, agent in enumerate(agents):
            node_id = agent["id"]
            position = {
                "x": start_x + column_index * column_spacing,
                "y": start_y + row_index * row_spacing,
            }
            nodes.append(
                AgentNode(
                    id=node_id,
                    label=agent["label"],
                    description=agent["description"],
                    workflow=workflow["label"],
                    node_type=agent["node_type"],
                    focus=agent["focus"],
                    position=position,
                )
            )

        # Sequential edges inside each workflow for multi-step flows
        for first, second in zip(agents, agents[1:]):
            edges.append(
                AgentEdge(
                    id=f"e{first['id']}-{second['id']}",
                    source=first["id"],
                    target=second["id"],
                )
            )

    return AgentGraphResponse(nodes=nodes, edges=edges)


def _format_bullets(text: str) -> List[str]:
    base = [
        text,
        "Highlight dependencies, required partners and instrumentation gaps.",
        "Surface one measurable outcome to validate progress in the next iteration.",
    ]
    # Ensure uniqueness while preserving order
    seen = set()
    result: List[str] = []
    for item in base:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def run_agent_query(agent_id: str, prompt: str, context: Optional[Dict[str, str]] = None) -> AgentQueryResponse:
    """Simulate an agent answer for the supplied prompt.

    The real system would call into Nvidia Nemotron models. For local development
    and tests we generate deterministic yet useful scaffolding that the frontend
    can render. The response still references the agent's domain so designers can
    wire the UI without live model credentials.
    """
    if agent_id not in AGENT_REGISTRY:
        raise KeyError(f"Unknown agent: {agent_id}")

    metadata = AGENT_REGISTRY[agent_id]
    focus = metadata["focus"]
    label = metadata["label"]
    workflow = metadata["workflow"]

    prompt_excerpt = prompt.strip() or "No prompt provided"
    if len(prompt_excerpt) > 220:
        prompt_excerpt = prompt_excerpt[:217] + "..."

    contextual_note = ""
    if context:
        hints = ", ".join(f"{key}: {value}" for key, value in context.items())
        contextual_note = f" Context provided → {hints}."

    summary = (
        f"{label} analysed the request with a focus on {focus}."
        f" It emphasises: \"{prompt_excerpt}\".{contextual_note}"
    )

    insights = _format_bullets(
        f"Relate the response back to the product strategy pillar: {workflow}."
    )

    recommended_actions = _format_bullets(
        f"Draft a follow-up experiment or artefact leveraging the {label.lower()} outputs."
    )

    return AgentQueryResponse(
        agent_id=agent_id,
        agent_label=label,
        workflow=workflow,
        summary=summary,
        insights=insights,
        recommended_actions=recommended_actions,
    )
