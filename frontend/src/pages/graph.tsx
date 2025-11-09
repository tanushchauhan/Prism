import { useCallback } from "react";
import {
    ReactFlow,
    useNodesState,
    useEdgesState,
    addEdge,
    Controls,
    MarkerType,
    type Node,
    type Edge,
} from "@xyflow/react";
import DirtEdge from "@/components/graph/DirtEdge";
import XYCavernBackground from "@/components/graph/XYCavernBackground";

import "@xyflow/react/dist/style.css";

const initialNodes: Node[] = [
    {
        id: "1",
        position: { x: 450, y: 50 },
        data: { label: "Initial Problem Prompt" },
        type: "input",
    },
    {
        id: "2",
        position: { x: 450, y: 150 },
        data: { label: "Problem Validation Orchestrator" },
    },
    {
        id: "3",
        position: { x: 150, y: 275 },
        data: { label: "Customer Insight Node" },
    },
    {
        id: "4",
        position: { x: 350, y: 275 },
        data: { label: "Market & Competitor Insight Node" },
    },
    {
        id: "5",
        position: { x: 550, y: 275 },
        data: { label: "Business Impact Node" },
    },
    {
        id: "6",
        position: { x: 750, y: 275 },
        data: { label: "Internal Alignment Node" },
    },
    {
        id: "7",
        position: { x: 450, y: 450 },
        data: { label: "Consolidation Node - Final Problem Definition" },
        type: "output",
    },
];

const initialEdges: Edge[] = [
    {
        id: "e1-2",
        source: "1",
        target: "2",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    {
        id: "e2-3",
        source: "2",
        target: "3",
        type: "dirt",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    { id: "e2-4", source: "2", target: "4", type: "dirt" },
    { id: "e2-5", source: "2", target: "5", type: "dirt" },
    { id: "e2-6", source: "2", target: "6", type: "dirt" },
    {
        id: "e3-7",
        source: "3",
        target: "7",
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    {
        id: "e4-7",
        source: "4",
        target: "7",
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    {
        id: "e5-7",
        source: "5",
        target: "7",
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    {
        id: "e6-7",
        source: "6",
        target: "7",
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
    },
    {
        id: "e7-1",
        source: "7",
        target: "1",
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
        label: "Refine",
    },
];

export default function GraphPage() {
    const [nodes, , onNodesChange] = useNodesState(initialNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

    const onConnect = useCallback(
        (params: any) => setEdges((eds) => addEdge(params, eds)),
        [setEdges]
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
            >
                <XYCavernBackground seed="graph-cavern" />
                <Controls />
            </ReactFlow>
        </div>
    );
}
