import undiscoveredGif from "@/assets/undiscovered.gif";
import ConqueredIcon from "@/assets/conquered.svg";
import StartIcon from "@/assets/start.svg";
import EndIcon from "@/assets/end.svg";
import IslandIcon from "@/assets/island.svg";
import { useMemo, useState } from "react";
import { Loader2, PencilIcon, SendIcon } from "lucide-react";
import {
    Tooltip,
    TooltipContent,
    TooltipTrigger,
} from "@/components/ui/tooltip";
import {
    Dialog,
    DialogTrigger,
    DialogContent,
    DialogHeader,
    DialogTitle,
    DialogDescription,
    DialogFooter,
    DialogClose,
} from "@/components/ui/dialog";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";
import { Handle, Position } from "@xyflow/react";
import { Button } from "../ui/button";

type AgentResult = {
    summary: string;
    insights: string[];
    recommended_actions: string[];
    agent_label: string;
    workflow: string;
};

type CustomNodeData = {
    label: string;
    description: string;
    workflow: string;
    focus: string;
    nodeType: string;
    agentId: string;
    onSend?: (agentId: string, prompt: string) => Promise<void> | void;
    result?: AgentResult;
    isLoading?: boolean;
};

type CustomNodeProps = {
    data: CustomNodeData;
};

function getNodeGraphic(nodeType: string, size: number) {
    if (nodeType === "undiscovered") {
        return (
            <img
                src={undiscoveredGif}
                alt="undiscovered"
                style={{ width: size / 1.5, height: size / 1.5, objectFit: "cover", borderRadius: 8 }}
            />
        );
    }
    if (nodeType === "conquered") {
        return (
            <img
                src={ConqueredIcon}
                alt="conquered"
                style={{ width: size / 1.5, height: size / 1.5, objectFit: "cover", borderRadius: 8 }}
            />
        );
    }
    if (nodeType === "start") {
        return (
            <img
                src={StartIcon}
                alt="start"
                style={{ width: size / 1.5, height: size / 1.5, objectFit: "cover", borderRadius: 8 }}
            />
        );
    }
    if (nodeType === "end") {
        return (
            <img
                src={EndIcon}
                alt="end"
                style={{ width: size / 1.5, height: size / 1.5, objectFit: "cover", borderRadius: 8 }}
            />
        );
    }
    if (nodeType === "island") {
        return (
            <img
                src={IslandIcon}
                alt="island"
                style={{ width: size / 1.5, height: size / 1.5, objectFit: "cover", borderRadius: 8 }}
            />
        );
    }

    return (
        <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden>
            <circle cx="32" cy="32" r="30" fill="#37513f" stroke="#4f6f56" strokeWidth="2" />
            <g transform="translate(8,8) scale(0.75)" fill="#bfe3c9">
                <path d="M22 6c-3 0-5 2-5 5s2 5 5 5 5-2 5-5-2-5-5-5z" />
                <rect x="6" y="22" width="28" height="6" rx="3" />
            </g>
        </svg>
    );
}

