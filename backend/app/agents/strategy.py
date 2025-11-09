"""
Product Strategy & Ideation Agents.
Based on strategy_ideation_tools.ipynb.
"""
import json
import os
from typing import List, Dict, Any
import google.generativeai as genai
from app.state import GraphState
from app.schemas import ProductIdea, MarketSizing, ScenarioPlan, AlignmentScore


def get_gemini_client():
    """Get Gemini API configuration."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable must be set")
    
    model_name = os.environ.get("GEMINI_MODEL", "gemini-pro")
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(model_name)


def call_llm(prompt: str, model_name: str = None) -> str:
    """
    Call Google Gemini API.
    
    Args:
        prompt: The prompt to send to the model
        model_name: The model to use (optional, uses GEMINI_MODEL env var or defaults to gemini-pro)
    
    Returns:
        The model's response text
    """
    model = get_gemini_client()
    response = model.generate_content(prompt)
    return response.text


def parse_json_response(raw: str) -> Any:
    """Parse JSON from LLM response, stripping code fences if present."""
    import re
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", s, flags=re.DOTALL).strip()
    return json.loads(s)


def normalize_ids(data: Any) -> Any:
    """
    Recursively convert all 'id' fields to strings in the data structure.
    LLMs often return integers for IDs, but our schemas expect strings.
    """
    if isinstance(data, dict):
        return {k: str(v) if k == "id" else normalize_ids(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [normalize_ids(item) for item in data]
    return data


def brainstorming_agent(state: GraphState) -> GraphState:
    """
    Brainstorm product ideas from a problem brief.
    
    Expected inputs:
    - problem_brief: str - Description of the problem/opportunity
    - n_ideas: int (optional) - Number of ideas to generate (default: 6)
    
    Output: List[ProductIdea]
    """
    brief = state["inputs"].get("problem_brief", "")
    n_ideas = state["inputs"].get("n_ideas", 6)
    
    if not brief:
        state["errors"]["BrainstormingAgent"] = "Missing required input: problem_brief"
        return state
    
    prompt = f"""
You are a product strategist.

Given the brief:

\"\"\"{brief}\"\"\"

1) Brainstorm {n_ideas} distinct product ideas.
2) For each idea, respond as a JSON object with:
   - name
   - one_liner
   - target_users (array of short strings)
   - key_value (1–2 sentences)
   - key_risks (array of short bullets)

Return VALID JSON ONLY as an array of ideas.
"""
    
    try:
        raw = call_llm(prompt)
        ideas_data = parse_json_response(raw)
        ideas = [ProductIdea(**idea) for idea in ideas_data]
        state["outputs"]["BrainstormingAgent"] = [idea.dict() for idea in ideas]
    except Exception as e:
        state["errors"]["BrainstormingAgent"] = str(e)
    
    return state


def quick_market_sizing_agent(state: GraphState) -> GraphState:
    """
    Generate quick market sizing (TAM/SAM/SOM) estimates.
    
    Expected inputs:
    - market_context: str - Context for market sizing
    
    Output: MarketSizing
    """
    context = state["inputs"].get("market_context", "")
    
    if not context:
        state["errors"]["QuickMarketSizingAgent"] = "Missing required input: market_context"
        return state
    
    prompt = f"""
You are a product strategist doing rough market sizing.

Context:
\"\"\"{context}\"\"\"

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
    
    try:
        raw = call_llm(prompt)
        market_data = parse_json_response(raw)
        market = MarketSizing(**market_data)
        state["outputs"]["QuickMarketSizingAgent"] = market.dict()
    except Exception as e:
        state["errors"]["QuickMarketSizingAgent"] = str(e)
    
    return state


def scenario_planning_agent(state: GraphState) -> GraphState:
    """
    Generate three planning scenarios (best/base/worst case).
    
    Expected inputs:
    - product_description: str - Description of the product
    - uncertainties: List[str] - Key uncertainties to explore
    
    Output: ScenarioPlan
    """
    product_desc = state["inputs"].get("product_description", "")
    uncertainties = state["inputs"].get("uncertainties", [])
    
    if not product_desc or not uncertainties:
        state["errors"]["ScenarioPlanningAgent"] = "Missing required inputs: product_description and/or uncertainties"
        return state
    
    uncertainties_text = "\n- " + "\n- ".join(uncertainties)
    
    prompt = f"""
You are helping a product team with scenario planning.

Product:
\"\"\"{product_desc}\"\"\"

Key uncertainties:
{uncertainties_text}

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
    
    try:
        raw = call_llm(prompt)
        scenarios_data = parse_json_response(raw)
        scenarios = ScenarioPlan(**scenarios_data)
        state["outputs"]["ScenarioPlanningAgent"] = scenarios.dict()
    except Exception as e:
        state["errors"]["ScenarioPlanningAgent"] = str(e)
    
    return state


def alignment_agent(state: GraphState) -> GraphState:
    """
    Align product ideas with customer needs and business goals.
    
    Expected inputs:
    - customer_needs: List[str] - Customer needs to address
    - business_goals: List[str] - Business goals to achieve
    - ideas: List[Dict] - Product ideas to evaluate (with 'id' and 'title')
    
    Output: List[AlignmentScore]
    """
    customer_needs = state["inputs"].get("customer_needs", [])
    business_goals = state["inputs"].get("business_goals", [])
    ideas = state["inputs"].get("ideas", [])
    
    if not customer_needs or not business_goals or not ideas:
        state["errors"]["AlignmentAgent"] = "Missing required inputs: customer_needs, business_goals, and/or ideas"
        return state
    
    needs_text = "\n- " + "\n- ".join(customer_needs)
    goals_text = "\n- " + "\n- ".join(business_goals)
    ideas_json = json.dumps(ideas, indent=2)
    
    prompt = f"""
You are a product strategist.

Customer needs:
{needs_text}

Business goals:
{goals_text}

Product ideas (JSON array with id and title):
{ideas_json}

For each idea, output:
- id
- title
- supports_needs: array of the customer needs it best supports (exact copies from the list)
- supports_goals: array of the business goals it best supports (exact copies)
- alignment_score: one of "High", "Medium", "Low", "None"
- comments: 1–2 sentence explanation

Respond with VALID JSON ONLY as an array.
"""
    
    try:
        raw = call_llm(prompt)
        alignment_data = parse_json_response(raw)
        # Normalize all id fields to strings
        alignment_data = normalize_ids(alignment_data)
        alignments = [AlignmentScore(**item) for item in alignment_data]
        state["outputs"]["AlignmentAgent"] = [alignment.dict() for alignment in alignments]
    except Exception as e:
        state["errors"]["AlignmentAgent"] = str(e)
    
    return state
