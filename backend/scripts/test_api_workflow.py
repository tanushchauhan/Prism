#!/usr/bin/env python3
"""
Test script for PrisM API workflow endpoints.

This script tests the complete workflow lifecycle:
1. Get available workflows
2. Start a workflow
3. Poll status until complete
4. Retrieve agent outputs
5. Save results to JSON files
"""

import sys
import time
import json
import os
import requests
from typing import Dict, Any, List
from datetime import datetime


# Configuration
BASE_URL = "http://localhost:8000"
POLL_INTERVAL = 2  # seconds
MAX_POLL_TIME = 9999999  # seconds - increased to 2 minutes for complex workflows
RESULTS_DIR = "test_results"  # Directory to save workflow results


class Colors:
    """ANSI color codes for pretty output."""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def print_section(title: str):
    """Print a section header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{title}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}\n")


def print_success(message: str):
    """Print success message."""
    print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")


def print_error(message: str):
    """Print error message."""
    print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")


def print_info(message: str):
    """Print info message."""
    print(f"{Colors.OKCYAN}ℹ {message}{Colors.ENDC}")


def print_warning(message: str):
    """Print warning message."""
    print(f"{Colors.WARNING}⚠ {message}{Colors.ENDC}")


def save_results_to_file(workflow_name: str, job_id: str, results: Dict[str, Any]):
    """Save workflow results to a JSON file."""
    # Create results directory if it doesn't exist
    os.makedirs(RESULTS_DIR, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{workflow_name}_{timestamp}_{job_id[:8]}.json"
    filepath = os.path.join(RESULTS_DIR, filename)
    
    # Save to file
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=2)
    
    print_success(f"Results saved to: {filepath}")
    return filepath


def prompt_user(message: str) -> bool:
    """Prompt user for yes/no input."""
    while True:
        response = input(f"{Colors.OKCYAN}{message} (y/n): {Colors.ENDC}").strip().lower()
        if response in ['y', 'yes']:
            return True
        elif response in ['n', 'no']:
            return False
        else:
            print_warning("Please enter 'y' or 'n'")



def test_health_check() -> bool:
    """Test if the API is accessible."""
    print_section("Health Check")
    
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"API is running: {data.get('message', 'OK')}")
            print_info(f"Version: {data.get('version', 'unknown')}")
            return True
        else:
            print_error(f"Health check failed: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API. Is the server running?")
        print_info(f"Expected URL: {BASE_URL}")
        print_info("Start server with: cd app && python -m uvicorn main:app --reload")
        return False
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False


def test_get_available_workflows() -> List[Dict[str, Any]]:
    """Test getting available workflows."""
    print_section("Available Workflows")
    
    try:
        response = requests.get(f"{BASE_URL}/v1/workflows/available", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            workflows = data.get('workflows', [])
            
            print_success(f"Found {len(workflows)} available workflows:")
            for wf in workflows:
                print(f"  • {Colors.BOLD}{wf['name']}{Colors.ENDC}")
                print(f"    {wf['description']}")
            
            return workflows
        else:
            print_error(f"Failed to get workflows: HTTP {response.status_code}")
            return []
            
    except Exception as e:
        print_error(f"Error getting workflows: {e}")
        return []


def test_run_workflow(workflow_name: str, inputs: Dict[str, Any]) -> str:
    """
    Test running a workflow.
    
    Returns:
        job_id if successful, None otherwise
    """
    print_section(f"Starting Workflow: {workflow_name}")
    
    payload = {
        "workflow_name": workflow_name,
        "inputs": inputs
    }
    
    print_info(f"Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/v1/workflows/run",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            job_id = data.get('job_id')
            print_success(f"Workflow started successfully!")
            print_info(f"Job ID: {Colors.BOLD}{job_id}{Colors.ENDC}")
            print_info(f"Status: {data.get('status')}")
            return job_id
        else:
            print_error(f"Failed to start workflow: HTTP {response.status_code}")
            print_error(f"Response: {response.text}")
            return None
            
    except Exception as e:
        print_error(f"Error starting workflow: {e}")
        return None


def test_poll_workflow_status(job_id: str) -> Dict[str, Any]:
    """
    Poll workflow status until completion or timeout.
    
    Returns:
        Final status data
    """
    print_section(f"Polling Workflow Status: {job_id}")
    
    start_time = time.time()
    
    while True:
        try:
            response = requests.get(
                f"{BASE_URL}/v1/workflows/status/{job_id}",
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status')
                current_step = data.get('current_step', 'unknown')
                
                elapsed = time.time() - start_time
                
                if status == 'running':
                    print_info(f"Status: {status} | Step: {current_step} | Elapsed: {elapsed:.1f}s")
                elif status == 'complete':
                    print_success(f"Workflow completed in {elapsed:.1f}s!")
                    return data
                elif status == 'failed':
                    print_error(f"Workflow failed after {elapsed:.1f}s")
                    error = data.get('error', 'Unknown error')
                    print_error(f"Error: {error}")
                    return data
                
                # Check timeout
                if elapsed > MAX_POLL_TIME:
                    print_warning(f"Polling timeout after {MAX_POLL_TIME}s")
                    print_info("Workflow may still be running. Check status manually.")
                    return data
                
                # Wait before next poll
                time.sleep(POLL_INTERVAL)
            else:
                print_error(f"Status check failed: HTTP {response.status_code}")
                return None
                
        except Exception as e:
            print_error(f"Error polling status: {e}")
            return None


def test_get_agent_results(job_id: str, agent_names: list) -> bool:
    """Test retrieving individual agent results."""
    print_section(f"Retrieving Agent Results: {job_id}")
    
    success = True
    
    for agent_name in agent_names:
        try:
            response = requests.get(
                f"{BASE_URL}/v1/workflows/results/{job_id}/agent/{agent_name}",
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                print_success(f"Agent '{agent_name}' result retrieved")
                
                # Show a preview of the result
                result_str = json.dumps(data, indent=2)
                if len(result_str) > 500:
                    preview = result_str[:500] + "\n    ... (truncated)"
                else:
                    preview = result_str
                    
                print(f"{Colors.OKCYAN}{preview}{Colors.ENDC}\n")
            else:
                print_error(f"Failed to get '{agent_name}' result: HTTP {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Error getting '{agent_name}' result: {e}")
            success = False
    
    return success


def get_workflow_test_inputs(workflow_name: str) -> Dict[str, Any]:
    """Get test inputs for different workflow types."""
    
    workflow_inputs = {
        "ProductStrategy": {
            "problem_brief": "Remote teams struggle with task coordination across time zones and lack visibility into team progress",
            "n_ideas": 3,
            "market_context": "Small to medium businesses (10-200 employees) with distributed teams. Market size: 15M SMBs globally, 60% have remote workers.",
            "product_description": "AI-powered task management app with intelligent scheduling, real-time collaboration, and Slack integration",
            "uncertainties": "User adoption rate, willingness to switch from existing tools, integration complexity with Slack API",
            "customer_needs": "Better visibility into team tasks, async communication tools, automated status updates, integration with existing workflows",
            "business_goals": "Achieve 10k users in 6 months, 20% MoM growth, $50k MRR by end of year",
            "ideas": "Smart task prioritization, AI meeting scheduler, automated standup summaries"
        },
        "MarketResearch": {
            "feedback_items": [
                {"id": "1", "source": "Survey", "segment": "SMB", "feedback": "Love the interface but need better reporting"},
                {"id": "2", "source": "Interview", "segment": "Enterprise", "feedback": "Integration with Slack is essential"}
            ],
            "competitors": [
                {"name": "Asana", "notes": "Strong in project management, weak in AI features"},
                {"name": "Monday.com", "notes": "Great UI, expensive for small teams"}
            ],
            "trend_notes": [
                "AI adoption in project management growing 50% YoY",
                "Remote work here to stay - 60% of companies now hybrid",
                "Teams want deeper integrations with communication tools",
                "Async-first collaboration becoming standard practice"
            ]
        },
        "Requirements": {
            "raw_tickets": [
                {"id": "T-1", "title": "Add dark mode", "body": "Users want dark mode for late night work"},
                {"id": "T-2", "title": "Slack integration", "body": "Connect tasks to Slack channels"}
            ],
            "backlog_items": [
                {"id": "T-1", "title": "Add dark mode", "description": "Implement dark theme for better UX at night"},
                {"id": "T-2", "title": "Slack integration", "description": "Two-way sync between tasks and Slack channels"}
            ],
            "project_key": "PRISM"
        },
        "Prototyping": {
            "page_goal": "User dashboard showing task overview and team activity",
            "key_elements": ["Task list", "Team status", "Quick actions", "Notifications"],
            "constraints": "Mobile-friendly, accessible",
            "user_story": "As a product manager, I want to see my team's tasks organized by priority so I can focus on what matters most",
            "acceptance_criteria": [
                "Given I am logged in as a PM",
                "When I view the dashboard",
                "Then I should see tasks sorted by priority (High, Medium, Low)",
                "And I should see task assignees and due dates",
                "And I should be able to filter by team member"
            ]
        },
        "GTM": {
            "product_context": "AI-powered task management for remote teams",
            "segments": ["Small businesses", "Startups", "Remote-first companies"],
            "research_snippets": [
                "Teams struggle with async communication",
                "Existing tools too complex or too simple"
            ],
            "product_brief": "AI-powered task management app that intelligently schedules work across time zones and integrates with Slack",
            "launch_goal": "Acquire 1000 beta users in first month with 60% activation rate",
            "features": [
                {"name": "AI prioritization", "description": "Automatically prioritize tasks based on deadlines and dependencies"},
                {"name": "Slack sync", "description": "Real-time two-way sync with Slack channels"}
            ],
            "version": "v1.0.0",
            "launch_status": "Beta launched to 100 users, gathering feedback, 70% activation rate achieved"
        },
        "BacklogGrooming": {
            "raw_tickets": [
                {"id": "T-1", "source": "User feedback", "title": "Dark mode", "body": "Need dark theme"},
                {"id": "T-2", "source": "Support", "title": "Slack sync issues", "body": "Tasks not syncing"}
            ]
        },
        "SprintPlanning": {
            "selected_items": [
                {"id": "US-1", "title": "Dark mode", "story_points": 5},
                {"id": "US-2", "title": "Slack integration", "story_points": 8}
            ],
            "team_velocity": 20
        },
        "CrossTeamAlignment": {
            "team_updates": [
                {"team": "Engineering", "update": "Backend API 90% complete, frontend in progress"},
                {"team": "Design", "update": "Wireframes done, working on high-fidelity mocks"}
            ]
        },
        "MeetingCopilot": {
            "meeting_notes": "Discussed sprint planning. Decided to prioritize dark mode. Action: John to create designs by Friday. Question: Do we need mobile app?"
        },
        "OKRAlignment": {
            "okrs": [
                {"id": "OKR-1", "description": "Reach 10k users by Q2"},
                {"id": "OKR-2", "description": "Improve retention to 50%"}
            ],
            "backlog_items": [
                {"id": "B-1", "title": "Onboarding flow", "description": "Streamline new user onboarding"},
                {"id": "B-2", "title": "Referral program", "description": "Incentivize user referrals"},
                {"id": "B-3", "title": "Email notifications", "description": "Keep users engaged"}
            ]
        },
        "MetricsReporting": {
            "metrics_data": {
                "users": 5000,
                "activation_rate": 0.65,
                "retention_30d": 0.45,
                "mrr": 25000,
                "churn_rate": 0.15
            },
            "time_period": "Last 30 days"
        }
    }
    
    return workflow_inputs.get(workflow_name, {})


def test_single_workflow(workflow_name: str) -> bool:
    """Test a single workflow end-to-end."""
    print_section(f"Testing Workflow: {workflow_name}")
    
    # Get test inputs for this workflow
    workflow_inputs = get_workflow_test_inputs(workflow_name)
    
    if not workflow_inputs:
        print_warning(f"No test inputs defined for workflow: {workflow_name}")
        print_info("Skipping this workflow...")
        return False
    
    # Start the workflow
    job_id = test_run_workflow(workflow_name, workflow_inputs)
    
    if not job_id:
        print_error(f"Failed to start workflow: {workflow_name}")
        return False
    
    # Poll until complete
    final_status = test_poll_workflow_status(job_id)
    
    if not final_status:
        print_error("Failed to get final status")
        return False
    
    # Check completion status
    status = final_status.get('status')
    if status != 'complete':
        print_warning(f"Workflow did not complete successfully. Status: {status}")
        if status == 'failed':
            print_error(f"Error: {final_status.get('error')}")
        return False
    
    # Display final results
    print_section("Workflow Results")
    outputs = final_status.get('outputs', {})
    
    if outputs:
        print_success(f"Workflow produced {len(outputs)} outputs:")
        for agent_name, result in outputs.items():
            print(f"\n{Colors.BOLD}{Colors.OKCYAN}Agent: {agent_name}{Colors.ENDC}")
            result_str = json.dumps(result, indent=2)
            if len(result_str) > 1000:
                # Show preview for large results
                preview = result_str[:1000] + "\n... (truncated, see saved file for full output)"
                print(f"{Colors.OKCYAN}{preview}{Colors.ENDC}")
            else:
                print(f"{Colors.OKCYAN}{result_str}{Colors.ENDC}")
    else:
        print_warning("No outputs produced by workflow")
    
    # Save results to file
    results = {
        "workflow_name": workflow_name,
        "job_id": job_id,
        "status": status,
        "outputs": outputs,
        "timestamp": datetime.now().isoformat()
    }
    
    filepath = save_results_to_file(workflow_name, job_id, results)
    print_info(f"Full results saved to: {filepath}")
    
    return True


def run_complete_workflow_test():
    """Run a complete end-to-end workflow test."""
    print(f"\n{Colors.BOLD}{Colors.HEADER}")
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║          PrisM API Workflow Integration Test                    ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}\n")
    
    # Test 1: Health check
    if not test_health_check():
        print_error("\n❌ Health check failed. Exiting.")
        return False
    
    # Test 2: Get available workflows
    workflows = test_get_available_workflows()
    
    if not workflows:
        print_error("\n❌ Failed to get workflows. Exiting.")
        return False
    
    # Test each workflow with user prompt
    tested_workflows = []
    successful_tests = []
    failed_tests = []
    skipped_tests = []
    
    for i, workflow in enumerate(workflows):
        workflow_name = workflow['name']
        
        print(f"\n{Colors.BOLD}{Colors.HEADER}{'─' * 70}{Colors.ENDC}")
        print(f"{Colors.BOLD}Workflow {i+1}/{len(workflows)}: {workflow_name}{Colors.ENDC}")
        print(f"{Colors.OKCYAN}{workflow['description']}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.HEADER}{'─' * 70}{Colors.ENDC}\n")
        
        # Prompt user
        if not prompt_user(f"Test workflow '{workflow_name}'?"):
            print_info(f"Skipping {workflow_name}\n")
            skipped_tests.append(workflow_name)
            continue
        
        # Test the workflow
        success = test_single_workflow(workflow_name)
        tested_workflows.append(workflow_name)
        
        if success:
            successful_tests.append(workflow_name)
            print_success(f"\n✓ {workflow_name} test completed successfully!\n")
        else:
            failed_tests.append(workflow_name)
            print_error(f"\n✗ {workflow_name} test failed!\n")
        
        # Ask if user wants to continue (except for last workflow)
        if i < len(workflows) - 1:
            if not prompt_user("Continue testing next workflow?"):
                print_info("\nStopping tests at user request.")
                break
    
    # Final summary
    print_section("Test Summary")
    print_info(f"Total workflows available: {len(workflows)}")
    print_info(f"Workflows tested: {len(tested_workflows)}")
    print_success(f"Successful: {len(successful_tests)}")
    print_error(f"Failed: {len(failed_tests)}")
    print_warning(f"Skipped: {len(skipped_tests)}")
    
    if successful_tests:
        print(f"\n{Colors.OKGREEN}✓ Successful tests:{Colors.ENDC}")
        for name in successful_tests:
            print(f"  • {name}")
    
    if failed_tests:
        print(f"\n{Colors.FAIL}✗ Failed tests:{Colors.ENDC}")
        for name in failed_tests:
            print(f"  • {name}")
    
    if skipped_tests:
        print(f"\n{Colors.WARNING}⊘ Skipped tests:{Colors.ENDC}")
        for name in skipped_tests:
            print(f"  • {name}")
    
    print_info(f"\nResults saved in: {RESULTS_DIR}/")
    
    return len(failed_tests) == 0


if __name__ == "__main__":
    print(f"{Colors.OKCYAN}Starting PrisM API Workflow Test...{Colors.ENDC}\n")
    
    try:
        success = run_complete_workflow_test()
        
        if success:
            print(f"\n{Colors.OKGREEN}{Colors.BOLD}🎉 All tests passed!{Colors.ENDC}\n")
            sys.exit(0)
        else:
            print(f"\n{Colors.WARNING}{Colors.BOLD}⚠️  Some tests failed or incomplete{Colors.ENDC}\n")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}Test interrupted by user{Colors.ENDC}\n")
        sys.exit(130)
    except Exception as e:
        print(f"\n{Colors.FAIL}Unexpected error: {e}{Colors.ENDC}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
