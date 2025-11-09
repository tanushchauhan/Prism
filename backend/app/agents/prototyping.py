"""
Prototyping & Testing Agents.
Based on prototyping_testing_tools.ipynb.
"""
import json
from typing import List, Dict, Any
from app.state import GraphState
from app.schemas import WireframeSpec, TestPlan, DesignIteration
from app.agents.strategy import call_llm, parse_json_response, normalize_ids


def wireframe_spec_generator_agent(state: GraphState) -> GraphState:
    """
    Generate low-fidelity wireframe specification from page goal and elements.
    
    Expected inputs:
    - page_goal: str - The goal/purpose of the page
    - key_elements: List[str] - Key UI elements to include
    - constraints: str (optional) - Design constraints
    
    Output: WireframeSpec
    """
    page_goal = state["inputs"].get("page_goal", "")
    key_elements = state["inputs"].get("key_elements", [])
    constraints = state["inputs"].get("constraints", "")
    
    if not page_goal or not key_elements:
        state["errors"]["WireframeSpecGeneratorAgent"] = "Missing required inputs: page_goal and/or key_elements"
        return state
    
    elements_text = "\n- " + "\n- ".join(key_elements)
    
    prompt = f"""
You are a UX designer creating a LOW-FIDELITY wireframe.

Page goal:
\"\"\"{page_goal}\"\"\"

Key elements to include:
{elements_text}

Constraints / notes:
\"\"\"{constraints}\"\"\"

Return a JSON object with:
- page_summary        (1–2 sentences)
- layout              (ASCII wireframe using simple boxes and labels)
- sections: array of objects with:
    - name
    - purpose
    - contents (array of bulleted items)
- open_questions      (array of questions for PM/Eng)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        wireframe_data = parse_json_response(raw)
        wireframe = WireframeSpec(**wireframe_data)
        state["outputs"]["WireframeSpecGeneratorAgent"] = wireframe.dict()
    except Exception as e:
        state["errors"]["WireframeSpecGeneratorAgent"] = str(e)
    
    return state


def html_mockup_generator_agent(state: GraphState) -> GraphState:
    """
    Convert wireframe spec into simple HTML mockup.
    
    Expected inputs:
    - Uses output from WireframeSpecGeneratorAgent or
    - wireframe_spec: Dict - Wireframe specification
    
    Output: str (HTML content)
    """
    wireframe_spec = state["outputs"].get("WireframeSpecGeneratorAgent")
    
    if not wireframe_spec:
        wireframe_spec = state["inputs"].get("wireframe_spec")
    
    if not wireframe_spec:
        state["errors"]["HTMLMockupGeneratorAgent"] = "Missing required input: wireframe_spec"
        return state
    
    spec_json = json.dumps(wireframe_spec, indent=2)
    
    prompt = f"""
You are a frontend engineer.

You are given a low-fi wireframe spec as JSON:

{spec_json}

Create a simple, responsive HTML mockup (no JS) that:
- Uses semantic HTML tags where possible
- Uses basic inline CSS or a <style> block
- Includes: header, main content, and clear visual grouping

Return ONLY the HTML (starting with <!DOCTYPE html>).
"""
    
    try:
        html = call_llm(prompt)
        state["outputs"]["HTMLMockupGeneratorAgent"] = html
    except Exception as e:
        state["errors"]["HTMLMockupGeneratorAgent"] = str(e)
    
    return state


def test_case_generator_agent(state: GraphState) -> GraphState:
    """
    Generate test cases from user story and acceptance criteria.
    
    Expected inputs:
    - user_story: str - The user story
    - acceptance_criteria: List[str] - Acceptance criteria
    
    Output: TestPlan
    """
    user_story = state["inputs"].get("user_story", "")
    acceptance_criteria = state["inputs"].get("acceptance_criteria", [])
    
    if not user_story or not acceptance_criteria:
        state["errors"]["TestCaseGeneratorAgent"] = "Missing required inputs: user_story and/or acceptance_criteria"
        return state
    
    ac_text = "\n- " + "\n- ".join(acceptance_criteria)
    
    prompt = f"""
You are a QA engineer.

User story:
\"\"\"{user_story}\"\"\"

Acceptance criteria:
{ac_text}

Return a JSON object with:
- manual_tests: array of objects:
    - id
    - title
    - steps (array of numbered steps)
    - expected_result
- gherkin_scenarios: array of strings, each a full Given/When/Then scenario
- automation_suggestions: array of objects:
    - name
    - description
    - suggested_level ("unit", "integration", "e2e")

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        test_data = parse_json_response(raw)
        test_data = normalize_ids(test_data)
        test_plan = TestPlan(**test_data)
        state["outputs"]["TestCaseGeneratorAgent"] = test_plan.dict()
    except Exception as e:
        state["errors"]["TestCaseGeneratorAgent"] = str(e)
    
    return state


def design_iteration_agent(state: GraphState) -> GraphState:
    """
    Iterate on wireframe design based on user feedback.
    
    Expected inputs:
    - wireframe_spec: Dict - Current wireframe specification
    - feedback_items: List[Dict] - User feedback with user, segment, comment, severity
    
    Output: DesignIteration
    """
    wireframe_spec = state["inputs"].get("wireframe_spec")
    feedback_items = state["inputs"].get("feedback_items", [])
    
    if not wireframe_spec:
        wireframe_spec = state["outputs"].get("WireframeSpecGeneratorAgent")
    
    if not wireframe_spec or not feedback_items:
        state["errors"]["DesignIterationAgent"] = "Missing required inputs: wireframe_spec and/or feedback_items"
        return state
    
    spec_json = json.dumps(wireframe_spec, indent=2)
    feedback_json = json.dumps(feedback_items, indent=2)
    
    prompt = f"""
You are a UX designer iterating on a low-fidelity design.

Current wireframe spec (JSON):
{spec_json}

User feedback (JSON array):
{feedback_json}

1) Propose changes that address the most important usability issues.
2) Return a JSON object with:
   - updated_wireframe:
       - page_summary
       - layout
       - sections (same format as original, array with name, purpose, contents)
       - open_questions
   - change_log: array of objects:
       - change
       - rationale
       - feedback_ids_addressed (array of user ids or indexes)
   - remaining_questions: array of questions for next round of testing

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        iteration_data = parse_json_response(raw)
        iteration = DesignIteration(**iteration_data)
        state["outputs"]["DesignIterationAgent"] = iteration.dict()
    except Exception as e:
        state["errors"]["DesignIterationAgent"] = str(e)
    
    return state
