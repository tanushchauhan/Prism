import undiscoveredGif from "@/assets/undiscovered.gif";
import ConqueredIcon from "@/assets/conquered.svg";
import StartIcon from "@/assets/start.svg";
import EndIcon from "@/assets/end.svg";
import IslandIcon from "@/assets/island.svg";
import { useState } from "react";
import {
    OctagonXIcon,
    PencilIcon,
    SendIcon,
    StopCircleIcon,
} from "lucide-react";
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

// A lightweight custom node for the graph canvas.
// Props shape comes from the flow library; keep `any` to avoid typing friction.
import { Handle, Position } from "@xyflow/react";
import { Button } from "../ui/button";
export default function CustomNode(props: any) {
    const { data = {}, selected } = props;
    const { label = "", nodeType = "default", icon } = data;

    const [hovered, setHovered] = useState(false);

    const size = 140;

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
            {/* top input handle */}
            <Handle
                type="target"
                position={Position.Top}
                style={{ background: "transparent", top: -6 }}
            />

            {/* Visual body (Tooltip + Dialog trigger) */}
            <Dialog>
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
                                            boxShadow:
                                                "0 4px 10px rgba(0,0,0,0.4)",
                                            pointerEvents: "auto",
                                        }}
                                    >
                                        <PencilIcon size={14} color="#ffffff" />
                                    </div>
                                )}
                                {nodeType === "undiscovered" ? (
                                    <img
                                        src={undiscoveredGif}
                                        alt="undiscovered"
                                        style={{
                                            width: size / 1.5,
                                            height: size / 1.5,
                                            objectFit: "cover",
                                            borderRadius: 8,
                                        }}
                                    />
                                ) : nodeType === "conquered" ? (
                                    <img
                                        src={ConqueredIcon}
                                        alt="conquered"
                                        style={{
                                            width: size / 1.5,
                                            height: size / 1.5,
                                            objectFit: "cover",
                                            borderRadius: 8,
                                        }}
                                    />
                                ) : nodeType === "start" ? (
                                    <img
                                        src={StartIcon}
                                        alt="start"
                                        style={{
                                            width: size / 1.5,
                                            height: size / 1.5,
                                            objectFit: "cover",
                                            borderRadius: 8,
                                        }}
                                    />
                                ) : nodeType === "end" ? (
                                    <img
                                        src={EndIcon}
                                        alt="end"
                                        style={{
                                            width: size / 1.5,
                                            height: size / 1.5,
                                            objectFit: "cover",
                                            borderRadius: 8,
                                        }}
                                    />
                                ) : nodeType === "island" ? (
                                    <img
                                        src={IslandIcon}
                                        alt="island"
                                        style={{
                                            width: size / 1.5,
                                            height: size / 1.5,
                                            objectFit: "cover",
                                            borderRadius: 8,
                                        }}
                                    />
                                ) : icon ? (
                                    // if user passed an icon element
                                    <div style={{ width: size, height: size }}>
                                        {icon}
                                    </div>
                                ) : (
                                    <svg
                                        width={size}
                                        height={size}
                                        viewBox="0 0 64 64"
                                        aria-hidden
                                    >
                                        <circle
                                            cx="32"
                                            cy="32"
                                            r="30"
                                            fill="#37513f"
                                            stroke="#4f6f56"
                                            strokeWidth="2"
                                        />
                                        <g
                                            transform="translate(8,8) scale(0.75)"
                                            fill="#bfe3c9"
                                        >
                                            <path d="M22 6c-3 0-5 2-5 5s2 5 5 5 5-2 5-5-2-5-5-5z" />
                                            <rect
                                                x="6"
                                                y="22"
                                                width="28"
                                                height="6"
                                                rx="3"
                                            />
                                        </g>
                                    </svg>
                                )}
                            </div>
                        </DialogTrigger>
                    </TooltipTrigger>
                    <TooltipContent>
                        <div className="flex flex-col gap-y-2  max-w-70">
                            <div className="w-full text-center text-xl font-medium mt-2">
                                {label}
                            </div>
                            <Separator />
                            <div className="w-full text-sm font-medium">
                                Lorum ipsum dolor sit amet, consectetur
                                adipiscing elit. Sed do eiusmod tempor
                                incididunt ut labore et dolore magna aliqua.
                            </div>
                        </div>
                    </TooltipContent>
                </Tooltip>

                <DialogContent>
                    <DialogHeader className="text-white">
                        <DialogTitle>{label}</DialogTitle>
                    </DialogHeader>
                    <DialogDescription>
                        <div className="text-sm mb-4">
                            Enter details you want the agent to modify in this
                            node.
                        </div>
                        <Textarea
                            className="w-full"
                            placeholder="Enter details here..."
                            rows={4}
                        />
                    </DialogDescription>
                    <DialogFooter>
                        <Button>
                            <SendIcon size={16} className="mr-2" />
                            Send To Agent
                        </Button>
                        <DialogClose>
                            <Button variant="destructive">
                                <OctagonXIcon size={16} className="mr-2" />
                                Close
                            </Button>
                        </DialogClose>
                    </DialogFooter>
                </DialogContent>
            </Dialog>

            {/* Label on top */}
            <div className="text-sm font-medium text-center ">{label}</div>

            {/* bottom output handle */}
            <Handle
                type="source"
                position={Position.Bottom}
                style={{ background: "transparent", bottom: -6 }}
            />
        </div>
    );
}