export default function CustomNode({ data }: CustomNodeProps) {
    const {
        label = "",
        nodeType = "default",
        description,
        workflow,
        focus,
        agentId,
        onSend,
        result,
        isLoading,
    } = data;

    const [hovered, setHovered] = useState(false);
    const [open, setOpen] = useState(false);
    const [message, setMessage] = useState("");

    const size = 140;

    const insights = useMemo(() => result?.insights ?? [], [result?.insights]);
    const recommendations = useMemo(
        () => result?.recommended_actions ?? [],
        [result?.recommended_actions]
    );

    const handleSend = async () => {
        if (!onSend || !agentId || !message.trim()) {
            return;
        }
        await onSend(agentId, message.trim());
        setMessage("");
    };

    const handleOpenChange = (value: boolean) => {
        setOpen(value);
        if (!value) {
            setMessage("");
        }
    };

    return (
        <div
            style={{
                width: 160,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                pointerEvents: "auto",
            }}
        >
            <Handle
                type="target"
                position={Position.Top}
                style={{ background: "transparent", top: -6 }}
            />

            <Dialog open={open} onOpenChange={handleOpenChange}>
                <Tooltip>
                    <TooltipTrigger asChild>
                        <DialogTrigger asChild>
                            <div
                                onMouseEnter={() => setHovered(true)}
                                onMouseLeave={() => setHovered(false)}
                                style={{
                                    width: 140,
                                    height: 92,
                                    borderRadius: 12,
                                    background: "transparent",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    position: "relative",
                                }}
                            >
                                {hovered && (
                                    <div
                                        style={{
                                            position: "absolute",
                                            top: 6,
                                            right: 6,
                                            width: 28,
                                            height: 28,
                                            borderRadius: 6,
                                            background: "rgba(0,0,0,0.5)",
                                            display: "flex",
                                            alignItems: "center",
                                            justifyContent: "center",
                                            boxShadow: "0 4px 10px rgba(0,0,0,0.4)",
                                            pointerEvents: "auto",
                                        }}
                                    >
                                        <PencilIcon size={14} color="#ffffff" />
                                    </div>
                                )}
                                {getNodeGraphic(nodeType, size)}
                            </div>
                        </DialogTrigger>
                    </TooltipTrigger>
                    <TooltipContent>
                        <div className="flex flex-col gap-y-2 max-w-72">
                            <div className="text-center text-base font-medium">{label}</div>
                            <Separator />
                            <div className="text-xs uppercase tracking-wide text-muted-foreground">
                                {workflow}
                            </div>
                            <div className="text-sm text-foreground/80">{description}</div>
                            <div className="text-xs text-muted-foreground">Focus: {focus}</div>
                        </div>
                    </TooltipContent>
                </Tooltip>

                <DialogContent className="text-white">
                    <DialogHeader>
                        <DialogTitle>{label}</DialogTitle>
                        <div className="text-xs uppercase tracking-wide text-muted-foreground">
                            {workflow}
                        </div>
                    </DialogHeader>
                    <DialogDescription>
                        <div className="text-sm mb-4 text-foreground">
                            Ask this agent for help. Describe the context or request you want it to work on.
                        </div>
                        <Textarea
                            className="w-full"
                            placeholder="Enter instructions or a question for the agent"
                            rows={4}
                            value={message}
                            onChange={(event) => setMessage(event.target.value)}
                            disabled={isLoading}
                        />
                        {result ? (
                            <div className="mt-6 space-y-4 text-left">
                                <div>
                                    <h4 className="text-sm font-semibold text-foreground">Summary</h4>
                                    <p className="text-sm text-muted-foreground">{result.summary}</p>
                                </div>
                                {insights.length > 0 && (
                                    <div>
                                        <h4 className="text-sm font-semibold text-foreground">Insights</h4>
                                        <ul className="text-sm text-muted-foreground list-disc list-inside space-y-1">
                                            {insights.map((item, index) => (
                                                <li key={`${agentId}-insight-${index}`}>{item}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                                {recommendations.length > 0 && (
                                    <div>
                                        <h4 className="text-sm font-semibold text-foreground">Next Actions</h4>
                                        <ul className="text-sm text-muted-foreground list-disc list-inside space-y-1">
                                            {recommendations.map((item, index) => (
                                                <li key={`${agentId}-action-${index}`}>{item}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                            </div>
                        ) : (
                            <div className="mt-6 text-xs text-muted-foreground">
                                Send a prompt to view the agent's response.
                            </div>
                        )}
                    </DialogDescription>
                    <DialogFooter>
                        <Button
                            onClick={handleSend}
                            disabled={isLoading || !message.trim()}
                            className="flex items-center"
                        >
                            {isLoading ? (
                                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            ) : (
                                <SendIcon size={16} className="mr-2" />
                            )}
                            Send To Agent
                        </Button>
                        <DialogClose asChild>
                            <Button variant="outline">Close</Button>
                        </DialogClose>
                    </DialogFooter>
                </DialogContent>
            </Dialog>

            <div className="text-sm font-medium text-center mt-2 text-foreground">
                {label}
            </div>

            <Handle
                type="source"
                position={Position.Bottom}
                style={{ background: "transparent", bottom: -6 }}
            />
        </div>
    );
}
