import * as React from "react";
import {
    Cpu,
    Database,
    Zap,
    Activity,
    GitBranch,
    Cloud,
    Star,
} from "lucide-react";

const ICONS = [Cpu, Database, Zap, Activity, GitBranch, Cloud, Star];

export default function FloatingIconsBackground({
    count = 18,
}: {
    count?: number;
}) {
    const items = React.useMemo(() => {
        // Place icons in a grid-like, normalized distribution to avoid edge-clipping
        const out: Array<{
            left: string;
            top: string;
            size: number;
            Icon: any;
            duration: number;
            delay: number;
        }> = [];

        // Choose grid dimensions roughly square
        const cols = Math.ceil(Math.sqrt(count));
        const rows = Math.ceil(count / cols);

        let idx = 0;
        for (let r = 0; r < rows; r++) {
            for (let c = 0; c < cols; c++) {
                if (idx >= count) break;

                // cell center position in normalized [0,1]
                const cx = (c + 0.5) / cols;
                const cy = (r + 0.5) / rows;

                // jitter within cell but avoid going outside cell bounds (max +/-30% of cell)
                const jitterX = ((Math.random() - 0.5) * 0.6) / cols; // fraction of whole width
                const jitterY = ((Math.random() - 0.5) * 0.6) / rows;

                // final normalized positions clipped to safe margins (avoid absolute edges)
                const safeLeft = Math.min(0.95, Math.max(0.05, cx + jitterX));
                const safeTop = Math.min(0.95, Math.max(0.05, cy + jitterY));

                const left = `${Math.round(safeLeft * 100)}%`;
                const top = `${Math.round(safeTop * 100)}%`;

                const size = 12 + Math.round(Math.random() * 22); // px (slightly smaller baseline)
                const Icon = ICONS[idx % ICONS.length];
                const duration = 5 + Math.random() * 7;
                const delay = Math.random() * 4;
                out.push({ left, top, size, Icon, duration, delay });

                idx++;
            }
        }

        return out;
    }, [count]);

    return (
        <div className="absolute inset-0 z-1 pointer-events-none">
            {/* floating icons container - pointer-events none to let most clicks through; icons individually accept hover */}
            {items.map((it, idx) => {
                const Icon = it.Icon;
                return (
                    <div
                        key={idx}
                        style={{ left: it.left, top: it.top }}
                        className="absolute transform -translate-x-1/2 -translate-y-1/2 pointer-events-auto"
                    >
                        <div
                            className="text-muted-foreground hover:text-foreground transition-colors"
                            style={{
                                width: it.size,
                                height: it.size,
                                display: "inline-block",
                                animation: `float ${it.duration}s ease-in-out ${it.delay}s infinite`,
                            }}
                        >
                            <Icon
                                strokeWidth={1.6}
                                className="w-full h-full stroke-current"
                            />
                        </div>
                    </div>
                );
            })}

            <style>{`
                @keyframes float {
                    0% { transform: translateY(0) translateX(0); }
                    50% { transform: translateY(-8px) translateX(2px); }
                    100% { transform: translateY(0) translateX(0); }
                }
            `}</style>
        </div>
    );
}
