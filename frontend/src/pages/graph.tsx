import { useCallback, useEffect, useMemo, useState } from "react";
import {
    ReactFlow,
    addEdge,
    applyEdgeChanges,
    applyNodeChanges,
    Controls,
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
import { ArrowUpIcon } from "lucide-react";
import { Input } from "@/components/ui/input";

type AgentNodeResponse = {
    id: string;
    label: string;
    description: string;
    workflow: string;
    node_type: "start" | "end" | "conquered" | "undiscovered" | "island";
    focus: string;
    position: { x: number; y: number };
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
    summary: string;
    insights: string[];
    recommended_actions: string[];
};

type AgentResultMap = Record<string, AgentQueryResponse>;

type AgentLoadingMap = Record<string, boolean>;

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export default function GraphPage() {
    const [catalogNodes, setCatalogNodes] = useState<AgentNodeResponse[]>([]);
    const [catalogEdges, setCatalogEdges] = useState<AgentEdgeResponse[]>([]);
    const [nodes, setNodes] = useState<Node[]>([]);
    const [edges, setEdges] = useState<Edge[]>([]);
    const [agentResults, setAgentResults] = useState<AgentResultMap>({});
    const [agentLoading, setAgentLoading] = useState<AgentLoadingMap>({});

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

    const handleAgentQuery = useCallback(async (agentId: string, prompt: string) => {
        setAgentLoading((prev) => ({ ...prev, [agentId]: true }));
        try {
            const response = await fetch(`${API_BASE_URL}/v1/agents/query`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ agent_id: agentId, prompt }),
            });

            if (!response.ok) {
                throw new Error(`Agent query failed: ${response.status}`);
            }

            const data: AgentQueryResponse = await response.json();
            setAgentResults((prev) => ({ ...prev, [agentId]: data }));
        } catch (error) {
            console.error("Failed to query agent", error);
        } finally {
            setAgentLoading((prev) => ({ ...prev, [agentId]: false }));
        }
    }, []);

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
        setNodes((current) =>
            catalogNodes.map((node) => {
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
                        nodeType: node.node_type,
                        agentId: node.id,
                        onSend: handleAgentQuery,
                        result: agentResults[node.id],
                        isLoading: agentLoading[node.id] ?? false,
                    },
                } satisfies Node;
            })
        );
    }, [catalogNodes, handleAgentQuery, agentResults, agentLoading]);

    useEffect(() => {
        setEdges(
            catalogEdges.map((edge) => ({
                id: edge.id,
                source: edge.source,
                target: edge.target,
                type: "dirt",
                data: edge.label ? { label: edge.label } : undefined,
            }))
        );
    }, [catalogEdges]);

    const discoveredCount = useMemo(
        () => Object.keys(agentResults).length,
        [agentResults]
    );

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
                <Controls />
                <div className="absolute flex flex-row items-end bottom-7 right-4 min-w-1/4 justify-end bg-card border-border border-4 bg-opacity-60 text-foreground px-4 py-3 rounded-md z-10 pointer-events-none select-none text-sm">
                    <div className="flex flex-col w-full gap-1">
                        <div className="flex flex-row items-center gap-2">
                            <Input className="w-full" placeholder="Global agent search (coming soon)" />
                            <Button variant="outline" className="pointer-events-auto" disabled>
                                <ArrowUpIcon className="font-bold" />
                            </Button>
                        </div>
                        <div className="flex justify-end text-xs text-muted-foreground">
                            {discoveredCount} agent response{discoveredCount === 1 ? "" : "s"} captured
                        </div>
                    </div>
                </div>
            </ReactFlow>
        </div>
    );
}
