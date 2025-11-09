/**
 * Type definitions for PrisM Backend API
 */

export interface ProjectCreateRequest {
  user_id: string;
  title: string;
  initial_idea: string;
}

export interface Project {
  id: number;
  user_id: string;
  title: string;
  initial_idea: string;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: number;
  workflow_id: number;
  name: string;
  agent_type:
    | "brainstorming"
    | "market_sizing"
    | "scenario_planning"
    | "alignment";
  status: "pending" | "running" | "completed" | "failed";
  output: any | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface Workflow {
  id: number;
  project_id: number;
  name: string;
  status: "pending" | "running" | "completed" | "failed";
  order: number;
  created_at: string;
  updated_at: string;
  agents?: Agent[];
  state?: {
    initial_brief: string;
    user_feedback: string;
    brainstorm_ideas: ProductIdea[];
    market_size_analyses: MarketAnalysis[];
    scenario_plans: ScenarioPlan[];
    alignment_results: AlignmentResult[];
  };
}

export interface ProjectDetail extends Project {
  workflows?: Workflow[];
}

export interface ConsolidationResult {
  id: number;
  workflow_id: number;
  result: {
    executive_summary: string;
    key_insights: string[];
    tensions_and_tradeoffs: string[];
    strategic_recommendations: Array<{
      recommendation: string;
      rationale: string;
      priority: string;
    }>;
    next_steps: string;
  };
  version: number;
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

// ============= PRODUCT STRATEGY TYPES =============

export interface ProductIdea {
  name: string;
  one_liner: string;
  target_users: string[];
  key_value: string;
  key_risks: string[];
}

export interface MarketAnalysis {
  idea_name: string;
  assumptions: string[];
  numbers: {
    tam: {
      value: number;
      explanation: string;
    };
    sam: {
      value: number;
      explanation: string;
    };
    som: {
      value: number;
      explanation: string;
    };
  };
}

export interface ScenarioPlan {
  idea_name: string;
  best_case: {
    name: string;
    description: string;
    key_drivers: string[];
    product_implications: string[];
    metrics_outlook: string;
  };
  base_case: {
    name: string;
    description: string;
    key_drivers: string[];
    product_implications: string[];
    metrics_outlook: string;
  };
  worst_case: {
    name: string;
    description: string;
    key_drivers: string[];
    product_implications: string[];
    metrics_outlook: string;
  };
}

export interface AlignmentResult {
  id: string;
  title: string;
  supports_needs: string[];
  supports_goals: string[];
  alignment_score: "High" | "Medium" | "Low";
  comments: string;
}

export interface WorkflowExecuteResponse {
  workflow_id: number;
  status: string;
  brainstorm_ideas: ProductIdea[];
  market_size_analyses: MarketAnalysis[];
  scenario_plans: ScenarioPlan[];
  alignment_results: AlignmentResult[];
}
