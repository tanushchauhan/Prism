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
import CustomNode from "@/components/graph/CustomNode";

import "@xyflow/react/dist/style.css";
import { Button } from "@/components/ui/button";
import { ArrowUpIcon, Icon } from "lucide-react";
import { Input } from "@/components/ui/input";

const initialNodes: Node[] = [
    {
        id: "1",
        position: { x: 450, y: 50 },
        data: {
            label: "Increase supply chain visibility",
            nodeType: "start",
        },
        type: "custom",
    },
    {
        id: "2",
        position: { x: 450, y: 150 },
        data: { label: "Problem Validation Orchestrator", nodeType: "island" },
        type: "custom",
    },
    {
        id: "3",
        position: { x: 150, y: 275 },
        data: { label: "Customer Insight Node", nodeType: "undiscovered" },
        type: "custom",
    },
    {
        id: "4",
        position: { x: 350, y: 275 },
        data: {
            label: "Market & Competitor Insight Node",
            nodeType: "undiscovered",
        },
        type: "custom",
    },
    {
        id: "5",
        position: { x: 550, y: 275 },
        data: { label: "Business Impact Node", nodeType: "conquered" },
        type: "custom",
    },
    {
        id: "6",
        position: { x: 750, y: 275 },
        data: { label: "Internal Alignment Node", nodeType: "conquered" },
        type: "custom",
    },
    {
        id: "7",
        position: { x: 450, y: 450 },
        data: {
            label: "Consolidation Node - Final Problem Definition",
            nodeType: "end",
        },
        type: "custom",
    },
];

const initialEdges: Edge[] = [
    {
        id: "e1-2",
        source: "1",
        target: "2",
        type: "dirt",
    },
    {
        id: "e2-3",
        source: "2",
        target: "3",
        type: "dirt",
    },
    { id: "e2-4", source: "2", target: "4", type: "dirt" },
    { id: "e2-5", source: "2", target: "5", type: "dirt" },
    { id: "e2-6", source: "2", target: "6", type: "dirt" },
    {
        id: "e3-7",
        source: "3",
        target: "7",
        type: "dirt",
    },
    {
        id: "e4-7",
        source: "4",
        target: "7",
        type: "dirt",
    },
    {
        id: "e5-7",
        source: "5",
        target: "7",
        type: "dirt",
    },
    {
        id: "e6-7",
        source: "6",
        target: "7",
        type: "dirt",
    },
    {
        id: "e7-1",
        source: "7",
        target: "1",
        type: "dirt",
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
                nodeTypes={{ custom: CustomNode }}
            >
                <XYCavernBackground seed="graph-cavern" />
                <Controls />
                <div className="absolute flex flex-row items-end bottom-7 right-4 min-w-1/4 justify-end bg-card border-border border-4 bg-opacity-50 text-foreground px-4 py-2 rounded-md z-10 pointer-events-none select-none text-sm">
                    <Input className="w-3/4" />
                    <Button variant="outline">
                        <ArrowUpIcon className="font-bold" />
                    </Button>
                </div>
            </ReactFlow>
        </div>
    );
}
