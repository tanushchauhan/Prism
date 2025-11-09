"""
Pydantic schemas for PrisM backend API and agent outputs.
"""
from typing import List, Dict, Optional, Any, Literal
from pydantic import BaseModel, Field


# ============================================================================
# API Request/Response Models
# ============================================================================

class RunWorkflowRequest(BaseModel):
    """Request to run or rerun a workflow."""
    workflow_name: str = Field(..., description="Name of the workflow to execute")
    inputs: Dict[str, Any] = Field(..., description="Input data for the workflow")
    rerun_config: Optional[Dict[str, Any]] = Field(None, description="Configuration for re-running with feedback")


class JobResponse(BaseModel):
    """Response with job ID for async workflow execution."""
    job_id: str


class WorkflowStatusResponse(BaseModel):
    """Response for workflow status check."""
    job_id: str
    status: Literal["running", "complete", "failed"]
    current_step: Optional[str] = None
    outputs: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class WorkflowInfo(BaseModel):
    """Information about an available workflow."""
    name: str
    description: str
    required_inputs: List[str]


class AvailableWorkflowsResponse(BaseModel):
    """List of available workflows."""
    workflows: List[WorkflowInfo]


class AgentPosition(BaseModel):
    """2D position for a node on the frontend canvas."""

    x: float
    y: float


class AgentNode(BaseModel):
    """Metadata describing a single agent node in the frontend graph."""

    id: str
    label: str
    description: str
    workflow: str
    node_type: Literal["start", "end", "conquered", "undiscovered", "island"]
    focus: str
    position: AgentPosition


class AgentEdge(BaseModel):
    """Directed edge between two agent nodes."""

    id: str
    source: str
    target: str
    label: Optional[str] = None


class AgentGraphResponse(BaseModel):
    """Complete agent graph definition (nodes + edges)."""

    nodes: List[AgentNode]
    edges: List[AgentEdge]


class AgentQueryRequest(BaseModel):
    """Request payload for querying a specific agent from the UI."""

    agent_id: str
    prompt: str
    context: Optional[Dict[str, str]] = None


class AgentQueryResponse(BaseModel):
    """Structured response returned by an agent simulation."""

    agent_id: str
    agent_label: str
    workflow: str
    summary: str
    insights: List[str]
    recommended_actions: List[str]


# ============================================================================
# Strategy & Ideation Agent Output Schemas
# ============================================================================

class ProductIdea(BaseModel):
    """A brainstormed product idea."""
    name: str
    one_liner: str
    target_users: List[str]
    key_value: str
    key_risks: List[str]


class MarketSizeNumber(BaseModel):
    """Market size estimate with explanation."""
    value: float = Field(..., description="Market size in dollars per year")
    explanation: str


class MarketSizing(BaseModel):
    """Market sizing estimates (TAM/SAM/SOM)."""
    assumptions: List[str]
    numbers: Dict[str, MarketSizeNumber] = Field(..., description="Keys: tam, sam, som")


class Scenario(BaseModel):
    """A planning scenario (best/base/worst case)."""
    name: str
    description: str
    key_drivers: List[str]
    product_implications: List[str]
    metrics_outlook: str


class ScenarioPlan(BaseModel):
    """Three scenarios for planning."""
    best_case: Scenario
    base_case: Scenario
    worst_case: Scenario


class AlignmentScore(BaseModel):
    """Alignment score for a product idea."""
    id: str
    title: str
    supports_needs: List[str]
    supports_goals: List[str]
    alignment_score: Literal["High", "Medium", "Low", "None"]
    comments: str


# ============================================================================
# Customer & Market Research Agent Output Schemas
# ============================================================================

class FeedbackTheme(BaseModel):
    """A theme extracted from customer feedback."""
    name: str
    description: str
    example_ids: List[str]


class PainPoint(BaseModel):
    """A customer pain point."""
    summary: str
    severity: Literal["High", "Medium", "Low"]
    segments_most_affected: List[str]


class Delighter(BaseModel):
    """Something customers love."""
    summary: str
    why_users_love_this: str


class SampleQuote(BaseModel):
    """A sample customer quote."""
    id: str
    segment: str
    quote: str


class CustomerFeedbackSynthesis(BaseModel):
    """Synthesized customer feedback."""
    themes: List[FeedbackTheme]
    top_pain_points: List[PainPoint]
    top_delighters: List[Delighter]
    sample_quotes: List[SampleQuote]


class CompetitorInfo(BaseModel):
    """Information about a competitor."""
    name: str
    target_segments: List[str]
    key_strengths: List[str]
    key_weaknesses: List[str]
    notable_features: List[str]
    pricing_position: Literal["Cheaper", "Similar", "More expensive", "Unknown"]


class CompetitorAnalysis(BaseModel):
    """Competitive landscape analysis."""
    competitors: List[CompetitorInfo]
    market_gaps: List[str]
    differentiation_opportunities: List[str]


class TrendCluster(BaseModel):
    """A cluster of related trends."""
    name: str
    description: str
    supporting_signals: List[str]


class ProductOpportunity(BaseModel):
    """Product opportunity from trends."""
    idea: str
    related_trend_cluster: str
    potential_impact: Literal["High", "Medium", "Low"]
    time_horizon: Literal["Now", "1-2 years", "3-5 years"]


class TrendSynthesis(BaseModel):
    """Industry trends synthesis."""
    trend_clusters: List[TrendCluster]
    risks_if_ignored: List[str]
    product_opportunities: List[ProductOpportunity]


