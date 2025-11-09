import React from "react";

function hashStringToSeed(s: string) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i++) {
        h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0;
    }
    return h;
}

function seededRng(seed: number) {
    let s = seed >>> 0;
    return () => {
        s = (Math.imul(1664525, s) + 1013904223) >>> 0;
        return s / 4294967296;
    };
}

/**
 * XYCavernBackground
 * Renders a large cavern-style SVG background with scattered trees (upright and fallen)
 * and stones. The layout is seeded so it is stable between renders and safe to use
 * as a ReactFlow child (pointer-events: none).
 */
export default function XYCavernBackground({
    seed = "xy-cavern",
}: {
    seed?: string;
}) {
    const s = hashStringToSeed(seed);
    const rand = seededRng(s);

    // generate tree + stone positions in normalized coordinates (0..1)
    const trees = Array.from({ length: 18 }).map((_, i) => {
        const x = rand();
        const y = 0.45 + rand() * 0.45; // lower half
        const scale = 0.6 + rand() * 1.0;
        const fallen = rand() < 0.28; // some are fallen logs
        const rot = fallen ? rand() * 140 - 70 : rand() * 20 - 10; // fallen have larger rotation
        return { x, y, scale, fallen, rot, idx: i };
    });

    const stones = Array.from({ length: 28 }).map((_, i) => ({
        x: rand(),
        y: 0.6 + rand() * 0.35,
        r: 4 + Math.floor(rand() * 12),
        idx: i,
    }));

    return (
        <div
            style={{
                position: "absolute",
                inset: 0,
                zIndex: 0,
                pointerEvents: "none",
            }}
        >
            <svg
                viewBox="0 0 1200 800"
                preserveAspectRatio="xMidYMid slice"
                style={{ width: "100%", height: "100%" }}
                xmlns="http://www.w3.org/2000/svg"
            >
                <defs>
                    <linearGradient
                        id="cavern-base"
                        x1="0"
                        x2="0"
                        y1="0"
                        y2="1"
                    >
                        <stop offset="0%" stopColor="#0b0f12" />
                        <stop offset="60%" stopColor="#0f1715" />
                        <stop offset="100%" stopColor="#0b0d0b" />
                    </linearGradient>
                    <radialGradient id="cavern-glow" cx="50%" cy="38%" r="60%">
                        <stop
                            offset="0%"
                            stopColor="#183127"
                            stopOpacity="0.6"
                        />
                        <stop
                            offset="100%"
                            stopColor="#000000"
                            stopOpacity="0"
                        />
                    </radialGradient>
                </defs>

                {/* base background */}
                <rect
                    x="0"
                    y="0"
                    width="1200"
                    height="800"
                    fill="url(#cavern-base)"
                />

                {/* cave ceiling shapes */}
                <path
                    d="M0,160 C160,90 380,120 600,130 C820,140 1040,90 1200,160 L1200,0 L0,0 Z"
                    fill="#07100e"
                    opacity="0.95"
                />
                <path
                    d="M0,220 C200,150 420,180 600,190 C780,200 1000,150 1200,220 L1200,0 L0,0 Z"
                    fill="#0b2018"
                    opacity="0.88"
                />

                {/* subtle glow */}
                <ellipse
                    cx="600"
                    cy="300"
                    rx="420"
                    ry="220"
                    fill="url(#cavern-glow)"
                />

                {/* stalactites */}
                {Array.from({ length: 14 }).map((_, i) => {
                    const cx = 40 + i * 80 + (rand() - 0.5) * 30;
                    const h = 30 + rand() * 120;
                    const w = 12 + rand() * 28;
                    return (
                        <path
                            key={`st-${i}`}
                            d={`M${cx - w},${80} L${cx},${80 - h} L${
                                cx + w
                            },${80} Z`}
                            fill="#06110f"
                            opacity={0.95}
                        />
                    );
                })}

                {/* mid-ground cave shapes */}
                <path
                    d="M0,420 C180,380 360,420 600,430 C840,440 1020,400 1200,420 L1200,800 L0,800 Z"
                    fill="#08120f"
                />

                {/* stones scattered on floor */}
                {stones.map((s) => (
                    <g
                        key={`stone-${s.idx}`}
                        transform={`translate(${Math.round(
                            s.x * 1200
                        )}, ${Math.round(s.y * 800)})`}
                    >
                        <ellipse
                            rx={s.r}
                            ry={Math.max(3, Math.round(s.r * 0.6))}
                            fill={`hsl(${30 + (s.idx % 5) * 10},20%,20%)`}
                            opacity={0.98}
                        />
                        <ellipse
                            rx={Math.max(1, Math.round(s.r * 0.35))}
                            ry={Math.max(1, Math.round(s.r * 0.2))}
                            cx={-s.r * 0.2}
                            cy={-s.r * 0.2}
                            fill="#fff"
                            opacity={0.06}
                        />
                    </g>
                ))}

                {/* trees upright and fallen */}
                {trees.map((t) => {
                    const px = Math.round(t.x * 1200);
                    const py = Math.round(t.y * 800);
                    const sCl = t.scale;
                    if (t.fallen) {
                        // fallen log - long rounded rect with small branches
                        const angle = t.rot;
                        return (
                            <g
                                key={`tree-${t.idx}`}
                                transform={`translate(${px}, ${py}) rotate(${angle}) scale(${sCl})`}
                            >
                                <rect
                                    x={-60}
                                    y={-6}
                                    width={120}
                                    height={12}
                                    rx={6}
                                    fill="#3b2a1f"
                                />
                                <rect
                                    x={-52}
                                    y={-4}
                                    width={10}
                                    height={6}
                                    rx={2}
                                    fill="#5a3f2e"
                                    transform="rotate(-12  -52  -4)"
                                />
                                <rect
                                    x={10}
                                    y={-4}
                                    width={10}
                                    height={6}
                                    rx={2}
                                    fill="#5a3f2e"
                                    transform="rotate(10  10  -4)"
                                />
                                <ellipse
                                    cx={-20}
                                    cy={-2}
                                    rx={10}
                                    ry={4}
                                    fill="#2a2219"
                                    opacity={0.12}
                                />
                            </g>
                        );
                    }

                    // upright tree - trunk + layered foliage
                    const angle = t.rot;
                    return (
                        <g
                            key={`tree-${t.idx}`}
                            transform={`translate(${px}, ${py}) rotate(${angle}) scale(${sCl})`}
                        >
                            <rect
                                x={-6}
                                y={0}
                                width={12}
                                height={48}
                                rx={3}
                                fill="#2e2218"
                            />
                            <path d="M0,-24 L-36,6 L36,6 Z" fill="#143827" />
                            <path d="M0,-10 L-28,20 L28,20 Z" fill="#18462f" />
                            <path d="M0,4 L-20,36 L20,36 Z" fill="#234735" />
                        </g>
                    );
                })}

                {/* fore ground floor */}
                <path
                    d="M0,700 C160,660 360,700 600,700 C840,700 1040,660 1200,700 L1200,800 L0,800 Z"
                    fill="#060806"
                />
            </svg>
        </div>
    );
}
