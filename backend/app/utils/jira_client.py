"""
Self-contained Jira client module for PrisM backend.
Rewritten from given_files/query_jira.py and given_files/create_story.py.
"""
import os
import json
from typing import List, Dict, Tuple, Optional
import requests
from requests.auth import HTTPBasicAuth
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class JiraClient:
    """Client for interacting with Jira API."""
    
    def __init__(self):
        self.base_url = os.getenv("JIRA_BASE_URL", "https://utd-hackathon-pnc.atlassian.net")
        self.email = os.environ.get("JIRA_EMAIL", "")
        self.api_token = os.environ.get("JIRA_API_TOKEN", "")
        
        if not self.email or not self.api_token:
            raise ValueError("JIRA_EMAIL and JIRA_API_TOKEN environment variables must be set")
        
        self.auth = HTTPBasicAuth(self.email, self.api_token)
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
    
    def get_projects(self, max_results: int = 50) -> List[Dict]:
        """Fetch all Jira projects accessible to the authenticated user."""
        projects = []
        start_at = 0
        
        while True:
            params = {
                "maxResults": max_results,
                "startAt": start_at,
            }
            
            resp = requests.get(
                f"{self.base_url}/rest/api/3/project/search",
                headers=self.headers,
                auth=self.auth,
                params=params,
                verify=False,
            )
            resp.raise_for_status()
            data = resp.json()
            
            projects.extend(data.get("values", []))
            
            if data.get("isLast", True):
                break
            
            start_at = data["startAt"] + data["maxResults"]
        
        return projects
    
    def get_stories_for_project(self, project_key: str, page_size: int = 100) -> List[Dict]:
        """
        Fetch all stories for a specific project.
        Uses the enhanced search endpoint with explicit field requests.
        """
        issues = []
        next_page_token = None
        
        jql = f'project = "{project_key}" AND issuetype = Story'
        
        while True:
            params = {
                "jql": jql,
                "maxResults": page_size,
                "fields": "id,key,summary",
            }
            if next_page_token:
                params["nextPageToken"] = next_page_token
            
            resp = requests.get(
                f"{self.base_url}/rest/api/3/search/jql",
                headers=self.headers,
                auth=self.auth,
                params=params,
                verify=False,
            )
            resp.raise_for_status()
            data = resp.json()
            
            page_issues = data.get("issues", [])
            issues.extend(page_issues)
            
            if data.get("isLast", True):
                break
            
            next_page_token = data.get("nextPageToken")
            if not next_page_token:
                break
        
        return issues
    
    def get_all_stories(self, page_size: int = 100, project_keys: Optional[List[str]] = None) -> List[Dict]:
        """
        Fetch all stories across projects with normalized structure.
        Returns list of dicts with projectKey, key, and summary.
        """
        all_stories = []
        
        if project_keys is None:
            projects = self.get_projects()
            project_keys = [p["key"] for p in projects]
        
        for pk in project_keys:
            try:
                issues = self.get_stories_for_project(pk, page_size=page_size)
                for issue in issues:
                    if isinstance(issue, dict):
                        key = issue.get("key", issue.get("id"))
                        summary = issue.get("fields", {}).get("summary", "")
                        all_stories.append({
                            "projectKey": pk,
                            "key": key,
                            "summary": summary
                        })
                    else:
                        all_stories.append({
                            "projectKey": pk,
                            "key": str(issue),
                            "summary": ""
                        })
            except Exception:
                # Skip projects with errors (permissions, etc.)
                continue
        
        return all_stories
    
    def build_story_description(
        self,
        change_summary: str,
        scope: Optional[str] = None,
        deliverables: Optional[List[str]] = None
    ) -> str:
        """
        Build a detailed, human-readable description for Jira issues.
        Includes standard sections for clarity and completeness.
        """
        deliverables = deliverables or [
            "Updated frontend screens (responsive)",
            "Backend API changes and contract updates",
            "Automated test coverage (unit + integration)",
            "Documentation and deployment runbook",
        ]
        scope = scope or (
            "Frontend: UI/UX change for feature X\n"
            "Backend: API endpoints and DB migrations required to support feature X"
        )
        
        description_lines = [
            f"*Overview*\n{change_summary}\n",
            f"*Scope*\n{scope}\n",
            "*Deliverables*\n" + "\n".join(f"- {d}" for d in deliverables) + "\n",
            "*Expectations*\n"
            "- Feature works on supported browsers and screen sizes.\n"
            "- Backwards compatibility: existing flows are not broken.\n"
            "- Performance should not regress beyond acceptable thresholds.\n",
            "*Acceptance Criteria*\n"
            "1. Feature toggle/control enables/disables the new behavior.\n"
            "2. End-to-end happy path completes without errors.\n"
            "3. Edge cases are handled and validated (invalid input, auth failure, etc.).\n",
            "*Required Testing*\n"
            "Manual:\n"
            "- Test steps: (1) Log in as a valid user; (2) Navigate to the affected area; "
            "(3) Exercise new flows; (4) Verify UI and API responses.\n"
            "Automated:\n"
            "- Unit tests for new functions and edge cases.\n"
            "- Integration tests validating API contract and DB interactions.\n"
            "- End-to-end tests for critical user journeys.\n"
            "Test Data:\n"
            "- Provide sample accounts with roles A/B, and sample dataset with boundary values.\n",
            "*Non-functional Requirements*\n"
            "- Performance: page load <= 2s for 90th percentile under normal test load.\n"
            "- Security: input validation; no sensitive data leakage.\n",
            "*Rollout & Backout Plan*\n"
            "- Deploy behind a feature flag; incrementally enable for a subset of users.\n"
            "- Backout: toggle feature flag off and run DB rollback script if necessary.\n",
            "*Dependencies*\n"
            "- Downstream service Y must be deployed simultaneously.\n",
            "*Notes*\n"
            "- Add migration steps and any data migration scripts to the PR.\n",
        ]
        
        return "\n".join(description_lines)
    
    def _text_to_adf_nodes(self, text: str) -> List[Dict]:
        """
        Convert plain text to Atlassian Document Format (ADF) nodes.
        - Splits by blank lines into blocks.
        - Creates bulletList for lines starting with "- "
        - Creates paragraphs for other content.
        """
        content = []
        blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
        
        for block in blocks:
            lines = [l.rstrip() for l in block.splitlines() if l.strip()]
            
            if lines and all(l.startswith("- ") for l in lines):
                # Bullet list
                list_items = []
                for l in lines:
                    item_text = l[2:].strip()
                    list_items.append({
                        "type": "listItem",
                        "content": [
                            {"type": "paragraph", "content": [{"type": "text", "text": item_text}]}
                        ]
                    })
                content.append({
                    "type": "bulletList",
                    "content": list_items
                })
            else:
                # Paragraph(s) - join lines with spaces
                paragraph_text = " ".join(lines)
                content.append({
                    "type": "paragraph",
                    "content": [{"type": "text", "text": paragraph_text}]
                })
        
        return content
    
    def _build_description_adf(self, plain_text: str) -> Dict:
        """Wrap plain text in ADF document structure."""
        return {
            "type": "doc",
            "version": 1,
            "content": self._text_to_adf_nodes(plain_text)
        }
    
    def create_story(
        self,
        project_key: str,
        summary: str,
        change_summary: str,
        scope: Optional[str] = None,
        deliverables: Optional[List[str]] = None,
        issuetype: str = "Story"
    ) -> Tuple[str, str]:
        """
        Create a Jira story and return the issue key and URL.
        Description is formatted in ADF.
        """
        description_plain = self.build_story_description(change_summary, scope, deliverables)
        description_adf = self._build_description_adf(description_plain)
        
        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": description_adf,
                "issuetype": {"name": issuetype},
            }
        }
        
        resp = requests.post(
            f"{self.base_url}/rest/api/3/issue",
            headers=self.headers,
            auth=self.auth,
            data=json.dumps(payload),
            verify=False,
        )
        
        try:
            resp.raise_for_status()
        except requests.HTTPError as e:
            raise RuntimeError(f"Failed to create issue: {resp.status_code} - {resp.text}") from e
        
        data = resp.json()
        issue_key = data.get("key")
        issue_url = f"{self.base_url}/browse/{issue_key}" if issue_key else None
        return issue_key, issue_url
    
    def safe_create_story(
        self,
        project_key: str,
        summary: str,
        change_summary: str,
        scope: Optional[str] = None,
        deliverables: Optional[List[str]] = None,
        issuetype: str = "Story"
    ) -> Tuple[bool, Dict]:
        """
        Safe wrapper for create_story that returns (success, payload).
        On success: (True, {"key": issue_key, "url": issue_url})
        On failure: (False, {"error": error_message})
        """
        try:
            key, url = self.create_story(project_key, summary, change_summary, scope, deliverables, issuetype)
            return True, {"key": key, "url": url}
        except Exception as e:
            return False, {"error": str(e)}
