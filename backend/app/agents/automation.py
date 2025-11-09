"""
Automation Agents for GenAI PO Copilot features.
Based on genai_backlog_grooming.ipynb, genai_sprint_planning.ipynb,
genai_cross_team_alignment.ipynb, genai_meeting_copilot.ipynb, etc.
"""
import json
from typing import List, Dict, Any
from app.state import GraphState
from app.schemas import (
    BacklogCluster,
    SprintPlan,
    CrossTeamAlignment,
    MeetingInsights,
    OKRAlignment,
)
from app.agents.strategy import call_llm, parse_json_response, normalize_ids


def backlog_grooming_agent(state: GraphState) -> GraphState:
    """
    Cluster raw tickets and generate canonical stories with priority.
    
    Expected inputs:
    - raw_tickets: List[Dict] - Tickets with id, source, title, body
    
    Output: List[BacklogCluster]
    """
    tickets = state["inputs"].get("raw_tickets", [])
    
    if not tickets:
        state["errors"]["BacklogGroomingAgent"] = "Missing required input: raw_tickets"
        return state
    
    tickets_json = json.dumps(tickets, indent=2)
    
    prompt = f"""
You are a Product Owner.

You are given a list of raw tickets as JSON. Your tasks:

1) Cluster related tickets by user problem.
2) For each cluster, output a JSON object with:
   - cluster_id
   - representative_ticket_ids (array)
   - canonical_user_story (As a..., I want..., so that...)
   - acceptance_criteria (3–5 items, Gherkin style)
   - tags (array of strings, e.g. ["checkout", "coupon", "mobile"])
   - rough_priority (one of: High, Medium, Low)

Return a JSON array of clusters, no extra text.

Tickets:
{tickets_json}
"""
    
    try:
        raw = call_llm(prompt)
        clusters_data = parse_json_response(raw)
        clusters_data = normalize_ids(clusters_data)
        clusters = [BacklogCluster(**c) for c in clusters_data]
        state["outputs"]["BacklogGroomingAgent"] = [c.dict() for c in clusters]
    except Exception as e:
        state["errors"]["BacklogGroomingAgent"] = str(e)
    
    return state


def sprint_planning_agent(state: GraphState) -> GraphState:
    """
    Generate sprint plan with goal, rationale, and risk assessment.
    
    Expected inputs:
    - selected_items: List[Dict] - Backlog items selected for the sprint
    - team_velocity: int - Team velocity in story points
    
    Output: SprintPlan
    """
    selected_items = state["inputs"].get("selected_items", [])
    team_velocity = state["inputs"].get("team_velocity", 0)
    
    if not selected_items or not team_velocity:
        state["errors"]["SprintPlanningAgent"] = "Missing required inputs: selected_items and/or team_velocity"
        return state
    
    selected_json = json.dumps(selected_items, indent=2)
    
    prompt = f"""
You are a Scrum Product Owner.

Given this subset of backlog items and a team velocity of {team_velocity} story points:

Selected items (JSON):
{selected_json}

Return a JSON object with:
- sprint_goal: (1–2 sentences)
- rationale: (3–5 bullets explaining why this set of work is coherent)
- key_risks: (3 key risks or dependencies to watch)
- stretch_items: (2 additional item descriptions that could be stretch goals if the team finishes early)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        plan_data = parse_json_response(raw)
        plan = SprintPlan(**plan_data)
        state["outputs"]["SprintPlanningAgent"] = plan.dict()
    except Exception as e:
        state["errors"]["SprintPlanningAgent"] = str(e)
    
    return state


def cross_team_alignment_agent(state: GraphState) -> GraphState:
    """
    Generate cross-team alignment report from team updates.
    
    Expected inputs:
    - team_updates: List[Dict] - Updates with team name and update text
    
    Output: CrossTeamAlignment
    """
    team_updates = state["inputs"].get("team_updates", [])
    
    if not team_updates:
        state["errors"]["CrossTeamAlignmentAgent"] = "Missing required input: team_updates"
        return state
    
    updates_json = json.dumps(team_updates, indent=2)
    
    prompt = f"""
You are a Program Manager summarizing cross-team progress.

You are given an array of team_updates (JSON with team, update):

{updates_json}

Return a JSON object with:
- overall_summary: array of 3–5 bullets focusing on outcomes and major movements
- dependencies_and_risks: array of bullets like "Team X depends on Team Y for..."
- by_team: array of objects with:
    - team: team name
    - key_wins: 2–3 bullets
    - key_risks: 2–3 bullets about blockers
- recommended_actions: 3–5 bullets max, each starting with a verb (Align, Decide, Schedule, etc)

