"""
LangGraph workflow definitions for PrisM.
"""
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from app.state import GraphState
from app.agents.strategy import (
    brainstorming_agent,
    quick_market_sizing_agent,
    scenario_planning_agent,
    alignment_agent,
)
from app.agents.research import (
    customer_feedback_synthesis_agent,
    competitor_analysis_agent,
    industry_trends_synthesis_agent,
    executive_insights_brief_agent,
)
from app.agents.requirements import (
    ticket_to_story_agent,
    story_refinement_agent,
    backlog_prioritization_agent,
    jira_story_creation_agent,
)
from app.agents.prototyping import (
    wireframe_spec_generator_agent,
    html_mockup_generator_agent,
    test_case_generator_agent,
    design_iteration_agent,
)
from app.agents.gtm import (
    persona_development_agent,
    gtm_strategy_agent,
    release_notes_agent,
    stakeholder_communication_agent,
)
from app.agents.automation import (
    backlog_grooming_agent,
    sprint_planning_agent,
    cross_team_alignment_agent,
    meeting_copilot_agent,
    okr_backlog_alignment_agent,
    metrics_reporting_agent,
)


def create_strategy_workflow() -> StateGraph:
    """
    Create Product Strategy & Ideation workflow.
    Chains: Brainstorming → Market Sizing → Scenario Planning → Alignment
    """
    workflow = StateGraph(GraphState)
    
    workflow.add_node("BrainstormingAgent", brainstorming_agent)
    workflow.add_node("QuickMarketSizingAgent", quick_market_sizing_agent)
    workflow.add_node("ScenarioPlanningAgent", scenario_planning_agent)
    workflow.add_node("AlignmentAgent", alignment_agent)
    
    workflow.set_entry_point("BrainstormingAgent")
    workflow.add_edge("BrainstormingAgent", "QuickMarketSizingAgent")
    workflow.add_edge("QuickMarketSizingAgent", "ScenarioPlanningAgent")
    workflow.add_edge("ScenarioPlanningAgent", "AlignmentAgent")
    workflow.add_edge("AlignmentAgent", END)
    
    return workflow.compile()


def create_research_workflow() -> StateGraph:
    """
    Create Customer & Market Research workflow.
    Chains: Customer Feedback → Competitor Analysis → Trends → Executive Brief
    """
    workflow = StateGraph(GraphState)
    
    workflow.add_node("CustomerFeedbackSynthesisAgent", customer_feedback_synthesis_agent)
    workflow.add_node("CompetitorAnalysisAgent", competitor_analysis_agent)
    workflow.add_node("IndustryTrendsSynthesisAgent", industry_trends_synthesis_agent)
    workflow.add_node("ExecutiveInsightsBriefAgent", executive_insights_brief_agent)
    
    workflow.set_entry_point("CustomerFeedbackSynthesisAgent")
    workflow.add_edge("CustomerFeedbackSynthesisAgent", "CompetitorAnalysisAgent")
    workflow.add_edge("CompetitorAnalysisAgent", "IndustryTrendsSynthesisAgent")
    workflow.add_edge("IndustryTrendsSynthesisAgent", "ExecutiveInsightsBriefAgent")
    workflow.add_edge("ExecutiveInsightsBriefAgent", END)
    
    return workflow.compile()


def create_requirements_workflow() -> StateGraph:
    """
    Create Requirements & Development workflow.
    Chains: Ticket to Story → Story Refinement → Backlog Prioritization → Jira Creation
    """
    workflow = StateGraph(GraphState)
    
    workflow.add_node("TicketToStoryAgent", ticket_to_story_agent)
    workflow.add_node("StoryRefinementAgent", story_refinement_agent)
    workflow.add_node("BacklogPrioritizationAgent", backlog_prioritization_agent)
    workflow.add_node("JiraStoryCreationAgent", jira_story_creation_agent)
    
    workflow.set_entry_point("TicketToStoryAgent")
    workflow.add_edge("TicketToStoryAgent", "BacklogPrioritizationAgent")
    workflow.add_edge("BacklogPrioritizationAgent", "JiraStoryCreationAgent")
    workflow.add_edge("JiraStoryCreationAgent", END)
    
    return workflow.compile()


