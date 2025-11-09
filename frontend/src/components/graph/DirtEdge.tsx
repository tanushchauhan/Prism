function quadPath(sx: number, sy: number, tx: number, ty: number) {
    const mx = (sx + tx) / 2;
    return `M ${sx},${sy} C ${mx},${sy} ${mx},${ty} ${tx},${ty}`;
}

// cubic bezier point (p0,p1,p2,p3) where p1/p2 are the two control points
function cubicPoint(t: number, p0: number, p1: number, p2: number, p3: number) {
    const u = 1 - t;
    return (
        u * u * u * p0 +
        3 * u * u * t * p1 +
        3 * u * t * t * p2 +
        t * t * t * p3
    );
}

function cubicTangent(
    t: number,
    p0: number,
    p1: number,
    p2: number,
    p3: number
) {
    const u = 1 - t;
    // derivative of cubic bezier
    return (
        3 * u * u * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * t * t * (p3 - p2)
    );
}

function hashStringToSeed(s: string) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i++) {
        h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0;
    }
    return h;
}

// simple seeded LCG
function seededRng(seed: number) {
    let s = seed >>> 0;
    return () => {
        s = (Math.imul(1664525, s) + 1013904223) >>> 0;
        return s / 4294967296;
    };
}

export default function DirtEdge(props: any) {
    const {
        id,
        sourceX: sx,
        sourceY: sy,
        targetX: tx,
        targetY: ty,
        markerEnd,
    } = props;

    // control points for the smooth cubic used earlier
    const mx = ((sx as number) + (tx as number)) / 2;
    // cubic points
    const p0 = { x: sx as number, y: sy as number };
    const p1 = { x: mx, y: sy as number };
    const p2 = { x: mx, y: ty as number };
    const p3 = { x: tx as number, y: ty as number };

    const d = quadPath(p0.x, p0.y, p3.x, p3.y);

    // estimate straight-line distance and derive number of stones
    const dx = p3.x - p0.x;
    const dy = p3.y - p0.y;
    const dist = Math.hypot(dx, dy);
    const numStones = Math.max(4, Math.min(24, Math.floor(dist / 36)));

    const seed = hashStringToSeed(String(id || "edge"));
    const rand = seededRng(seed);

    const stoneColors = ["#7c6f61", "#8a7b6a", "#5f6962", "#9b8f83", "#6b5f52"];

    const stones: Array<{
        x: number;
        y: number;
        w: number;
        h: number;
        angle: number;
        color: string;
    }> = [];

    for (let i = 0; i < numStones; i++) {
        // distribute along t with small jitter
        const baseT = (i + 0.5) / numStones;
        const t = Math.min(1, Math.max(0, baseT + (rand() - 0.5) * 0.12));
        const x = cubicPoint(t, p0.x, p1.x, p2.x, p3.x);
        const y = cubicPoint(t, p0.y, p1.y, p2.y, p3.y);

        // tangent to derive angle (orient stones towards direction) with small jitter
        const txn = cubicTangent(t, p0.x, p1.x, p2.x, p3.x);
        const tyn = cubicTangent(t, p0.y, p1.y, p2.y, p3.y);
        const baseAngle = (Math.atan2(tyn, txn) * 180) / Math.PI;
        const angle = baseAngle + (rand() - 0.5) * 10; // ±5–10° jitter

        // narrower size variation; stones are oblong (longer along tangent)
        const w = 12 + Math.floor(rand() * 8); // width ~12-19
        const h = Math.max(4, Math.round(w * (0.45 + rand() * 0.2))); // height ~45-65% of width

        // smaller perpendicular offset for a tighter path
        const norm = Math.hypot(txn, tyn) || 1;
        const nx = -tyn / norm;
        const ny = txn / norm;
        const off = (rand() - 0.5) * Math.min(8, dist / 30);

        stones.push({
            x: x + nx * off,
            y: y + ny * off,
            w,
            h,
            angle,
            color: stoneColors[Math.floor(rand() * stoneColors.length)],
        });
    }

    // choose a single dirt color per-edge (seeded) and draw a uniform rectangular-ish band under the stones
    const dirtColors = ["#6b4f38", "#7a5d44", "#5d4736", "#6f553f"];
    const dirtColor = dirtColors[Math.floor(rand() * dirtColors.length)];
    const pathWidth = 20; // constant band width (no variation along the edge)

    return (
        <g>
            {/* rectangular dirt band under stones (uniform width, color varies per-edge) */}
            <path
                d={d}
                stroke={dirtColor}
                strokeWidth={pathWidth}
                strokeLinecap="butt"
                strokeLinejoin="miter"
                opacity={0.95}
                fill="none"
            />

            {/* stones placed along the curve */}
            {stones.map((s, idx) => (
                <g
                    key={`${id}-stone-${idx}`}
                    transform={`translate(${s.x}, ${s.y}) rotate(${s.angle})`}
                >
                    <ellipse
                        cx={0}
                        cy={0}
                        rx={s.w / 2}
                        ry={s.h / 2}
                        fill={s.color}
                    />
                    {/* small highlight */}
                    <ellipse
                        cx={-s.w * 0.15}
                        cy={-s.h * 0.25}
                        rx={s.w * 0.22}
                        ry={s.h * 0.18}
                        fill="#ffffff"
                        opacity={0.08}
                    />
                </g>
            ))}

            {/* attach marker if requested (invisible path used only to place marker) */}
            {markerEnd ? (
                <>
                    <defs>
                        <marker
                            id={`${id}-m`}
                            markerWidth="10"
                            markerHeight="10"
                            refX="6"
                            refY="5"
                            orient="auto"
                        >
                            <path d="M0,0 L10,5 L0,10 z" fill="#6b4226" />
                        </marker>
                    </defs>
                    <path
                        d={d}
                        fill="none"
                        stroke="none"
                        markerEnd={`url(#${id}-m)`}
                    />
                </>
            ) : null}
        </g>
    );
}