Keep it concise and executive-ready. Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        alignment_data = parse_json_response(raw)
        alignment = CrossTeamAlignment(**alignment_data)
        state["outputs"]["CrossTeamAlignmentAgent"] = alignment.dict()
    except Exception as e:
        state["errors"]["CrossTeamAlignmentAgent"] = str(e)
    
    return state


def meeting_copilot_agent(state: GraphState) -> GraphState:
    """
    Extract insights from meeting notes: summary, decisions, actions, questions.
    
    Expected inputs:
    - meeting_notes: str - Raw meeting notes or transcript
    
    Output: MeetingInsights
    """
    meeting_notes = state["inputs"].get("meeting_notes", "")
    
    if not meeting_notes:
        state["errors"]["MeetingCopilotAgent"] = "Missing required input: meeting_notes"
        return state
    
    prompt = f"""
You are an assistant helping a product team collaborate.

Given the meeting notes below, return a JSON object with:

- summary: 3–5 bullet points
- decisions: array of short strings
- action_items: array of objects with fields:
    - description
    - owner (if you can infer)
    - suggested_due ("this sprint", "next sprint", or "unknown")
- open_questions: array of strings

Respond with **valid JSON only**, no extra commentary.

Meeting notes:
{meeting_notes}
"""
    
    try:
        raw = call_llm(prompt)
        insights_data = parse_json_response(raw)
        insights = MeetingInsights(**insights_data)
        state["outputs"]["MeetingCopilotAgent"] = insights.dict()
    except Exception as e:
        state["errors"]["MeetingCopilotAgent"] = str(e)
    
    return state


def okr_backlog_alignment_agent(state: GraphState) -> GraphState:
    """
    Align backlog items to OKRs and identify gaps.
    
    Expected inputs:
    - okrs: List[Dict] - OKRs with id and description
    - backlog_items: List[Dict] - Backlog items with id and description
    
    Output: List[OKRAlignment]
    """
    okrs = state["inputs"].get("okrs", [])
    backlog_items = state["inputs"].get("backlog_items", [])
    
    if not okrs or not backlog_items:
        state["errors"]["OKRBacklogAlignmentAgent"] = "Missing required inputs: okrs and/or backlog_items"
        return state
    
    okrs_json = json.dumps(okrs, indent=2)
    backlog_json = json.dumps(backlog_items, indent=2)
    
    prompt = f"""
You are a Product Manager aligning backlog to OKRs.

OKRs (JSON array with id and description):
{okrs_json}

Backlog items (JSON array with id and description):
{backlog_json}

For each OKR, return a JSON object with:
- okr_id: (copy from input)
- okr_description: (copy from input)
- aligned_backlog_items: array of backlog item IDs that support this OKR
- gaps: array of bullets describing what's missing to achieve this OKR
- recommended_new_items: array of brief descriptions of new work items needed

Return a JSON ARRAY of these alignment objects.
Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        alignments_data = parse_json_response(raw)
        alignments = [OKRAlignment(**a) for a in alignments_data]
        state["outputs"]["OKRBacklogAlignmentAgent"] = [a.dict() for a in alignments]
    except Exception as e:
        state["errors"]["OKRBacklogAlignmentAgent"] = str(e)
    
    return state


def metrics_reporting_agent(state: GraphState) -> GraphState:
    """
    Generate metrics report and insights from product data.
    
    Expected inputs:
    - metrics_data: Dict - Metrics with current values, trends, targets
    - time_period: str - Time period for the report
    
    Output: str (Markdown report)
    """
    metrics_data = state["inputs"].get("metrics_data", {})
    time_period = state["inputs"].get("time_period", "this sprint")
    
    if not metrics_data:
        state["errors"]["MetricsReportingAgent"] = "Missing required input: metrics_data"
        return state
    
    metrics_json = json.dumps(metrics_data, indent=2)
    
    prompt = f"""
You are a Product Manager creating a metrics report.

Time period: {time_period}

Metrics data (JSON):
{metrics_json}

Write a concise Markdown report with sections:

1) Executive Summary
   - 3–5 bullets highlighting the most important movements

2) Metrics Details
   - For each metric: current value, trend (up/down/flat), comparison to target
   - Brief commentary on why it moved

3) Insights & Recommendations
   - 3–5 bullets about what to do next based on the data

Keep it actionable and concise. Return ONLY the Markdown text.
"""
    
    try:
        md = call_llm(prompt)
        state["outputs"]["MetricsReportingAgent"] = md
    except Exception as e:
        state["errors"]["MetricsReportingAgent"] = str(e)
    
    return state
