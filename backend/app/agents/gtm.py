"""
Go-to-Market Execution Agents.
Based on gtm_execution_tools.ipynb.
"""
import json
from typing import List, Dict, Any
from app.state import GraphState
from app.schemas import Persona, GTMStrategy, ReleaseNotes
from app.agents.strategy import call_llm, parse_json_response, normalize_ids


def persona_development_agent(state: GraphState) -> GraphState:
    """
    Generate user personas from product context and research snippets.
    
    Expected inputs:
    - product_context: str - Description of the product
    - segments: List[str] - Target segments
    - research_snippets: List[str] - Quotes and observations from research
    
    Output: List[Persona]
    """
    product_context = state["inputs"].get("product_context", "")
    segments = state["inputs"].get("segments", [])
    research_snippets = state["inputs"].get("research_snippets", [])
    
    if not product_context:
        state["errors"]["PersonaDevelopmentAgent"] = "Missing required input: product_context"
        return state
    
    segments_text = "\n- " + "\n- ".join(segments) if segments else "None"
    research_text = "\n- " + "\n- ".join(research_snippets) if research_snippets else "None"
    
    prompt = f"""
You are a Product Marketing Manager creating lightweight personas.

Product context:
\"\"\"{product_context}\"\"\"

Target segments:
{segments_text}

Research snippets (quotes, observations, metrics):
{research_text}

Create 3–5 personas and return them as a JSON array.
Each persona should have:
- name
- segment_label
- short_bio              (2–3 sentences)
- goals                  (array of bullets)
- pains                  (array of bullets)
- triggers_to_try_us     (array of bullets: why they'd consider this product now)
- objections             (array of bullets: what might stop them)
- key_messages           (array of bullets: 3–5 messages that resonate)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        personas_data = parse_json_response(raw)
        personas = [Persona(**p) for p in personas_data]
        state["outputs"]["PersonaDevelopmentAgent"] = [p.dict() for p in personas]
    except Exception as e:
        state["errors"]["PersonaDevelopmentAgent"] = str(e)
    
    return state


def gtm_strategy_agent(state: GraphState) -> GraphState:
    """
    Generate comprehensive GTM strategy including positioning, messaging, and launch plan.
    
    Expected inputs:
    - product_brief: str - Product description and value prop
    - personas: List[Dict] - User personas (or use output from PersonaDevelopmentAgent)
    - launch_goal: str - Primary launch success criterion
    - constraints: str (optional) - Launch constraints
    
    Output: GTMStrategy
    """
    product_brief = state["inputs"].get("product_brief", "")
    personas = state["inputs"].get("personas")
    launch_goal = state["inputs"].get("launch_goal", "")
    constraints = state["inputs"].get("constraints", "")
    
    if not personas:
        personas = state["outputs"].get("PersonaDevelopmentAgent", [])
    
    if not product_brief or not personas or not launch_goal:
        state["errors"]["GTMStrategyAgent"] = "Missing required inputs: product_brief, personas, and/or launch_goal"
        return state
    
    personas_json = json.dumps(personas, indent=2)
    
    prompt = f"""
You are a Product Marketing Manager planning a Go-to-Market (GTM) launch.

Product brief:
\"\"\"{product_brief}\"\"\"

Launch goal (primary success criterion):
\"\"\"{launch_goal}\"\"\"

Personas (JSON):
{personas_json}

Constraints/notes:
\"\"\"{constraints}\"\"\"

Return a JSON object with:
- positioning:
    - one_liner
    - elevator_pitch
    - key_differentiators   (array)
- messaging_by_persona: array of objects:
    - persona_name
    - key_messages          (3–5 bullets)
- channels_plan: array of objects:
    - channel               (e.g., email, in-app, social, campus ambassadors)
    - objective
    - primary_audience
    - example_tactics       (array of bullets)
- launch_phases: array of objects:
    - name                  (e.g., Pre-launch, Launch week, Post-launch)
    - timing_hint           (e.g., 2 weeks before, launch week, 4 weeks after)
    - key_activities        (array of bullets)
    - success_metrics       (array of metric names)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        gtm_data = parse_json_response(raw)
        gtm = GTMStrategy(**gtm_data)
        state["outputs"]["GTMStrategyAgent"] = gtm.dict()
    except Exception as e:
        state["errors"]["GTMStrategyAgent"] = str(e)
    
    return state


def release_notes_agent(state: GraphState) -> GraphState:
    """
    Generate release notes for different audiences from feature list.
    
    Expected inputs:
    - features: List[Dict] - Features with id, title, description, type
    - context: str (optional) - Release context
    
    Output: ReleaseNotes
    """
    features = state["inputs"].get("features", [])
    context = state["inputs"].get("context", "")
    
    if not features:
        state["errors"]["ReleaseNotesAgent"] = "Missing required input: features"
        return state
    
    features_json = json.dumps(features, indent=2)
    
    prompt = f"""
You are a Product Marketing Manager writing release notes.

Context:
\"\"\"{context}\"\"\"

New release features (JSON):
{features_json}

Return a JSON object with:
- for_end_users:
    - summary          (1–2 sentence high-level explanation)
    - bullets          (3–7 bullets, friendly tone, focus on value)
- for_sales_support:
    - summary          (1–2 sentence explanation)
    - bullets          (3–7 bullets focusing on how this affects demos, objections, common questions)
- internal_changelog:
    - technical_notes  (array of slightly more detailed / technical bullets)
    - breaking_changes (array; can be empty)
    - rollout_notes    (array of bullets about feature flags, gradual rollout, known caveats)

Use simple, clear language. Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        notes_data = parse_json_response(raw)
        notes = ReleaseNotes(**notes_data)
        state["outputs"]["ReleaseNotesAgent"] = notes.dict()
    except Exception as e:
        state["errors"]["ReleaseNotesAgent"] = str(e)
    
    return state


def stakeholder_communication_agent(state: GraphState) -> GraphState:
    """
    Generate stakeholder launch status update.
    
    Expected inputs:
    - launch_status: Dict - Status with phase, highlights, metrics, risks, next_steps
    - audience: str - Target audience (e.g., "execs", "internal_stakeholders", "sales_support")
    
    Output: str (Markdown message)
    """
    launch_status = state["inputs"].get("launch_status", {})
    audience = state["inputs"].get("audience", "internal_stakeholders")
    
    if not launch_status:
        state["errors"]["StakeholderCommunicationAgent"] = "Missing required input: launch_status"
        return state
    
    status_json = json.dumps(launch_status, indent=2)
    
    prompt = f"""
You are a Product Manager writing a concise launch status update.

Audience type: {audience}

Launch status (JSON):
{status_json}

Write a short Markdown message suitable for:
- email or Slack
- skimmable in under 60 seconds

Include sections:
- What shipped
- Early results (with any metrics provided)
- Risks / Issues
- Next steps / asks

Tone: clear, calm, confident. Avoid jargon.
Return ONLY the Markdown text.
"""
    
    try:
        md = call_llm(prompt)
        state["outputs"]["StakeholderCommunicationAgent"] = md
    except Exception as e:
        state["errors"]["StakeholderCommunicationAgent"] = str(e)
    
    return state
