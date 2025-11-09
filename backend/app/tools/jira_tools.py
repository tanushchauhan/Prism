"""
LangChain tools for Jira integration.
"""
from typing import Optional, List, Dict, Any
from langchain.tools import tool
from app.utils.jira_client import JiraClient


@tool
def get_all_jira_stories(project_keys: Optional[List[str]] = None) -> List[Dict[str, str]]:
    """
    Fetch all Jira stories from specified projects or all accessible projects.
    
    Args:
        project_keys: Optional list of project keys. If None, fetches from all projects.
    
    Returns:
        List of story dictionaries with projectKey, key, and summary.
    """
    client = JiraClient()
    return client.get_all_stories(project_keys=project_keys)


@tool
def create_jira_story(
    project_key: str,
    summary: str,
    change_summary: str,
    scope: Optional[str] = None,
    deliverables: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Create a new Jira story.
    
    Args:
        project_key: Jira project key (e.g., "PROJ")
        summary: Brief summary of the story
        change_summary: Detailed description of the change
        scope: Optional scope description
        deliverables: Optional list of deliverables
    
    Returns:
        Dictionary with success status and either story details or error.
    """
    client = JiraClient()
    success, result = client.safe_create_story(
        project_key=project_key,
        summary=summary,
        change_summary=change_summary,
        scope=scope,
        deliverables=deliverables,
    )
    
    return {
        "success": success,
        **result
    }


@tool
def get_jira_projects() -> List[Dict[str, Any]]:
    """
    Get all accessible Jira projects.
    
    Returns:
        List of project dictionaries.
    """
    client = JiraClient()
    return client.get_projects()
