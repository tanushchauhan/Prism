import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
    "inline-flex items-center z-9 justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium transition-all disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg:not([class*='size-'])]:size-4 shrink-0 [&_svg]:shrink-0 outline-none focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[3px] aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 aria-invalid:border-destructive",
    {
        variants: {
            variant: {
                default:
                    "bg-primary text-primary-foreground hover:bg-primary/90",
                destructive:
                    "bg-destructive text-white hover:bg-destructive/90 focus-visible:ring-destructive/20 dark:focus-visible:ring-destructive/40 dark:bg-destructive/60",
                outline:
                    "border bg-background shadow-xs hover:bg-accent hover:text-accent-foreground dark:bg-input/30 dark:border-input dark:hover:bg-input/50",
                secondary:
                    "bg-secondary text-secondary-foreground hover:bg-secondary/80",
                ghost: "hover:bg-accent hover:text-accent-foreground dark:hover:bg-accent/50",
                link: "text-primary underline-offset-4 hover:underline",
            },
            size: {
                default: "h-9 px-4 py-2 has-[>svg]:px-3",
                sm: "h-8 rounded-md gap-1.5 px-3 has-[>svg]:px-2.5",
                lg: "h-10 rounded-md px-6 has-[>svg]:px-4",
                icon: "size-9",
                "icon-sm": "size-8",
                "icon-lg": "size-10",
            },
        },
        defaultVariants: {
            variant: "default",
            size: "default",
        },
    }
);

function Button({
    className,
    variant,
    size,
    asChild = false,
    ...props
}: React.ComponentProps<"button"> &
    VariantProps<typeof buttonVariants> & {
        asChild?: boolean;
    }) {
    const Comp = asChild ? Slot : "button";

    const [ripples, setRipples] = React.useState<
        Array<{ key: number; x: number; y: number; size: number }>
    >([]);
    const btnRef = React.useRef<HTMLElement | null>(null);
    const innerRef = React.useRef<HTMLSpanElement | null>(null);

    function BorderRadiusSync({
        outerRef,
        innerRef,
    }: {
        outerRef: React.RefObject<HTMLElement | null>;
        innerRef: React.RefObject<HTMLSpanElement | null>;
    }) {
        React.useEffect(() => {
            const outer = outerRef.current;
            const inner = innerRef.current;
            if (outer && inner) {
                const style = window.getComputedStyle(outer);
                inner.style.borderRadius = style.borderRadius || "0px";
            }
        }, [outerRef, innerRef]);
        return null;
    }

    // cleanup timeouts
    React.useEffect(() => {
        return () => setRipples([]);
    }, []);

    const createRipple = (clientX: number, clientY: number) => {
        // prefer inner wrapper rect so ripple fills visible area (handles padding better)
        const el = innerRef.current ?? btnRef.current;
        if (!el) return;
        const rect = el.getBoundingClientRect();
        const x = clientX - rect.left;
        const y = clientY - rect.top;
        const size = Math.max(rect.width, rect.height) * 2;
        const key = Date.now() + Math.round(Math.random() * 1000);
        setRipples((r) => [...r, { key, x, y, size }]);
        // remove after animation
        window.setTimeout(() => {
            setRipples((r) => r.filter((it) => it.key !== key));
        }, 650);
    };

    const handleMouseDown = (e: React.MouseEvent) => {
        createRipple(e.clientX, e.clientY);
        (props.onMouseDown as any)?.(e);
    };

    const handleTouchStart = (e: React.TouchEvent) => {
        const t = e.touches[0] || e.changedTouches[0];
        if (t) createRipple(t.clientX, t.clientY);
        (props.onTouchStart as any)?.(e);
    };

    return (
        <Comp
            data-slot="button"
            ref={btnRef as any}
            className={cn(buttonVariants({ variant, size, className }))}
            onMouseDown={handleMouseDown}
            onTouchStart={handleTouchStart}
            {...props}
        >
            <span
                ref={innerRef}
                className="relative overflow-hidden flex items-center justify-center w-full h-full"
            >
                {/* copy outer border radius to inner so ripple is clipped to same shape */}
                {/** set borderRadius on mount **/}
                <BorderRadiusSync outerRef={btnRef} innerRef={innerRef} />
                {/* ripples */}
                {ripples.map((r) => (
                    <span
                        key={r.key}
                        style={{
                            position: "absolute",
                            left: r.x - r.size / 2,
                            top: r.y - r.size / 2,
                            width: r.size,
                            height: r.size,
                            borderRadius: "50%",
                            background: "rgba(255,255,255,0.18)",
                            transform: "scale(0)",
                            pointerEvents: "none",
                            animation:
                                "ripple 650ms cubic-bezier(.22,.9,.35,1)",
                        }}
                    />
                ))}

                {/* content */}
                {props.children}
            </span>

            <style>{`
        @keyframes ripple { to { transform: scale(1); opacity: 0; } }
      `}</style>
        </Comp>
    );
}

export { Button, buttonVariants };
