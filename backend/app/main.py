"""
PrisM Backend - FastAPI Application
Main entry point with API routes and job management.
"""
import os
import uuid
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from dotenv import load_dotenv

# Load environment variables from .env file in root directory
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

from app.schemas import (
    RunWorkflowRequest,
    JobResponse,
    WorkflowStatusResponse,
    AvailableWorkflowsResponse,
    WorkflowInfo,
    AgentGraphResponse,
    AgentQueryRequest,
    AgentQueryResponse,
)
from app.workflows import get_workflow, WORKFLOWS
from app.state import GraphState
from app.utils.agent_catalog import get_agent_graph, run_agent_query


# ============================================================================
# FastAPI App Setup
# ============================================================================

app = FastAPI(
    title="PrisM Backend API",
    description="AI-powered Product Management workflow engine using Google Gemini",
    version="1.0.0",
)

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# In-Memory Job Store
# ============================================================================

class JobStore:
    """In-memory store for workflow execution jobs."""
    
    def __init__(self):
        self.jobs: Dict[str, Dict[str, Any]] = {}
    
    def create_job(self, workflow_name: str, inputs: Dict[str, Any]) -> str:
        """Create a new job and return its ID."""
        job_id = f"job-{uuid.uuid4()}"
        self.jobs[job_id] = {
            "job_id": job_id,
            "workflow_name": workflow_name,
            "status": "running",
            "current_step": None,
            "inputs": inputs,
            "outputs": None,
            "error": None,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        return job_id
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job by ID."""
        return self.jobs.get(job_id)
    
    def update_job(self, job_id: str, updates: Dict[str, Any]):
        """Update job with new data."""
        if job_id in self.jobs:
            self.jobs[job_id].update(updates)
            self.jobs[job_id]["updated_at"] = datetime.utcnow().isoformat()
    
    def set_job_complete(self, job_id: str, outputs: Dict[str, Any]):
        """Mark job as complete with outputs."""
        self.update_job(job_id, {
            "status": "complete",
            "outputs": outputs,
            "current_step": None,
        })
    
    def set_job_failed(self, job_id: str, error: str):
        """Mark job as failed with error message."""
        self.update_job(job_id, {
            "status": "failed",
            "error": error,
            "current_step": None,
        })
    
    def set_current_step(self, job_id: str, step: str):
        """Update the current step being executed."""
        self.update_job(job_id, {
            "current_step": step,
        })


# Global job store instance
job_store = JobStore()


# ============================================================================
# Workflow Execution Logic
# ============================================================================

async def execute_workflow(job_id: str, workflow_name: str, inputs: Dict[str, Any], feedback: Optional[str] = None):
    """
    Execute a workflow asynchronously.
    Updates job store with progress and results.
    """
    print(f"[DEBUG] Starting workflow execution for job {job_id}")
    try:
        # Get the workflow
        workflow = get_workflow(workflow_name)
        print(f"[DEBUG] Got workflow: {workflow_name}")
        
        # Initialize state
        initial_state: GraphState = {
            "inputs": inputs,
            "outputs": {},
            "errors": {},
            "feedback": feedback,
            "metadata": {
                "job_id": job_id,
                "workflow_name": workflow_name,
            }
        }
        
        # Execute workflow
        # Note: LangGraph workflows are synchronous, so we run in executor
        print(f"[DEBUG] Executing workflow...")
        loop = asyncio.get_event_loop()
        final_state = await loop.run_in_executor(None, workflow.invoke, initial_state)
        print(f"[DEBUG] Workflow completed")
        
        # Check for errors
        if final_state.get("errors"):
            error_msg = "; ".join([f"{k}: {v}" for k, v in final_state["errors"].items()])
            print(f"[DEBUG] Workflow had errors: {error_msg}")
            job_store.set_job_failed(job_id, error_msg)
        else:
            print(f"[DEBUG] Workflow successful, setting complete status")
            job_store.set_job_complete(job_id, final_state.get("outputs", {}))
    
    except Exception as e:
        print(f"[DEBUG] Exception in workflow execution: {e}")
        import traceback
        traceback.print_exc()
        job_store.set_job_failed(job_id, str(e))


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint - API info."""
    return {
        "name": "PrisM Backend API",
        "version": "1.0.0",
        "status": "running",
    }


@app.post("/v1/workflows/run", response_model=JobResponse)
async def run_workflow(request: RunWorkflowRequest, background_tasks: BackgroundTasks):
    """
    Start a new workflow execution or re-run with feedback.
    Returns a job_id for status polling.
    """
    workflow_name = request.workflow_name
    inputs = request.inputs
    rerun_config = request.rerun_config
    
    # Validate workflow name
    if workflow_name not in WORKFLOWS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown workflow: {workflow_name}. Available: {list(WORKFLOWS.keys())}"
        )
    
    # Handle re-run scenario
    feedback = None
    if rerun_config:
        previous_job_id = rerun_config.get("previous_job_id")
        feedback = rerun_config.get("feedback")
        
        if previous_job_id:
            previous_job = job_store.get_job(previous_job_id)
            if previous_job and previous_job.get("outputs"):
                # Merge previous outputs into inputs for iterative refinement
                inputs = {**previous_job["inputs"], **inputs}
    
    # Create job
    job_id = job_store.create_job(workflow_name, inputs)
    
    # Execute workflow in background
    background_tasks.add_task(execute_workflow, job_id, workflow_name, inputs, feedback)
    
    return JobResponse(job_id=job_id)


