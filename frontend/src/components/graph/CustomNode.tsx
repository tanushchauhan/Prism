import undiscoveredGif from "@/assets/undiscovered.gif";
import ConqueredIcon from "@/assets/conquered.svg";
import StartIcon from "@/assets/start.svg";
import EndIcon from "@/assets/end.svg";
import IslandIcon from "@/assets/island.svg";
import { useMemo, useState, type ChangeEvent } from "react";
import { GitMerge, Loader2, PencilIcon, SendIcon } from "lucide-react";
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

type CustomNodeStatus = "approved" | "needs work" | "not approved";

type CustomNodeData = {
    label: string;
    description: string;
    workflow: string;
    focus: string;
    nodeType: string;
    status?: CustomNodeStatus;
    agentId: string;
    onSend?: (agentId: string, prompt: string) => Promise<void> | void;
    result?: {
        output: unknown;
        raw: string;
        agent_label: string;
        workflow: string;
    };
    isLoading?: boolean;
    inputInstructions?: string;
    inputExample?: Record<string, unknown>;
    readOnly?: boolean;
    isDynamic?: boolean;
    titleOverride?: string;
    branchCount?: number;
    onConvergeBranches?: (agentId: string) => Promise<void> | void;
    isConvergingBranches?: boolean;
    availableStatuses?: CustomNodeStatus[];
    onStatusChange?: (status: CustomNodeStatus) => void;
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
        status,
        description,
        workflow,
        focus,
        agentId,
        onSend,
        result,
        isLoading,
        inputInstructions,
        readOnly = false,
        titleOverride,
        branchCount = 0,
        onConvergeBranches,
        isConvergingBranches = false,
        availableStatuses = ["approved", "needs work", "not approved"],
        onStatusChange,
    } = data;

    const [hovered, setHovered] = useState(false);
    const [open, setOpen] = useState(false);
    const [message, setMessage] = useState("");

    const size = 140;
    const NODE_TYPE_STATUS_MAP: Record<string, CustomNodeData["status"]> = {
        conquered: "approved",
        undiscovered: "needs work",
        island: "not approved",
    };
    const derivedStatus = status ?? NODE_TYPE_STATUS_MAP[nodeType];
    const statusStyles: Record<CustomNodeStatus, string> = {
        approved:
            "bg-emerald-500/15 text-emerald-200 border border-emerald-400/40 shadow-[0_0_12px_rgba(16,185,129,0.25)]",
        "needs work":
            "bg-amber-500/15 text-amber-200 border border-amber-400/40 shadow-[0_0_12px_rgba(251,191,36,0.25)]",
        "not approved":
            "bg-rose-500/15 text-rose-200 border border-rose-400/40 shadow-[0_0_12px_rgba(244,63,94,0.25)]",
    };
    const statusLabel = derivedStatus
        ? derivedStatus
              .split(" ")
              .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
              .join(" ")
        : undefined;
    const displayLabel = titleOverride ?? label;
    const formattedOutput = useMemo(() => {
        if (!result) {
            return "";
        }
        try {
            return JSON.stringify(result.output, null, 2);
        } catch (error) {
            console.warn("Unable to format agent output", error);
            return String(result.output ?? "");
        }
    }, [result]);

    const promptExamples: Record<string, string> = {
        brainstorm: "e.g. \"Explore directions for enterprise compliance teams\"",
        "market-sizing": "e.g. \"Size this for mid-market universities with 20k students\"",
        "scenario-planning": "e.g. \"Consider slow LMS adoption and budget cuts\"",
        "alignment-mapper": "e.g. \"Prioritize retention goals over acquisition\"",
        "story-refinement": "e.g. \"Tighten the story for advisor dashboards and edge cases\"",
        "backlog-prioritization": "e.g. \"Focus the backlog on churn-reducing work\"",
        "competitor-analysis": "e.g. \"Compare us vs Notion and Microsoft Loop\"",
        "industry-trends": "e.g. \"Cluster AI-in-education headlines and risks\"",
        "test-case-generator": "e.g. \"Cover sync conflicts and offline users\"",
        "design-iteration": "e.g. \"Incorporate feedback about color contrast\"",
        "gtm-strategy": "e.g. \"Plan launch messaging for Fall semester\"",
        "release-notes": "e.g. \"Summarize the Canvas sync and bug fixes\"",
        "stakeholder-communication": "e.g. \"Executive update on pilot status and risks\"",
    };
    const promptHint = promptExamples[agentId] ?? "Share concerns, constraints, or new ideas in plain language.";

    const handleStatusSelect = (event: ChangeEvent<HTMLSelectElement>) => {
        if (!onStatusChange) {
            return;
        }
        const next = event.target.value as CustomNodeStatus;
        if (!next) {
            return;
        }
        onStatusChange(next);
    };

    const handleSend = async () => {
        if (!onSend || !agentId || !message.trim()) {
            return;
        }
        await onSend(agentId, message.trim());
        setMessage("");
    };

    const handleConvergeBranches = () => {
        if (!onConvergeBranches || !agentId) {
            return;
        }
        onConvergeBranches(agentId);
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
                                    height: size,
                                    borderRadius: 12,
                                    background: "transparent",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    position: "relative",
                                }}
                            >
                                {!readOnly && hovered && (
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
                            <div className="text-center text-base font-medium">{displayLabel}</div>
                            <Separator />
                            <div className="text-xs uppercase tracking-wide text-muted-foreground">
                                {workflow}
                            </div>
                            <div className="text-sm text-foreground/80">{description}</div>
                            <div className="text-xs text-muted-foreground">Focus: {focus}</div>
                        </div>
                    </TooltipContent>
                </Tooltip>

                <DialogContent className="text-white max-h-[85vh] overflow-y-auto">
                    <DialogHeader>
                        <DialogTitle>{displayLabel}</DialogTitle>
                        <div className="text-xs uppercase tracking-wide text-muted-foreground">
                            {workflow}
                        </div>
                    </DialogHeader>
                    <DialogDescription>
                        <div className="text-sm mb-4 text-foreground">
                            {readOnly
                                ? "Snapshot of this agent's output. Use the parent agent to regenerate or refine it."
                                : "Share your thoughts in plain language. The agent will translate them into the structured helper to evolve the plan."}
                        </div>
                        {!readOnly && inputInstructions && (
                            <div className="mb-3 text-xs text-muted-foreground whitespace-pre-wrap break-words">
                                {inputInstructions}
                            </div>
                        )}
                        {!readOnly && branchCount > 0 && onConvergeBranches && (
                            <div className="mb-4 space-y-2 rounded-md border border-border/60 bg-muted/30 p-3 text-xs text-muted-foreground">
                                <div className="flex items-center justify-between text-foreground">
                                    <span className="text-sm font-semibold">Branch explorations ready</span>
                                    <span className="text-xs">{branchCount}</span>
                                </div>
                                <div>
                                    Merge these explorations to refresh the core {label.toLowerCase()} output.
                                </div>
                                <div className="text-[11px] font-medium text-rose-200/80">
                                    Converging will fold insights into the parent node and delete the child branches.
                                </div>
                                <Button
                                    variant="secondary"
                                    size="sm"
                                    className="flex items-center gap-2"
                                    onClick={handleConvergeBranches}
                                    disabled={isConvergingBranches}
                                >
                                    {isConvergingBranches ? (
                                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                    ) : (
                                        <GitMerge className="h-3.5 w-3.5" />
                                    )}
                                    <span>Converge Branches</span>
                                </Button>
                            </div>
                        )}
                        {availableStatuses.length > 0 && (
                            <div className="mb-4 space-y-1">
                                <div className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                                    Node status
                                </div>
                                <select
                                    className="w-full rounded-md border border-border bg-background/60 p-2 text-sm text-foreground"
                                    value={derivedStatus ?? ""}
                                    onChange={handleStatusSelect}
                                    disabled={!onStatusChange}
                                >
                                    {!derivedStatus && <option value="">Select status</option>}
                                    {availableStatuses.map((option) => (
                                        <option key={option} value={option}>
                                            {option
                                                .split(" ")
                                                .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
                                                .join(" ")}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        )}
                        {!readOnly && (
                            <Textarea
                                className="w-full"
                                placeholder={promptHint}
                                rows={4}
                                value={message}
                                onChange={(event) => setMessage(event.target.value)}
                                disabled={isLoading}
                            />
                        )}
                        {result ? (
                            <div className="mt-6 space-y-4 text-left">
                                <div>
                                    <h4 className="text-sm font-semibold text-foreground">Structured Output</h4>
                                    <pre className="text-xs bg-muted text-muted-foreground rounded-md p-3 overflow-auto max-h-64 whitespace-pre-wrap break-words">
                                        {formattedOutput}
                                    </pre>
                                </div>
                                <div>
                                    <h4 className="text-xs font-semibold text-muted-foreground uppercase">Raw Model Text</h4>
                                    <pre className="text-xs bg-muted text-muted-foreground rounded-md p-2 overflow-auto max-h-48 whitespace-pre-wrap break-words opacity-80">
                                        {result.raw}
                                    </pre>
                                </div>
                            </div>
                        ) : (
                            <div className="mt-6 text-xs text-muted-foreground">
                                Share a prompt to capture this agent's structured response.
                            </div>
                        )}
                    </DialogDescription>
                    <DialogFooter>
                        {!readOnly && (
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
                        )}
                        <DialogClose asChild>
                            <Button variant="outline">Close</Button>
                        </DialogClose>
                    </DialogFooter>
                </DialogContent>
            </Dialog>

            {derivedStatus && statusLabel && (
                <div className="mt-2">
                    <span
                        className={`inline-flex items-center justify-center rounded-full px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide ${statusStyles[derivedStatus]}`}
                    >
                        {statusLabel}
                    </span>
                </div>
            )}

            <div className="text-sm font-medium text-center mt-2 text-foreground">
                {displayLabel}
            </div>
            {!readOnly && branchCount > 0 && (
                <div className="text-xs text-amber-300 mt-1 text-center">
                    {branchCount} branch{branchCount === 1 ? "" : "es"} awaiting convergence
                </div>
            )}

            <Handle
                type="source"
                position={Position.Bottom}
                style={{ background: "transparent", bottom: -6 }}
            />
        </div>
    );
}
