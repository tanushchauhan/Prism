import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
    ReactFlow,
    addEdge,
    applyEdgeChanges,
    applyNodeChanges,
    Controls,
    useViewport,
    type Connection,
    type Edge,
    type EdgeChange,
    type Node,
    type NodeChange,
} from "@xyflow/react";
import DirtEdge from "@/components/graph/DirtEdge";
import XYCavernBackground from "@/components/graph/XYCavernBackground";
import CustomNode from "@/components/graph/CustomNode";

import "@xyflow/react/dist/style.css";
import { Button } from "@/components/ui/button";
import { ArrowUpIcon, Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const NODE_TYPE_STATUS_MAP = {
    conquered: "approved",
    undiscovered: "needs work",
    island: "not approved",
} as const;

type NodeStatus = (typeof NODE_TYPE_STATUS_MAP)[keyof typeof NODE_TYPE_STATUS_MAP];

const STATUS_OPTIONS: NodeStatus[] = ["approved", "needs work", "not approved"];

type AgentNodeResponse = {
    id: string;
    label: string;
    description: string;
    workflow: string;
    node_type: "start" | "end" | "conquered" | "undiscovered" | "island";
    focus: string;
    position: { x: number; y: number };
    input_instructions: string;
    input_example: Record<string, unknown>;
    status?: NodeStatus;
};

type AgentEdgeResponse = {
    id: string;
    source: string;
    target: string;
    label?: string | null;
};

type AgentQueryResponse = {
    agent_id: string;
    agent_label: string;
    workflow: string;
    output: unknown;
    raw: string;
};

type AgentResultMap = Record<string, AgentQueryResponse>;

type AgentLoadingMap = Record<string, boolean>;

type NodeStatusRecord = { status: NodeStatus; nodeType: AgentNodeResponse["node_type"] };

type AgentBranchSnapshot = {
    nodeId: string;
    response: AgentQueryResponse;
    status: NodeStatus;
    nodeType: AgentNodeResponse["node_type"];
    title?: string;
};

type AgentBranchMap = Record<string, AgentBranchSnapshot[]>;

type BranchLoadingMap = Record<string, boolean>;

type StrategyPipelineResponse = {
    feature: string;
    agent_results: AgentQueryResponse[];
    derived_uncertainties: string[];
    derived_customer_needs: string[];
    derived_business_goals: string[];
};

type ConvergeResponse = {
    feature: string;
    summary: AgentQueryResponse;
};

type FeatureRecord = {
    id: string;
    title: string;
    description: string;
    created_at: string;
    updated_at?: string;
    agent_results?: AgentResultMap;
    branch_runs?: Record<string, PersistedBranchRun[]>;
    status_overrides?: Record<string, NodeStatusRecord>;
    active_feature?: string;
};

type PersistedBranchRun = {
    node_id: string;
    status: NodeStatus;
    node_type: AgentNodeResponse["node_type"];
    title?: string;
    response: AgentQueryResponse;
};

type PipelineContext = {
    uncertainties: string[];
    customerNeeds: string[];
    businessGoals: string[];
};

type WorkflowLane = {
    id: string;
    label: string;
    bounds: { x: number; y: number; width: number; height: number };
    accent: string;
    grid: string;
    labelColor: string;
};

const WORKFLOW_LANES: WorkflowLane[] = [
    {
        id: "project-ideation",
        label: "Project & Ideation",
        bounds: { x: -820, y: -280, width: 380, height: 820 },
        accent: "rgba(34, 197, 164, 0.36)",
        grid: "rgba(34, 197, 164, 0.14)",
        labelColor: "rgba(209, 250, 229, 0.9)",
    },
    {
        id: "requirements-development",
        label: "Requirements & Development",
        bounds: { x: -320, y: -280, width: 360, height: 820 },
        accent: "rgba(125, 211, 252, 0.28)",
        grid: "rgba(125, 211, 252, 0.12)",
        labelColor: "rgba(224, 242, 254, 0.9)",
    },
    {
        id: "customer-market-research",
        label: "Customer & Market Research",
        bounds: { x: 120, y: -280, width: 360, height: 820 },
        accent: "rgba(250, 204, 21, 0.28)",
        grid: "rgba(250, 204, 21, 0.12)",
        labelColor: "rgba(254, 249, 195, 0.9)",
    },
    {
        id: "prototyping-testing",
        label: "Prototyping & Testing",
        bounds: { x: 560, y: -280, width: 360, height: 820 },
        accent: "rgba(196, 181, 253, 0.3)",
        grid: "rgba(196, 181, 253, 0.12)",
        labelColor: "rgba(237, 233, 254, 0.9)",
    },
    {
        id: "go-to-market",
        label: "Go-to-Market Execution",
        bounds: { x: 1000, y: -280, width: 420, height: 820 },
        accent: "rgba(253, 164, 175, 0.28)",
        grid: "rgba(253, 164, 175, 0.12)",
        labelColor: "rgba(255, 228, 230, 0.9)",
    },
];

function WorkflowLanesOverlay() {
    const { x, y, zoom } = useViewport();

    return (
        <div
            style={{
                position: "absolute",
                inset: 0,
                pointerEvents: "none",
                zIndex: 1,
            }}
        >
            {WORKFLOW_LANES.map((lane) => {
                const left = lane.bounds.x * zoom + x;
                const top = lane.bounds.y * zoom + y;
                const width = lane.bounds.width * zoom;
                const height = lane.bounds.height * zoom;
                const offset = Math.max(16 * zoom, 10);
                const fontSize = Math.max(12 * zoom, 9);
                const letterSpacing = `${Math.max(0.08, 0.12 * zoom)}em`;

                return (
                    <div
                        key={lane.id}
                        style={{
                            position: "absolute",
                            left,
                            top,
                            width,
                            height,
                            borderRadius: 20,
                            border: `1px solid ${lane.accent}`,
                            backgroundImage: `repeating-linear-gradient(0deg, transparent, transparent 28px, ${lane.grid} 29px), repeating-linear-gradient(90deg, transparent, transparent 28px, ${lane.grid} 29px)`,
                            boxShadow: `0 0 30px ${lane.grid}`,
                            backdropFilter: "blur(0.5px)",
                        }}
                    >
                        <div
                            style={{
                                position: "absolute",
                                left: offset,
                                top: offset,
                                fontSize,
                                fontWeight: 600,
                                textTransform: "uppercase",
                                letterSpacing,
                                color: lane.labelColor,
                            }}
                        >
                            {lane.label}
                        </div>
                    </div>
                );
            })}
        </div>
    );
}

const CORE_AGENT_IDS = [
    "brainstorm",
    "market-sizing",
    "scenario-planning",
    "alignment-mapper",
] as const;

const CONVERGENCE_AGENT_ID = "convergence-hub" as const;

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export default function GraphPage() {
    const [searchParams] = useSearchParams();
    const featureId = searchParams.get("featureId");
    const [catalogNodes, setCatalogNodes] = useState<AgentNodeResponse[]>([]);
    const [catalogEdges, setCatalogEdges] = useState<AgentEdgeResponse[]>([]);
    const [nodes, setNodes] = useState<Node[]>([]);
    const [edges, setEdges] = useState<Edge[]>([]);
    const [agentResults, setAgentResults] = useState<AgentResultMap>({});
    const [agentLoading, setAgentLoading] = useState<AgentLoadingMap>({});
    const [agentBranches, setAgentBranches] = useState<AgentBranchMap>({});
    const [branchLoading, setBranchLoading] = useState<BranchLoadingMap>({});
    const [featurePrompt, setFeaturePrompt] = useState("");
    const [activeFeature, setActiveFeature] = useState("");
    const [selectedFeature, setSelectedFeature] = useState<FeatureRecord | null>(null);
    const [isFeatureLoading, setIsFeatureLoading] = useState(false);
    const [featureError, setFeatureError] = useState<string | null>(null);
    const selectedFeatureCreatedAt = useMemo(() => {
        if (!selectedFeature) {
            return "";
        }
        const createdDate = new Date(selectedFeature.created_at);
        if (Number.isNaN(createdDate.getTime())) {
            return selectedFeature.created_at;
        }
        return createdDate.toLocaleString();
    }, [selectedFeature]);
    const [pipelineLoading, setPipelineLoading] = useState(false);
    const [convergeLoading, setConvergeLoading] = useState(false);
    const [pipelineContext, setPipelineContext] = useState<PipelineContext>({
        uncertainties: [],
        customerNeeds: [],
        businessGoals: [],
    });
    const [resultCounts, setResultCounts] = useState<Record<string, number>>({});
    const [statusOverrides, setStatusOverrides] = useState<Record<string, NodeStatusRecord>>({});
    const [pendingBranchRestores, setPendingBranchRestores] = useState<
        Record<string, PersistedBranchRun[]> | null
    >(null);
    const persistTimeoutRef = useRef<number | null>(null);

    useEffect(() => {
        if (!featureId) {
            setSelectedFeature(null);
            setFeatureError(null);
            setIsFeatureLoading(false);
            setPendingBranchRestores(null);
            return;
        }

        let cancelled = false;
        const fetchFeature = async () => {
            setIsFeatureLoading(true);
            setFeatureError(null);
            try {
                const response = await fetch(`${API_BASE_URL}/v1/features/${featureId}`);
                if (!response.ok) {
                    throw new Error(`Failed to load feature: ${response.status}`);
                }
                const data: FeatureRecord = await response.json();
                if (!cancelled) {
                    setSelectedFeature(data);
                }
            } catch (error) {
                console.error("Failed to fetch feature", error);
                if (!cancelled) {
                    setSelectedFeature(null);
                    setFeatureError("We couldn’t load that feature. You can still craft a new prompt below.");
                }
            } finally {
                if (!cancelled) {
                    setIsFeatureLoading(false);
                }
            }
        };

        fetchFeature();

        return () => {
            cancelled = true;
            if (persistTimeoutRef.current !== null) {
                window.clearTimeout(persistTimeoutRef.current);
            }
        };
    }, [featureId]);

    useEffect(() => {
        if (!selectedFeature) {
            return;
        }

        const initialPrompt = selectedFeature.active_feature?.trim() || selectedFeature.description;
        setFeaturePrompt(initialPrompt);
        setActiveFeature(initialPrompt);
        setPipelineContext({ uncertainties: [], customerNeeds: [], businessGoals: [] });
        setPipelineLoading(false);
        setConvergeLoading(false);
        setAgentResults(selectedFeature.agent_results ?? {});
        setAgentLoading({});
        setAgentBranches({});
        setBranchLoading({});
        setResultCounts({});
        setStatusOverrides(selectedFeature.status_overrides ?? {});
        setPendingBranchRestores(selectedFeature.branch_runs ?? {});
        setNodes((current) =>
            current.filter((node) => {
                const data = node.data as { isDynamic?: boolean } | undefined;
                return !data?.isDynamic;
            })
        );
        setEdges((current) =>
            current.filter((edge) => {
                const data = edge.data as { isDynamic?: boolean } | undefined;
                return !data?.isDynamic;
            })
        );
    }, [selectedFeature]);

    const onNodesChange = useCallback(
        (changes: NodeChange[]) =>
            setNodes((current) => applyNodeChanges(changes, current)),
        []
    );

    const onEdgesChange = useCallback(
        (changes: EdgeChange[]) =>
            setEdges((current) => applyEdgeChanges(changes, current)),
        []
    );

    const onConnect = useCallback(
        (params: Connection) => setEdges((eds) => addEdge(params, eds)),
        []
    );

    const summarizeOutput = useCallback((value: unknown) => {
        if (value === null || value === undefined) {
            return "";
        }
        if (typeof value === "string") {
            return value.length > 200 ? `${value.slice(0, 197)}…` : value;
        }
        try {
            const serialized = JSON.stringify(value, null, 2);
            return serialized.length > 220 ? `${serialized.slice(0, 217)}…` : serialized;
        } catch (error) {
            console.warn("Unable to summarize agent output", error);
            return String(value);
        }
    }, []);

    const resolveStatus = useCallback(
        (nodeType: AgentNodeResponse["node_type"]): NodeStatus | undefined => {
            return NODE_TYPE_STATUS_MAP[nodeType as keyof typeof NODE_TYPE_STATUS_MAP];
        },
        []
    );

    const STATUS_TO_NODE_TYPE_MAP = useMemo(
        () =>
            ({
                approved: "conquered",
                "needs work": "undiscovered",
                "not approved": "island",
            }) as Record<NodeStatus, AgentNodeResponse["node_type"]>,
        []
    );

    const handleStatusChange = useCallback(
        (nodeId: string, status: NodeStatus) => {
            const nextNodeType = STATUS_TO_NODE_TYPE_MAP[status];
            let resolvedNodeTypeForOverride = nextNodeType;
            let wasDynamicNode = false;
            setNodes((current) =>
                current.map((node) => {
                    if (node.id !== nodeId) {
                        return node;
                    }
                    const currentData = node.data as Record<string, unknown> | undefined;
                    const isDynamic = Boolean((currentData as { isDynamic?: boolean } | undefined)?.isDynamic);
                    wasDynamicNode = isDynamic;
                    const resolvedNodeType = status === "needs work" && isDynamic ? "island" : nextNodeType;
                    resolvedNodeTypeForOverride = resolvedNodeType;
                    return {
                        ...node,
                        data: {
                            ...currentData,
                            status,
                            nodeType: resolvedNodeType,
                            availableStatuses:
                                (currentData?.availableStatuses as NodeStatus[] | undefined) ?? STATUS_OPTIONS,
                            onStatusChange: (nextStatus: NodeStatus) => handleStatusChange(nodeId, nextStatus),
                        },
                    } satisfies Node;
                })
            );

            if (wasDynamicNode) {
                setAgentBranches((prev) => {
                    let updated = false;
                    const next: AgentBranchMap = Object.fromEntries(
                        Object.entries(prev).map(([agentKey, runs]) => {
                            const mapped = runs.map((run) => {
                                if (run.nodeId !== nodeId) {
                                    return run;
                                }
                                updated = true;
                                return {
                                    ...run,
                                    status,
                                    nodeType: resolvedNodeTypeForOverride,
                                };
                            });
                            return [agentKey, mapped];
                        })
                    );
                    return updated ? next : prev;
                });
            }

            if (catalogNodes.some((node) => node.id === nodeId)) {
                setStatusOverrides((prev) => ({
                    ...prev,
                    [nodeId]: { status, nodeType: resolvedNodeTypeForOverride },
                }));
            }
        },
        [catalogNodes, STATUS_TO_NODE_TYPE_MAP]
    );

    const addResultToGraph = useCallback(
        (
            response: AgentQueryResponse,
            options?: {
                title?: string;
                trackBranch?: boolean;
                nodeId?: string;
                status?: NodeStatus;
                nodeType?: AgentNodeResponse["node_type"];
                skipIncrement?: boolean;
            }
        ) => {
            const base = catalogNodes.find((node) => node.id === response.agent_id);
            if (!base) {
                return;
            }

            let computedCount = resultCounts[response.agent_id] ?? 0;
            if (!options?.skipIncrement) {
                setResultCounts((prev) => {
                    const next = (prev[response.agent_id] ?? 0) + 1;
                    computedCount = next;
                    return { ...prev, [response.agent_id]: next };
                });
            }

            const resolvedNodeId =
                options?.nodeId ||
                `result-${response.agent_id}-${Date.now().toString(36)}-${Math.random()
                    .toString(36)
                    .slice(2, 6)}`;
            const preview = summarizeOutput(response.output);
            const status = options?.status ?? ("needs work" as NodeStatus);
            const nodeType = options?.nodeType ?? ("island" as AgentNodeResponse["node_type"]);
            const branchTitle = options?.title
                ?? (!options?.skipIncrement && computedCount > 0
                    ? `${base.label} • Run ${computedCount}`
                    : `${base.label}`);
            const isBranchResult = options?.trackBranch !== false;

            setNodes((current) => {
                const template = current.find((item) => item.id === response.agent_id);
                const basePosition = template?.position ?? base.position;

                const newNode = {
                    id: resolvedNodeId,
                    position: {
                        x: basePosition.x + 220,
                        y: basePosition.y + Math.max(computedCount - 1, 0) * 160,
                    },
                    type: "custom",
                    data: {
                        label: base.label,
                        titleOverride: branchTitle,
                        description: preview || base.description,
                        workflow: response.workflow,
                        focus: base.focus,
                        nodeType,
                        status,
                        agentId: response.agent_id,
                        result: response,
                        readOnly: true,
                        isDynamic: true,
                        isBranchResult,
                        availableStatuses: STATUS_OPTIONS,
                        onStatusChange: (nextStatus: NodeStatus) => handleStatusChange(resolvedNodeId, nextStatus),
                    },
                } satisfies Node;

                return [...current, newNode];
            });

            setEdges((current) => {
                const newEdge = {
                    id: `edge-${resolvedNodeId}`,
                    source: response.agent_id,
                    target: resolvedNodeId,
                    type: "dirt",
                    data: {
                        label: branchTitle,
                        isDynamic: true,
                    },
                } satisfies Edge;

                return [...current, newEdge];
            });
            if (isBranchResult) {
                setAgentBranches((prev) => {
                    const nextEntry: AgentBranchSnapshot = {
                        nodeId: resolvedNodeId,
                        response,
                        status,
                        nodeType,
                        title: branchTitle,
                    };
                    const next = [...(prev[response.agent_id] ?? []), nextEntry];
                    return { ...prev, [response.agent_id]: next };
                });
            }
            return resolvedNodeId;
        },
        [catalogNodes, handleStatusChange, summarizeOutput, resultCounts]
    );

    const handleAgentQuery = useCallback(
        async (agentId: string, prompt: string) => {
            setAgentLoading((prev) => ({ ...prev, [agentId]: true }));
            try {
                const featureContext = (activeFeature || featurePrompt).trim();
                const supportingOutputs: Record<string, unknown> = {};
                Object.entries(agentResults).forEach(([key, value]) => {
                    if (value?.output !== undefined) {
                        supportingOutputs[key] = value.output;
                    }
                });
                const response = await fetch(`${API_BASE_URL}/v1/agents/query`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        agent_id: agentId,
                        prompt,
                        feature: featureContext || undefined,
                        parent_output: agentResults[agentId]?.output ?? null,
                        derived_uncertainties: pipelineContext.uncertainties,
                        derived_customer_needs: pipelineContext.customerNeeds,
                        derived_business_goals: pipelineContext.businessGoals,
                        supporting_outputs: Object.keys(supportingOutputs).length ? supportingOutputs : undefined,
                    }),
                });

                if (!response.ok) {
                    throw new Error(`Agent query failed: ${response.status}`);
                }

                const data: AgentQueryResponse = await response.json();
                setAgentResults((prev) => ({ ...prev, [agentId]: data }));
                addResultToGraph(data);
            } catch (error) {
                console.error("Failed to query agent", error);
            } finally {
                setAgentLoading((prev) => ({ ...prev, [agentId]: false }));
            }
        },
        [activeFeature, featurePrompt, agentResults, pipelineContext, addResultToGraph]
    );

    const handleBranchConverge = useCallback(
        async (agentId: string) => {
            const branches = agentBranches[agentId];
            const feature = (activeFeature || featurePrompt).trim();
            if (!branches?.length) {
                console.warn("No branch explorations to converge for", agentId);
                return;
            }
            if (!feature) {
                console.warn("Provide a feature prompt before converging branches.");
                return;
            }

            const confirmed = window.confirm(
                "Converging will merge insights into the parent agent and delete its child branch nodes. Continue?"
            );
            if (!confirmed) {
                return;
            }

            setBranchLoading((prev) => ({ ...prev, [agentId]: true }));
            try {
                const branchPayload = branches.map((item) => ({
                    output: item.response.output,
                    raw: item.response.raw,
                    agent_label: item.response.agent_label,
                    workflow: item.response.workflow,
                    status: item.status,
                    title: item.title,
                    node_id: item.nodeId,
                }));
                const response = await fetch(`${API_BASE_URL}/v1/agents/branch-converge`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        agent_id: agentId,
                        feature,
                        parent_output: agentResults[agentId]?.output ?? null,
                        branch_outputs: branchPayload,
                    }),
                });

                if (!response.ok) {
                    throw new Error(`Branch convergence failed: ${response.status}`);
                }

                const data: AgentQueryResponse = await response.json();
                setAgentResults((prev) => ({ ...prev, [agentId]: data }));
                addResultToGraph(data, { title: data.agent_label ?? "Branch Convergence", trackBranch: false });
                const branchNodeIds = branches.map((branch) => branch.nodeId);
                if (branchNodeIds.length) {
                    setNodes((current) => current.filter((node) => !branchNodeIds.includes(node.id)));
                    setEdges((current) =>
                        current.filter(
                            (edge) => !branchNodeIds.includes(edge.source) && !branchNodeIds.includes(edge.target)
                        )
                    );
                }
                setAgentBranches((prev) => ({ ...prev, [agentId]: [] }));
            } catch (error) {
                console.error("Failed to converge branches", error);
            } finally {
                setBranchLoading((prev) => ({ ...prev, [agentId]: false }));
            }
        },
        [agentBranches, activeFeature, featurePrompt, agentResults, addResultToGraph]
    );

    useEffect(() => {
        const fetchGraph = async () => {
            try {
                const response = await fetch(`${API_BASE_URL}/v1/agents/graph`);
                if (!response.ok) {
                    throw new Error(`Failed to load agent graph: ${response.status}`);
                }
                const data: { nodes: AgentNodeResponse[]; edges: AgentEdgeResponse[] } =
                    await response.json();
                setCatalogNodes(data.nodes);
                setCatalogEdges(data.edges);
            } catch (error) {
                console.error("Unable to fetch agent graph", error);
            }
        };

        fetchGraph();
    }, []);

    useEffect(() => {
        setNodes((current) => {
            const dynamicNodes = current
                .filter((node) => {
                    const data = node.data as { isDynamic?: boolean } | undefined;
                    return Boolean(data?.isDynamic);
                })
                .map((node) => {
                    const data = node.data as Record<string, unknown>;
                    return {
                        ...node,
                        data: {
                            ...data,
                            availableStatuses:
                                (data?.availableStatuses as NodeStatus[] | undefined) ?? STATUS_OPTIONS,
                            onStatusChange: (nextStatus: NodeStatus) =>
                                handleStatusChange(node.id, nextStatus),
                        },
                    } satisfies Node;
                });

            const templateNodes = catalogNodes.map((node) => {
                const override = statusOverrides[node.id];
                const nodeType = override?.nodeType ?? node.node_type;
                const status = override?.status ?? node.status ?? resolveStatus(nodeType);
                const existing = current.find((item) => item.id === node.id);

                return {
                    id: node.id,
                    position: existing?.position ?? node.position,
                    type: "custom",
                    data: {
                        label: node.label,
                        description: node.description,
                        workflow: node.workflow,
                        focus: node.focus,
                        nodeType,
                        status,
                        agentId: node.id,
                        onSend: handleAgentQuery,
                        result: agentResults[node.id],
                        isLoading: agentLoading[node.id] ?? false,
                        inputInstructions: node.input_instructions,
                        inputExample: node.input_example,
                        branchCount: agentBranches[node.id]?.length ?? 0,
                        onConvergeBranches: handleBranchConverge,
                        isConvergingBranches: branchLoading[node.id] ?? false,
                        availableStatuses: STATUS_OPTIONS,
                        onStatusChange: (nextStatus: NodeStatus) => handleStatusChange(node.id, nextStatus),
                    },
                } satisfies Node;
            });

            return [...templateNodes, ...dynamicNodes];
        });
    }, [
        catalogNodes,
        handleAgentQuery,
        agentResults,
        agentLoading,
        agentBranches,
        handleBranchConverge,
        branchLoading,
        resolveStatus,
        handleStatusChange,
        statusOverrides,
    ]);

    useEffect(() => {
        if (!pendingBranchRestores) {
            return;
        }
        if (!catalogNodes.length) {
            return;
        }

        const entries = Object.entries(pendingBranchRestores);
        if (!entries.length) {
            setPendingBranchRestores(null);
            return;
        }

        entries.forEach(([agentId, runs]) => {
            if (!Array.isArray(runs) || !runs.length) {
                return;
            }
            runs.forEach((run) => {
                const restoredSuffix =
                    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
                        ? crypto.randomUUID()
                        : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
                const restoredNodeId = run.node_id || `restored-${agentId}-${restoredSuffix}`;
                addResultToGraph(run.response, {
                    title: run.title,
                    trackBranch: true,
                    nodeId: restoredNodeId,
                    status: run.status,
                    nodeType: run.node_type,
                    skipIncrement: true,
                });
            });
            setResultCounts((prev) => ({
                ...prev,
                [agentId]: Math.max(runs.length, prev[agentId] ?? 0),
            }));
        });

        setPendingBranchRestores(null);
    }, [pendingBranchRestores, catalogNodes, addResultToGraph]);

    useEffect(() => {
        setEdges((current) => {
            const dynamicEdges = current.filter((edge) => {
                const data = edge.data as { isDynamic?: boolean } | undefined;
                return Boolean(data?.isDynamic);
            });

            const templateEdges = catalogEdges.map((edge) => ({
                id: edge.id,
                source: edge.source,
                target: edge.target,
                type: "dirt",
                data: edge.label ? { label: edge.label } : undefined,
            }));

            return [...templateEdges, ...dynamicEdges];
        });
    }, [catalogEdges]);

    const handlePipelineRun = useCallback(async () => {
        const trimmedFeature = featurePrompt.trim();
        if (!trimmedFeature) {
            console.warn("Feature prompt is required to run the pipeline.");
            return;
        }

        setPipelineLoading(true);
        setPipelineContext({ uncertainties: [], customerNeeds: [], businessGoals: [] });
        setAgentBranches({});
        setBranchLoading({});
        setResultCounts({});
        setAgentResults((prev) => {
            const next = { ...prev };
            delete next[CONVERGENCE_AGENT_ID];
            return next;
        });
        setAgentLoading((prev) => {
            const next = { ...prev };
            CORE_AGENT_IDS.forEach((id) => {
                next[id] = true;
            });
            return next;
        });

        try {
            const response = await fetch(`${API_BASE_URL}/v1/agents/pipeline`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ feature: trimmedFeature }),
            });

            if (!response.ok) {
                throw new Error(`Pipeline run failed: ${response.status}`);
            }

            const data: StrategyPipelineResponse = await response.json();
            setActiveFeature(data.feature);
            setPipelineContext({
                uncertainties: data.derived_uncertainties ?? [],
                customerNeeds: data.derived_customer_needs ?? [],
                businessGoals: data.derived_business_goals ?? [],
            });

            const nextResults: AgentResultMap = {};
            data.agent_results.forEach((result) => {
                nextResults[result.agent_id] = result;
            });
            setAgentResults((prev) => ({ ...prev, ...nextResults }));
        } catch (error) {
            console.error("Failed to run strategy pipeline", error);
        } finally {
            setPipelineLoading(false);
            setAgentLoading((prev) => {
                const next = { ...prev };
                CORE_AGENT_IDS.forEach((id) => {
                    next[id] = false;
                });
                return next;
            });
        }
    }, [featurePrompt]);

    const handleConverge = useCallback(async () => {
        const feature = (activeFeature || featurePrompt).trim();
        if (!feature) {
            console.warn("Run the pipeline or provide a feature before converging.");
            return;
        }

        const missingAgents = CORE_AGENT_IDS.filter((id) => !agentResults[id]);
        if (missingAgents.length > 0) {
            console.warn("Need outputs from all core agents before converging: ", missingAgents.join(", "));
            return;
        }

        setConvergeLoading(true);
        setAgentLoading((prev) => ({ ...prev, [CONVERGENCE_AGENT_ID]: true }));

        try {
            const agentOutputs = CORE_AGENT_IDS.reduce<Record<string, unknown>>((acc, id) => {
                acc[id] = agentResults[id]?.output;
                return acc;
            }, {});

            const response = await fetch(`${API_BASE_URL}/v1/agents/converge`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ feature, agent_outputs: agentOutputs }),
            });

            if (!response.ok) {
                throw new Error(`Convergence failed: ${response.status}`);
            }

            const data: ConvergeResponse = await response.json();
            setActiveFeature(data.feature);
            setAgentResults((prev) => ({ ...prev, [data.summary.agent_id]: data.summary }));
            addResultToGraph(data.summary, { title: "Convergence Summary" });
        } catch (error) {
            console.error("Failed to converge agent outputs", error);
        } finally {
            setConvergeLoading(false);
            setAgentLoading((prev) => ({ ...prev, [CONVERGENCE_AGENT_ID]: false }));
        }
    }, [activeFeature, featurePrompt, agentResults, addResultToGraph]);

    const discoveredCount = useMemo(
        () => Object.keys(agentResults).length,
        [agentResults]
    );

    const coreAgentsReady = useMemo(
        () => CORE_AGENT_IDS.every((id) => Boolean(agentResults[id])),
        [agentResults]
    );

    useEffect(() => {
        if (!selectedFeature?.id) {
            return;
        }

        if (persistTimeoutRef.current !== null) {
            window.clearTimeout(persistTimeoutRef.current);
        }

        const timeout = window.setTimeout(async () => {
            const branchRunsPayload = Object.fromEntries(
                Object.entries(agentBranches).map(([agentId, runs]) => [
                    agentId,
                    runs.map((run) => ({
                        node_id: run.nodeId,
                        status: run.status,
                        node_type: run.nodeType,
                        title: run.title,
                        response: run.response,
                    })),
                ])
            );

            const payload: Record<string, unknown> = {
                agent_results: agentResults,
                branch_runs: branchRunsPayload,
                status_overrides: statusOverrides,
            };

            const activeSnapshot = (activeFeature || featurePrompt).trim();
            if (activeSnapshot) {
                payload.active_feature = activeSnapshot;
            }

            try {
                await fetch(`${API_BASE_URL}/v1/features/${selectedFeature.id}`, {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify(payload),
                });
            } catch (error) {
                console.error("Failed to persist feature state", error);
            }
        }, 600);

        persistTimeoutRef.current = timeout;

        return () => {
            if (persistTimeoutRef.current !== null) {
                window.clearTimeout(persistTimeoutRef.current);
            }
        };
    }, [
        selectedFeature?.id,
        agentResults,
        agentBranches,
        statusOverrides,
        activeFeature,
        featurePrompt,
    ]);

    return (
        <div
            style={{
                height: "calc(100vh - 4rem)",
                width: "100vw",
                position: "relative",
            }}
        >
            <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onConnect={onConnect}
                fitView
                colorMode="dark"
                edgeTypes={{ dirt: DirtEdge }}
                nodeTypes={{ custom: CustomNode }}
            >
                <XYCavernBackground seed="graph-cavern" />
                <WorkflowLanesOverlay />
                <Controls />
                <div className="absolute top-6 left-6 z-10 w-[420px] max-w-md space-y-3 rounded-lg border border-border bg-card/90 p-4 shadow-lg">
                    <div className="space-y-1">
                        <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                            Strategy pipeline
                        </div>
                        <div className="text-sm text-foreground/80">
                            Start with a feature problem statement, then run it through each agent and converge when ready.
                        </div>
                    </div>
                    {isFeatureLoading && (
                        <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            <span>Loading saved feature…</span>
                        </div>
                    )}
                    {featureError && (
                        <div className="rounded-md border border-destructive/40 bg-destructive/10 p-2 text-xs text-destructive">
                            {featureError}
                        </div>
                    )}
                    {selectedFeature && !featureError && (
                        <div className="space-y-1 rounded-md border border-border/60 bg-muted/30 p-3 text-xs text-muted-foreground">
                            <div className="flex items-center justify-between text-sm text-foreground">
                                <span className="font-semibold">{selectedFeature.title}</span>
                                <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
                                    {selectedFeatureCreatedAt}
                                </span>
                            </div>
                            <div className="line-clamp-3 text-xs text-muted-foreground/80">
                                {selectedFeature.description}
                            </div>
                        </div>
                    )}
                    <Textarea
                        value={featurePrompt}
                        onChange={(event) => setFeaturePrompt(event.target.value)}
                        rows={4}
                        placeholder="Describe the feature or problem you want to explore"
                        disabled={pipelineLoading}
                    />
                    <div className="flex gap-2">
                        <Button
                            onClick={handlePipelineRun}
                            disabled={pipelineLoading || !featurePrompt.trim()}
                            className="flex-1 flex items-center justify-center gap-2"
                        >
                            {pipelineLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                            <span>Launch Pipeline</span>
                        </Button>
                        <Button
                            onClick={handleConverge}
                            variant="outline"
                            disabled={!coreAgentsReady || convergeLoading}
                            className="flex-1 flex items-center justify-center gap-2"
                        >
                            {convergeLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                            <span>Converge Branches</span>
                        </Button>
                    </div>
                    {(activeFeature || selectedFeature) && (
                        <div className="space-y-2 rounded-md border border-border/60 bg-muted/40 p-3 text-xs text-muted-foreground">
                            {selectedFeature && (
                                <div>
                                    <span className="font-semibold text-foreground">Feature name:</span> {selectedFeature.title}
                                </div>
                            )}
                            {activeFeature && (
                                <div>
                                    <span className="font-semibold text-foreground">Active prompt:</span> {activeFeature}
                                </div>
                            )}
                            <div>
                                <span className="font-semibold text-foreground">Derived uncertainties:</span>{" "}
                                {pipelineContext.uncertainties.length
                                    ? pipelineContext.uncertainties.join(" • ")
                                    : "Pending pipeline insights"}
                            </div>
                            <div>
                                <span className="font-semibold text-foreground">Customer needs:</span>{" "}
                                {pipelineContext.customerNeeds.length
                                    ? pipelineContext.customerNeeds.join(" • ")
                                    : "Generated once the pipeline runs"}
                            </div>
                            <div>
                                <span className="font-semibold text-foreground">Business goals:</span>{" "}
                                {pipelineContext.businessGoals.length
                                    ? pipelineContext.businessGoals.join(" • ")
                                    : "Generated once the pipeline runs"}
                            </div>
                        </div>
                    )}
                </div>
                <div className="absolute flex flex-row items-end bottom-7 right-4 min-w-1/4 justify-end bg-card border-border border-4 bg-opacity-60 text-foreground px-4 py-3 rounded-md z-10 pointer-events-none select-none text-sm">
                    <div className="flex flex-col w-full gap-1">
                        <div className="flex flex-row items-center gap-2">
                            <Input className="w-full" placeholder="Global agent search (coming soon)" />
                            <Button variant="outline" className="pointer-events-auto" disabled>
                                <ArrowUpIcon className="font-bold" />
                            </Button>
                        </div>
                        {(selectedFeature || activeFeature) && (
                            <div className="flex justify-end text-xs text-muted-foreground">
                                Active feature: {selectedFeature?.title ?? activeFeature}
                            </div>
                        )}
                        <div className="flex justify-end text-xs text-muted-foreground">
                            {discoveredCount} agent response{discoveredCount === 1 ? "" : "s"} captured
                        </div>
                    </div>
                </div>
            </ReactFlow>
        </div>
    );
}