@app.get("/v1/workflows/status/{job_id}", response_model=WorkflowStatusResponse)
async def get_workflow_status(job_id: str):
    """
    Get the status and results of a workflow execution.
    Pollable endpoint for tracking progress.
    """
    job = job_store.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    
    response = WorkflowStatusResponse(
        job_id=job_id,
        status=job["status"],
        current_step=job.get("current_step"),
        outputs=job.get("outputs"),
        error=job.get("error"),
    )
    
    return response


@app.get("/v1/workflows/results/{job_id}/agent/{agent_name}")
async def get_agent_result(job_id: str, agent_name: str):
    """
    Get the specific output of a single agent from a completed workflow.
    Allows frontend to render individual node results on demand.
    """
    job = job_store.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    
    if job["status"] != "complete":
        raise HTTPException(
            status_code=400,
            detail=f"Job is not complete yet. Status: {job['status']}"
        )
    
    outputs = job.get("outputs", {})
    
    if agent_name not in outputs:
        raise HTTPException(
            status_code=404,
            detail=f"Agent '{agent_name}' not found in job outputs. Available: {list(outputs.keys())}"
        )
    
    return outputs[agent_name]


@app.get("/v1/workflows/available", response_model=AvailableWorkflowsResponse)
async def list_available_workflows():
    """
    List all available workflows with their descriptions and required inputs.
    Helps frontend discover what workflows can be run.
    """
    workflow_infos = [
        WorkflowInfo(
            name="ProductStrategy",
            description="Brainstorm ideas, size markets, plan scenarios, and align with goals.",
            required_inputs=["problem_brief", "market_context", "product_description", "uncertainties", "customer_needs", "business_goals", "ideas"],
        ),
        WorkflowInfo(
            name="MarketResearch",
            description="Synthesize customer feedback, analyze competitors, identify trends, and create executive brief.",
            required_inputs=["feedback_items", "competitors", "trend_notes"],
        ),
        WorkflowInfo(
            name="Requirements",
            description="Convert tickets to stories, refine, prioritize, and create in Jira.",
            required_inputs=["raw_tickets", "project_key"],
        ),
        WorkflowInfo(
            name="Prototyping",
            description="Generate wireframes, HTML mockups, and test cases.",
            required_inputs=["page_goal", "key_elements", "user_story", "acceptance_criteria"],
        ),
        WorkflowInfo(
            name="GTM",
            description="Develop personas, create GTM strategy, write release notes, and communicate with stakeholders.",
            required_inputs=["product_context", "segments", "research_snippets", "product_brief", "launch_goal", "features", "launch_status"],
        ),
        WorkflowInfo(
            name="BacklogGrooming",
            description="Cluster tickets and generate canonical stories with priorities.",
            required_inputs=["raw_tickets"],
        ),
        WorkflowInfo(
            name="SprintPlanning",
            description="Generate sprint plan with goal, rationale, and risks.",
            required_inputs=["selected_items", "team_velocity"],
        ),
        WorkflowInfo(
            name="CrossTeamAlignment",
            description="Create cross-team alignment report from team updates.",
            required_inputs=["team_updates"],
        ),
        WorkflowInfo(
            name="MeetingCopilot",
            description="Extract insights from meeting notes: summary, decisions, actions.",
            required_inputs=["meeting_notes"],
        ),
        WorkflowInfo(
            name="OKRAlignment",
            description="Align backlog items to OKRs and identify gaps.",
            required_inputs=["okrs", "backlog_items"],
        ),
        WorkflowInfo(
            name="MetricsReporting",
            description="Generate metrics report with insights and recommendations.",
            required_inputs=["metrics_data", "time_period"],
        ),
    ]

    return AvailableWorkflowsResponse(workflows=workflow_infos)


@app.get("/v1/agents/graph", response_model=AgentGraphResponse)
async def list_agent_graph():
    """Return the agent graph definition for frontend visualisation."""

    return get_agent_graph()


@app.post("/v1/agents/query", response_model=AgentQueryResponse)
async def query_agent_endpoint(request: AgentQueryRequest):
    """Execute (or simulate) a single agent with the supplied prompt."""

    try:
        return run_agent_query(request.agent_id, request.prompt, request.context)
    except KeyError as exc:  # pragma: no cover - defensive path
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
