"""
Requirements & Development Agents.
Based on requirements_dev_tools.ipynb.
"""
import json
from typing import List, Dict, Any
from app.state import GraphState
from app.schemas import UserStory, RefinedStory, BacklogPrioritization
from app.agents.strategy import call_llm, parse_json_response, normalize_ids
from app.utils.jira_client import JiraClient


def ticket_to_story_agent(state: GraphState) -> GraphState:
    """
    Transform raw tickets into structured user stories with acceptance criteria.
    
    Expected inputs:
    - raw_tickets: List[Dict] - Raw tickets with id, title, body
    
    Output: List[UserStory]
    """
    tickets = state["inputs"].get("raw_tickets", [])
    
    if not tickets:
        state["errors"]["TicketToStoryAgent"] = "Missing required input: raw_tickets"
        return state
    
    tickets_json = json.dumps(tickets, indent=2)
    
    prompt = f"""
You are a Scrum Product Owner.

You are given a list of raw tickets as JSON:

{tickets_json}

For EACH ticket, produce a JSON object with:
- id                (copy from the ticket)
- user_story        (As a <type of user>, I want <goal>, so that <benefit>.)
- acceptance_criteria  (3–5 bullets, Gherkin style: Given/When/Then)
- notes             (optional clarifications or edge cases to discuss with the team)

Return a JSON ARRAY of these objects.
Respond with VALID JSON ONLY, no extra commentary.
"""
    
    try:
        raw = call_llm(prompt)
        stories_data = parse_json_response(raw)
        stories_data = normalize_ids(stories_data)
        stories = [UserStory(**story) for story in stories_data]
        state["outputs"]["TicketToStoryAgent"] = [story.dict() for story in stories]
    except Exception as e:
        state["errors"]["TicketToStoryAgent"] = str(e)
    
    return state


def story_refinement_agent(state: GraphState) -> GraphState:
    """
    Refine a rough user story into a dev-ready story with AC and edge cases.
    
    Expected inputs:
    - raw_story: str - The rough user story text
    - context: str (optional) - Additional context
    
    Output: RefinedStory
    """
    raw_story = state["inputs"].get("raw_story", "")
    context = state["inputs"].get("context", "")
    
    if not raw_story:
        state["errors"]["StoryRefinementAgent"] = "Missing required input: raw_story"
        return state
    
    prompt = f"""
You are a senior Product Owner helping refine a user story.

Context (optional):
\"\"\"{context}\"\"\"

Raw story text:
\"\"\"{raw_story}\"\"\"

Transform this into a JSON object with keys:
- improved_user_story   (As a..., I want..., so that...)
- acceptance_criteria   (3–7 bullets, Gherkin style)
- edge_cases            (array of bullets)
- questions_for_team    (array of questions to clarify with Eng/Design/Stakeholders)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        refined_data = parse_json_response(raw)
        refined = RefinedStory(**refined_data)
        state["outputs"]["StoryRefinementAgent"] = refined.dict()
    except Exception as e:
        state["errors"]["StoryRefinementAgent"] = str(e)
    
    return state


def backlog_prioritization_agent(state: GraphState) -> GraphState:
    """
    Prioritize backlog items with impact/effort/confidence scoring.
    
    Expected inputs:
    - backlog_items: List[Dict] - Backlog items with id, title, description
    
    Output: BacklogPrioritization
    """
    backlog_items = state["inputs"].get("backlog_items", [])
    
    if not backlog_items:
        state["errors"]["BacklogPrioritizationAgent"] = "Missing required input: backlog_items"
        return state
    
    backlog_json = json.dumps(backlog_items, indent=2)
    
    prompt = f"""
You are a Product Manager doing backlog grooming.

Given this backlog (JSON array with id, title, description):

{backlog_json}

For EACH item, assign:
- id              (copy from input)
- title           (copy from input)
- description     (copy from input if present)
- priority_label  (one of: "Now", "Next", "Later")
- impact          (High / Medium / Low) — on user value or key metrics
- effort          (High / Medium / Low) — relative complexity/size
- confidence      (High / Medium / Low) — how confident we are in the impact
- rationale       (1–3 sentences)

Also include a top-level key:
- ordering        (array of ids in the recommended implementation order, most important first)

Return a single JSON object:
{{
  "items": [...],
  "ordering": [...]
}}

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        priority_data = parse_json_response(raw)
        priority_data = normalize_ids(priority_data)
        prioritization = BacklogPrioritization(**priority_data)
        state["outputs"]["BacklogPrioritizationAgent"] = prioritization.dict()
    except Exception as e:
        state["errors"]["BacklogPrioritizationAgent"] = str(e)
    
    return state


def jira_story_creation_agent(state: GraphState) -> GraphState:
    """
    Create Jira stories from refined user stories.
    
    Expected inputs:
    - project_key: str - Jira project key
    - stories: List[Dict] - User stories to create (with user_story, acceptance_criteria)
      OR uses output from TicketToStoryAgent
    
    Output: List[Dict] - Created story details with key and url
    """
    project_key = state["inputs"].get("project_key", "")
    stories = state["inputs"].get("stories", [])
    
    # If no stories in inputs, try to get from TicketToStoryAgent output
    if not stories:
        stories = state["outputs"].get("TicketToStoryAgent", [])
    
    if not project_key or not stories:
        state["errors"]["JiraStoryCreationAgent"] = "Missing required inputs: project_key and/or stories"
        return state
    
    try:
        jira = JiraClient()
        created_stories = []
        
        for story in stories:
            user_story = story.get("user_story", "")
            summary = user_story[:100] if len(user_story) > 100 else user_story
            
            # Build description from acceptance criteria
            ac = story.get("acceptance_criteria", [])
            change_summary = user_story
            if ac:
                change_summary += "\n\nAcceptance Criteria:\n" + "\n".join(f"- {criterion}" for criterion in ac)
            
            success, result = jira.safe_create_story(
                project_key=project_key,
                summary=summary,
                change_summary=change_summary,
            )
            
            if success:
                created_stories.append({
                    "original_id": story.get("id"),
                    "jira_key": result["key"],
                    "jira_url": result["url"],
                })
            else:
                created_stories.append({
                    "original_id": story.get("id"),
                    "error": result["error"],
                })
        
        state["outputs"]["JiraStoryCreationAgent"] = created_stories
    except Exception as e:
        state["errors"]["JiraStoryCreationAgent"] = str(e)
    
    return state