def create_prototyping_workflow() -> StateGraph:
    """
    Create Prototyping & Testing workflow.
    Chains: Wireframe Spec → HTML Mockup → Test Cases → Design Iteration
    """
    workflow = StateGraph(GraphState)
    
    workflow.add_node("WireframeSpecGeneratorAgent", wireframe_spec_generator_agent)
    workflow.add_node("HTMLMockupGeneratorAgent", html_mockup_generator_agent)
    workflow.add_node("TestCaseGeneratorAgent", test_case_generator_agent)
    workflow.add_node("DesignIterationAgent", design_iteration_agent)
    
    workflow.set_entry_point("WireframeSpecGeneratorAgent")
    workflow.add_edge("WireframeSpecGeneratorAgent", "HTMLMockupGeneratorAgent")
    workflow.add_edge("HTMLMockupGeneratorAgent", "TestCaseGeneratorAgent")
    workflow.add_edge("TestCaseGeneratorAgent", END)
    
    return workflow.compile()


def create_gtm_workflow() -> StateGraph:
    """
    Create GTM Execution workflow.
    Chains: Persona Development → GTM Strategy → Release Notes → Stakeholder Communication
    """
    workflow = StateGraph(GraphState)
    
    workflow.add_node("PersonaDevelopmentAgent", persona_development_agent)
    workflow.add_node("GTMStrategyAgent", gtm_strategy_agent)
    workflow.add_node("ReleaseNotesAgent", release_notes_agent)
    workflow.add_node("StakeholderCommunicationAgent", stakeholder_communication_agent)
    
    workflow.set_entry_point("PersonaDevelopmentAgent")
    workflow.add_edge("PersonaDevelopmentAgent", "GTMStrategyAgent")
    workflow.add_edge("GTMStrategyAgent", "ReleaseNotesAgent")
    workflow.add_edge("ReleaseNotesAgent", "StakeholderCommunicationAgent")
    workflow.add_edge("StakeholderCommunicationAgent", END)
    
    return workflow.compile()


def create_backlog_grooming_workflow() -> StateGraph:
    """Create Backlog Grooming automation workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("BacklogGroomingAgent", backlog_grooming_agent)
    
    workflow.set_entry_point("BacklogGroomingAgent")
    workflow.add_edge("BacklogGroomingAgent", END)
    
    return workflow.compile()


def create_sprint_planning_workflow() -> StateGraph:
    """Create Sprint Planning automation workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("SprintPlanningAgent", sprint_planning_agent)
    
    workflow.set_entry_point("SprintPlanningAgent")
    workflow.add_edge("SprintPlanningAgent", END)
    
    return workflow.compile()


def create_cross_team_alignment_workflow() -> StateGraph:
    """Create Cross-Team Alignment workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("CrossTeamAlignmentAgent", cross_team_alignment_agent)
    
    workflow.set_entry_point("CrossTeamAlignmentAgent")
    workflow.add_edge("CrossTeamAlignmentAgent", END)
    
    return workflow.compile()


def create_meeting_copilot_workflow() -> StateGraph:
    """Create Meeting Copilot workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("MeetingCopilotAgent", meeting_copilot_agent)
    
    workflow.set_entry_point("MeetingCopilotAgent")
    workflow.add_edge("MeetingCopilotAgent", END)
    
    return workflow.compile()


def create_okr_alignment_workflow() -> StateGraph:
    """Create OKR-Backlog Alignment workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("OKRBacklogAlignmentAgent", okr_backlog_alignment_agent)
    
    workflow.set_entry_point("OKRBacklogAlignmentAgent")
    workflow.add_edge("OKRBacklogAlignmentAgent", END)
    
    return workflow.compile()


def create_metrics_reporting_workflow() -> StateGraph:
    """Create Metrics Reporting workflow."""
    workflow = StateGraph(GraphState)
    
    workflow.add_node("MetricsReportingAgent", metrics_reporting_agent)
    
    workflow.set_entry_point("MetricsReportingAgent")
    workflow.add_edge("MetricsReportingAgent", END)
    
    return workflow.compile()


# Workflow registry
WORKFLOWS = {
    "ProductStrategy": create_strategy_workflow,
    "MarketResearch": create_research_workflow,
    "Requirements": create_requirements_workflow,
    "Prototyping": create_prototyping_workflow,
    "GTM": create_gtm_workflow,
    "BacklogGrooming": create_backlog_grooming_workflow,
    "SprintPlanning": create_sprint_planning_workflow,
    "CrossTeamAlignment": create_cross_team_alignment_workflow,
    "MeetingCopilot": create_meeting_copilot_workflow,
    "OKRAlignment": create_okr_alignment_workflow,
    "MetricsReporting": create_metrics_reporting_workflow,
}


def get_workflow(name: str):
    """Get a compiled workflow by name."""
    if name not in WORKFLOWS:
        raise ValueError(f"Unknown workflow: {name}. Available: {list(WORKFLOWS.keys())}")
    return WORKFLOWS[name]()