# ============================================================================
# Requirements & Development Agent Output Schemas
# ============================================================================

class UserStory(BaseModel):
    """A user story with acceptance criteria."""
    id: str
    user_story: str
    acceptance_criteria: List[str]
    notes: Optional[str] = None


class RefinedStory(BaseModel):
    """A refined user story."""
    improved_user_story: str
    acceptance_criteria: List[str]
    edge_cases: List[str]
    questions_for_team: List[str]


class BacklogItem(BaseModel):
    """A prioritized backlog item."""
    id: str
    title: str
    description: Optional[str] = None
    priority_label: Literal["Now", "Next", "Later"]
    impact: Literal["High", "Medium", "Low"]
    effort: Literal["High", "Medium", "Low"]
    confidence: Literal["High", "Medium", "Low"]
    rationale: str


class BacklogPrioritization(BaseModel):
    """Prioritized backlog with ordering."""
    items: List[BacklogItem]
    ordering: List[str] = Field(..., description="Item IDs in recommended order")


# ============================================================================
# Prototyping & Testing Agent Output Schemas
# ============================================================================

class WireframeSection(BaseModel):
    """A section in a wireframe."""
    name: str
    purpose: str
    contents: List[str]


class WireframeSpec(BaseModel):
    """Low-fidelity wireframe specification."""
    page_summary: str
    layout: str = Field(..., description="ASCII wireframe layout")
    sections: List[WireframeSection]
    open_questions: List[str]


class ManualTest(BaseModel):
    """A manual test case."""
    id: str
    title: str
    steps: List[str]
    expected_result: str


class AutomationSuggestion(BaseModel):
    """Suggestion for test automation."""
    name: str
    description: str
    suggested_level: Literal["unit", "integration", "e2e"]


class TestPlan(BaseModel):
    """Test plan with manual and automated tests."""
    manual_tests: List[ManualTest]
    gherkin_scenarios: List[str]
    automation_suggestions: List[AutomationSuggestion]


class ChangeLogEntry(BaseModel):
    """A design change log entry."""
    change: str
    rationale: str
    feedback_ids_addressed: List[str]


class DesignIteration(BaseModel):
    """Design iteration with changes."""
    updated_wireframe: WireframeSpec
    change_log: List[ChangeLogEntry]
    remaining_questions: List[str]


# ============================================================================
# GTM Execution Agent Output Schemas
# ============================================================================

class Persona(BaseModel):
    """A user persona."""
    name: str
    segment_label: str
    short_bio: str
    goals: List[str]
    pains: List[str]
    triggers_to_try_us: List[str]
    objections: List[str]
    key_messages: List[str]


class Positioning(BaseModel):
    """Product positioning."""
    one_liner: str
    elevator_pitch: str
    key_differentiators: List[str]


class PersonaMessaging(BaseModel):
    """Messaging for a specific persona."""
    persona_name: str
    key_messages: List[str]


class ChannelPlan(BaseModel):
    """Marketing channel plan."""
    channel: str
    objective: str
    primary_audience: str
    example_tactics: List[str]


class LaunchPhase(BaseModel):
    """A launch phase."""
    name: str
    timing_hint: str
    key_activities: List[str]
    success_metrics: List[str]


class GTMStrategy(BaseModel):
    """Go-to-market strategy."""
    positioning: Positioning
    messaging_by_persona: List[PersonaMessaging]
    channels_plan: List[ChannelPlan]
    launch_phases: List[LaunchPhase]


class ReleaseNotesSection(BaseModel):
    """Release notes for a specific audience."""
    summary: str
    bullets: List[str]


class InternalChangelog(BaseModel):
    """Internal changelog details."""
    technical_notes: List[str]
    breaking_changes: List[str]
    rollout_notes: List[str]


class ReleaseNotes(BaseModel):
    """Release notes for different audiences."""
    for_end_users: ReleaseNotesSection
    for_sales_support: ReleaseNotesSection
    internal_changelog: InternalChangelog


# ============================================================================
# Automation Agent Output Schemas
# ============================================================================

class BacklogCluster(BaseModel):
    """A cluster of related tickets."""
    cluster_id: str
    representative_ticket_ids: List[str]
    canonical_user_story: str
    acceptance_criteria: List[str]
    tags: List[str]
    rough_priority: Literal["High", "Medium", "Low"]


class SprintPlan(BaseModel):
    """Sprint planning output."""
    sprint_goal: str
    rationale: List[str]
    key_risks: List[str]
    stretch_items: List[str]


class TeamUpdate(BaseModel):
    """Cross-team update summary."""
    team: str
    key_wins: List[str]
    key_risks: List[str]


class CrossTeamAlignment(BaseModel):
    """Cross-team alignment report."""
    overall_summary: List[str]
    dependencies_and_risks: List[str]
    by_team: List[TeamUpdate]
    recommended_actions: List[str]


class MeetingInsights(BaseModel):
    """Insights from meeting notes."""
    summary: List[str]
    decisions: List[str]
    action_items: List[Dict[str, str]] = Field(..., description="Each has description, owner, suggested_due")
    open_questions: List[str]


class OKRAlignment(BaseModel):
    """OKR to backlog alignment."""
    okr_id: str
    okr_description: str
    aligned_backlog_items: List[str]
    gaps: List[str]
    recommended_new_items: List[str]
