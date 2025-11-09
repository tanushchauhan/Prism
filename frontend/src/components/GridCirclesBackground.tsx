type Props = {
    color?: string; // circle color
    gap?: number; // grid gap in px
    size?: number; // circle radius in px
};

export default function GridCirclesBackground({
    color = "rgba(255,255,255,0.03)",
    gap = 56,
    size = 3,
}: Props) {
    const bg = `radial-gradient(circle, ${color} ${size}px, transparent ${
        size + 1
    }px)`;

    return (
        <div
            aria-hidden
            style={{
                position: "absolute",
                inset: 0,
                zIndex: 1,
                pointerEvents: "none",
                backgroundImage: bg,
                backgroundSize: `${gap}px ${gap}px`,
                backgroundPosition: "0 0",
                opacity: 1,
            }}
        />
    );
}
