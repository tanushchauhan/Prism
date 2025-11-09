"""
Customer & Market Research Agents.
Based on customer_market_research_tools.ipynb.
"""
import json
from typing import List, Dict, Any
from app.state import GraphState
from app.schemas import (
    CustomerFeedbackSynthesis,
    CompetitorAnalysis,
    TrendSynthesis,
)
from app.agents.strategy import call_llm, parse_json_response, normalize_ids


def customer_feedback_synthesis_agent(state: GraphState) -> GraphState:
    """
    Synthesize customer feedback into themes, pain points, and delighters.
    
    Expected inputs:
    - feedback_items: List[Dict] - Customer feedback items with id, source, segment, feedback
    
    Output: CustomerFeedbackSynthesis
    """
    feedback_items = state["inputs"].get("feedback_items", [])
    
    if not feedback_items:
        state["errors"]["CustomerFeedbackSynthesisAgent"] = "Missing required input: feedback_items"
        return state
    
    feedback_json = json.dumps(feedback_items, indent=2)
    
    prompt = f"""
You are a Product Researcher.

You are given a JSON array of customer feedback items:

{feedback_json}

For this dataset, produce a single JSON object with keys:

- themes: array of objects:
    - name
    - description
    - example_ids  (array of feedback ids that relate to this theme)
- top_pain_points: array of objects:
    - summary
    - severity (High / Medium / Low)
    - segments_most_affected (array of segment names)
- top_delighters: array of objects:
    - summary
    - why_users_love_this
- sample_quotes: array of objects:
    - id
    - segment
    - quote

Focus on synthesis, not repetition.

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        feedback_data = parse_json_response(raw)
        feedback_data = normalize_ids(feedback_data)
        feedback = CustomerFeedbackSynthesis(**feedback_data)
        state["outputs"]["CustomerFeedbackSynthesisAgent"] = feedback.dict()
    except Exception as e:
        state["errors"]["CustomerFeedbackSynthesisAgent"] = str(e)
    
    return state


def competitor_analysis_agent(state: GraphState) -> GraphState:
    """
    Analyze competitor landscape and identify gaps.
    
    Expected inputs:
    - competitors: List[Dict] - Competitor information with name and notes
    
    Output: CompetitorAnalysis
    """
    competitors = state["inputs"].get("competitors", [])
    
    if not competitors:
        state["errors"]["CompetitorAnalysisAgent"] = "Missing required input: competitors"
        return state
    
    competitors_json = json.dumps(competitors, indent=2)
    
    prompt = f"""
You are a Product Strategist.

You are given a JSON array of competitors:

{competitors_json}

Return a JSON object with:

- competitors: array of objects, each with:
    - name
    - target_segments   (array)
    - key_strengths     (array of bullets)
    - key_weaknesses    (array of bullets)
    - notable_features  (array of bullets)
    - pricing_position  (one of: "Cheaper", "Similar", "More expensive", "Unknown")
- market_gaps: array of short bullets describing underserved needs / gaps
- differentiation_opportunities: array of bullets suggesting where we could stand out

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        competitor_data = parse_json_response(raw)
        analysis = CompetitorAnalysis(**competitor_data)
        state["outputs"]["CompetitorAnalysisAgent"] = analysis.dict()
    except Exception as e:
        state["errors"]["CompetitorAnalysisAgent"] = str(e)
    
    return state


def industry_trends_synthesis_agent(state: GraphState) -> GraphState:
    """
    Synthesize industry trends into clusters and opportunities.
    
    Expected inputs:
    - trend_notes: List[str] - Raw trend observations and signals
    
    Output: TrendSynthesis
    """
    trend_notes = state["inputs"].get("trend_notes", [])
    
    if not trend_notes:
        state["errors"]["IndustryTrendsSynthesisAgent"] = "Missing required input: trend_notes"
        return state
    
    joined_trends = "\n\n".join(f"- {t}" for t in trend_notes)
    
    prompt = f"""
You are analyzing industry trends for a product team.

Trend signals (from articles, reports, and observations):
{joined_trends}

Return a JSON object with:

- trend_clusters: array of objects:
    - name
    - description
    - supporting_signals (array of brief paraphrases of the above notes)
- risks_if_ignored: array of bullets describing risks if we ignore these trends
- product_opportunities: array of objects:
    - idea
    - related_trend_cluster
    - potential_impact (High / Medium / Low)
    - time_horizon (Now / 1-2 years / 3-5 years)

Respond with VALID JSON ONLY.
"""
    
    try:
        raw = call_llm(prompt)
        trends_data = parse_json_response(raw)
        trends = TrendSynthesis(**trends_data)
        state["outputs"]["IndustryTrendsSynthesisAgent"] = trends.dict()
    except Exception as e:
        state["errors"]["IndustryTrendsSynthesisAgent"] = str(e)
    
    return state


def executive_insights_brief_agent(state: GraphState) -> GraphState:
    """
    Build an executive-ready insights brief combining feedback, competitor, and trend analyses.
    
    Expected inputs:
    - Uses outputs from previous agents:
      - CustomerFeedbackSynthesisAgent
      - CompetitorAnalysisAgent
      - IndustryTrendsSynthesisAgent
    
    Output: str (Markdown report)
    """
    feedback_summary = state["outputs"].get("CustomerFeedbackSynthesisAgent")
    competitor_summary = state["outputs"].get("CompetitorAnalysisAgent")
    trend_summary = state["outputs"].get("IndustryTrendsSynthesisAgent")
    
    if not feedback_summary or not competitor_summary or not trend_summary:
        state["errors"]["ExecutiveInsightsBriefAgent"] = "Missing required outputs from previous agents"
        return state
    
    payload = {
        "feedback_summary": feedback_summary,
        "competitor_summary": competitor_summary,
        "trend_summary": trend_summary,
    }
    payload_json = json.dumps(payload, indent=2)
    
    prompt = f"""
You are a Head of Product writing a concise insights brief.

You are given structured JSON with:
- feedback_summary
- competitor_summary
- trend_summary

JSON:
{payload_json}

Write a Markdown report with sections:

1) Executive Summary
   - 3–5 bullets on what matters most right now.

2) Key Customer Insights
   - 3–5 bullets referencing the main themes & pain points.

3) Competitive Landscape
   - 3–5 bullets comparing us vs others.
   - Highlight any clear gaps or over-served areas.

4) Industry Trends & Implications
   - 3–5 bullets on trends.
   - For each, note "So what for our product?".

5) Recommended Product Bets
   - 3–7 bullets, each describing:
     - the idea / bet
     - who it helps
     - which metric(s) it aims to move

Keep it crisp and product-focused.
"""
    
    try:
        brief_md = call_llm(prompt)
        state["outputs"]["ExecutiveInsightsBriefAgent"] = brief_md
    except Exception as e:
        state["errors"]["ExecutiveInsightsBriefAgent"] = str(e)
    
    return state
