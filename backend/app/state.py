"""
LangGraph state definition for PrisM workflows.
"""
from typing import TypedDict, Dict, Any, List, Optional


class GraphState(TypedDict):
    """
    Shared state for all LangGraph workflows.
    
    - inputs: The initial inputs to the workflow
    - outputs: Dict mapping agent names to their outputs
    - errors: Dict mapping agent names to any errors encountered
    - feedback: Optional feedback for iterative refinement
    - metadata: Additional metadata (job_id, workflow_name, etc.)
    """
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    errors: Dict[str, Any]
    feedback: Optional[str]
    metadata: Dict[str, Any]
