import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import {
    Dialog,
    DialogContent,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ArrowRight, Clock, Loader2, Plus } from "lucide-react";

const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

type FeatureRecord = {
    id: string;
    title: string;
    description: string;
    created_at: string;
};

export default function FeatureDashboard() {
    const navigate = useNavigate();
    const [features, setFeatures] = useState<FeatureRecord[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [isDialogOpen, setIsDialogOpen] = useState(false);
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [createLoading, setCreateLoading] = useState(false);
    const [formError, setFormError] = useState<string | null>(null);
    const [listError, setListError] = useState<string | null>(null);

    useEffect(() => {
        let isCancelled = false;
        const fetchFeatures = async () => {
            setIsLoading(true);
            setListError(null);
            try {
                const response = await fetch(`${API_BASE_URL}/v1/features`);
                if (!response.ok) {
                    throw new Error(
                        `Failed to load features: ${response.status}`
                    );
                }
                const data: FeatureRecord[] = await response.json();
                if (!isCancelled) {
                    setFeatures(data);
                }
            } catch (err) {
                console.error(err);
                if (!isCancelled) {
                    setListError("Unable to load saved features right now.");
                }
            } finally {
                if (!isCancelled) {
                    setIsLoading(false);
                }
            }
        };

        fetchFeatures();
        return () => {
            isCancelled = true;
        };
    }, []);

    const hasFeatures = useMemo(() => features.length > 0, [features]);

    const handleOpenFeature = (feature: FeatureRecord) => {
        navigate(`/graph?featureId=${feature.id}`);
    };

    const resetForm = () => {
        setTitle("");
        setDescription("");
        setFormError(null);
    };

    const handleCreateFeature = async (
        event: React.FormEvent<HTMLFormElement>
    ) => {
        event.preventDefault();
        const trimmedTitle = title.trim();
        const trimmedDescription = description.trim();

        setFormError(null);

        if (!trimmedTitle || !trimmedDescription) {
            setFormError(
                "Both a feature name and problem statement are required."
            );
            return;
        }

        setCreateLoading(true);
        try {
            const response = await fetch(`${API_BASE_URL}/v1/features`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    title: trimmedTitle,
                    description: trimmedDescription,
                }),
            });

            if (!response.ok) {
                throw new Error(`Failed to create feature: ${response.status}`);
            }

            const data: FeatureRecord = await response.json();
            setFeatures((prev) => [data, ...prev]);
            setIsDialogOpen(false);
            resetForm();
            navigate(`/graph?featureId=${data.id}`);
        } catch (err) {
            console.error(err);
            setFormError("We couldn’t save that feature. Please try again.");
        } finally {
            setCreateLoading(false);
        }
    };

    return (
        <div
            className="relative min-h-[calc(100vh-4rem)] w-full overflow-hidden"
            style={{
                background:
                    "linear-gradient(to bottom, #87CEEB 0%, #F4A460 60%, #DEB887 100%)",
            }}
        >
            {/* Desert SVG Background */}
            <svg
                className="pointer-events-none absolute inset-0 h-full w-full"
                xmlns="http://www.w3.org/2000/svg"
                preserveAspectRatio="none"
            >
                <defs>
                    <linearGradient
                        id="sandGradient"
                        x1="0%"
                        y1="0%"
                        x2="0%"
                        y2="100%"
                    >
                        <stop
                            offset="0%"
                            style={{ stopColor: "#EDC9AF", stopOpacity: 1 }}
                        />
                        <stop
                            offset="100%"
                            style={{ stopColor: "#D2B48C", stopOpacity: 1 }}
                        />
                    </linearGradient>
                    <filter id="sandTexture">
                        <feTurbulence
                            type="fractalNoise"
                            baseFrequency="0.9"
                            numOctaves="4"
                            result="noise"
                        />
                        <feColorMatrix in="noise" type="saturate" values="0" />
                        <feBlend
                            in="SourceGraphic"
                            in2="noise"
                            mode="multiply"
                        />
                    </filter>
                </defs>

                {/* Desert dunes layers */}
                <path
                    d="M 0,400 Q 200,350 400,380 T 800,400 T 1200,380 T 1600,400 L 1600,800 L 0,800 Z"
                    fill="url(#sandGradient)"
                    opacity="0.9"
                    filter="url(#sandTexture)"
                />
                <path
                    d="M 0,450 Q 250,400 500,430 T 1000,450 T 1500,420 T 2000,450 L 2000,800 L 0,800 Z"
                    fill="#C19A6B"
                    opacity="0.7"
                />
                <path
                    d="M 0,500 Q 300,460 600,490 T 1200,500 T 1800,480 L 1800,800 L 0,800 Z"
                    fill="#B8956A"
                    opacity="0.8"
                />
            </svg>

            {/* Cacti scattered across the desert */}
            <svg
                className="pointer-events-none absolute inset-0 h-full w-full"
                xmlns="http://www.w3.org/2000/svg"
            >
                {/* Large cactus - left */}
                <g transform="translate(100, 420)">
                    <rect
                        x="35"
                        y="0"
                        width="30"
                        height="120"
                        rx="15"
                        fill="#2D5016"
                    />
                    <rect
                        x="10"
                        y="30"
                        width="25"
                        height="50"
                        rx="12"
                        fill="#2D5016"
                    />
                    <rect
                        x="65"
                        y="40"
                        width="25"
                        height="45"
                        rx="12"
                        fill="#2D5016"
                    />
                    <circle cx="15" cy="35" r="3" fill="#F0E68C" />
                    <circle cx="75" cy="48" r="3" fill="#F0E68C" />
                    <circle cx="45" cy="25" r="3" fill="#F0E68C" />
                </g>

                {/* Medium cactus - center left */}
                <g transform="translate(250, 460)">
                    <rect
                        x="25"
                        y="0"
                        width="20"
                        height="80"
                        rx="10"
                        fill="#3A6B1F"
                    />
                    <rect
                        x="5"
                        y="25"
                        width="18"
                        height="35"
                        rx="9"
                        fill="#3A6B1F"
                    />
                    <rect
                        x="45"
                        y="30"
                        width="15"
                        height="30"
                        rx="8"
                        fill="#3A6B1F"
                    />
                    <circle cx="12" cy="32" r="2" fill="#F0E68C" />
                    <circle cx="52" cy="38" r="2" fill="#F0E68C" />
                </g>

                {/* Small cactus - far left */}
                <g transform="translate(50, 480)">
                    <rect
                        x="15"
                        y="0"
                        width="15"
                        height="50"
                        rx="8"
                        fill="#2D5016"
                    />
                    <rect
                        x="0"
                        y="15"
                        width="12"
                        height="25"
                        rx="6"
                        fill="#2D5016"
                    />
                    <circle cx="8" cy="22" r="2" fill="#F0E68C" />
                </g>

                {/* Large cactus - right */}
                <g transform="translate(1100, 410)">
                    <rect
                        x="35"
                        y="0"
                        width="30"
                        height="130"
                        rx="15"
                        fill="#2D5016"
                    />
                    <rect
                        x="8"
                        y="35"
                        width="28"
                        height="55"
                        rx="14"
                        fill="#2D5016"
                    />
                    <rect
                        x="65"
                        y="25"
                        width="26"
                        height="50"
                        rx="13"
                        fill="#2D5016"
                    />
                    <circle cx="18" cy="42" r="3" fill="#F0E68C" />
                    <circle cx="75" cy="35" r="3" fill="#F0E68C" />
                    <circle cx="48" cy="20" r="3" fill="#F0E68C" />
                    <circle cx="52" cy="55" r="3" fill="#F0E68C" />
                </g>

                {/* Medium cactus - center right */}
                <g transform="translate(850, 470)">
                    <rect
                        x="20"
                        y="0"
                        width="22"
                        height="70"
                        rx="11"
                        fill="#3A6B1F"
                    />
                    <rect
                        x="42"
                        y="20"
                        width="18"
                        height="35"
                        rx="9"
                        fill="#3A6B1F"
                    />
                    <circle cx="50" cy="28" r="2" fill="#F0E68C" />
                    <circle cx="28" cy="18" r="2" fill="#F0E68C" />
                </g>

                {/* Small cactus - far right */}
                <g transform="translate(1300, 490)">
                    <rect
                        x="12"
                        y="0"
                        width="16"
                        height="45"
                        rx="8"
                        fill="#2D5016"
                    />
                    <rect
                        x="28"
                        y="12"
                        width="14"
                        height="28"
                        rx="7"
                        fill="#2D5016"
                    />
                    <circle cx="35" cy="18" r="2" fill="#F0E68C" />
                </g>

                {/* Tiny distant cacti */}
                <g transform="translate(600, 500)" opacity="0.6">
                    <rect
                        x="0"
                        y="0"
                        width="10"
                        height="30"
                        rx="5"
                        fill="#2D5016"
                    />
                    <circle cx="5" cy="8" r="1.5" fill="#F0E68C" />
                </g>

                <g transform="translate(450, 495)" opacity="0.6">
                    <rect
                        x="0"
                        y="0"
                        width="12"
                        height="35"
                        rx="6"
                        fill="#3A6B1F"
                    />
                    <rect
                        x="12"
                        y="8"
                        width="10"
                        height="20"
                        rx="5"
                        fill="#3A6B1F"
                    />
                </g>
            </svg>
            <div className="relative z-10 mx-auto flex w-full max-w-6xl flex-col gap-10 px-6 py-12">
                <header className="space-y-3 text-center text-black">
                    <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                        Feature Caravan
                    </h1>
                    <p className="mx-auto max-w-2xl text-sm sm:text-base">
                        Revisit past product explorations or start a new
                        journey. Each card captures the original problem
                        statement so you can jump back into the agent graph with
                        context intact.
                    </p>
                </header>

                <div className="flex flex-wrap items-stretch justify-center gap-6">
                    <Card
                        className="flex w-full max-w-sm cursor-pointer flex-col justify-between border-dashed border-primary/60 bg-background/70 text-center transition hover:border-primary hover:bg-background/80"
                        onClick={() => setIsDialogOpen(true)}
                    >
                        <CardHeader className="items-center space-y-3">
                            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10 text-primary">
                                <Plus className="h-8 w-8" />
                            </div>
                            <CardTitle className="text-xl">
                                Create a new feature
                            </CardTitle>
                            <CardDescription>
                                Capture a fresh problem statement and launch
                                straight into the strategy graph.
                            </CardDescription>
                        </CardHeader>
                        <CardFooter className="justify-center">
                            <Button
                                variant="outline"
                                className="gap-2"
                                onClick={() => setIsDialogOpen(true)}
                            >
                                <Plus className="h-4 w-4" /> Start drafting
                            </Button>
                        </CardFooter>
                    </Card>

                    {isLoading && (
                        <Card className="flex w-full max-w-sm flex-col items-center justify-center gap-4 bg-background/70 py-10 text-muted-foreground">
                            <Loader2 className="h-6 w-6 animate-spin" />
                            <div className="text-sm">
                                Gathering your saved features…
                            </div>
                        </Card>
                    )}

                    {!isLoading && listError && (
                        <Card className="flex w-full max-w-sm flex-col items-center justify-center gap-4 border border-destructive/50 bg-destructive/10 px-6 py-8 text-center text-destructive">
                            <div className="text-sm">{listError}</div>
                        </Card>
                    )}

                    {!isLoading && !hasFeatures && !listError && (
                        <Card className="flex w-full max-w-sm flex-col items-center justify-center gap-4 bg-background/70 py-10 text-center text-muted-foreground">
                            <div className="text-sm">
                                No saved features yet. Create one to begin
                                charting your product roadmap.
                            </div>
                        </Card>
                    )}

                    {features.map((feature) => {
                        const createdDate = new Date(feature.created_at);
                        const formattedDate = Number.isNaN(
                            createdDate.getTime()
                        )
                            ? feature.created_at
                            : createdDate.toLocaleString();

                        return (
                            <Card
                                key={feature.id}
                                className="flex w-full max-w-sm flex-col justify-between bg-background/80 transition hover:-translate-y-1 hover:shadow-lg"
                            >
                                <CardHeader className="space-y-2">
                                    <CardTitle className="text-lg font-semibold text-foreground line-clamp-2">
                                        {feature.title}
                                    </CardTitle>
                                    <CardDescription className="text-xs flex items-center gap-1 text-muted-foreground/80">
                                        <Clock className="h-3.5 w-3.5" />{" "}
                                        {formattedDate}
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <p className="line-clamp-4 text-sm text-muted-foreground/90">
                                        {feature.description}
                                    </p>
                                </CardContent>
                                <CardFooter>
                                    <Button
                                        className="ml-auto gap-2"
                                        onClick={() =>
                                            handleOpenFeature(feature)
                                        }
                                    >
                                        Continue in graph{" "}
                                        <ArrowRight className="h-4 w-4" />
                                    </Button>
                                </CardFooter>
                            </Card>
                        );
                    })}
                </div>
            </div>

            <Dialog
                open={isDialogOpen}
                onOpenChange={(open) => {
                    setIsDialogOpen(open);
                    if (!open) {
                        resetForm();
                    }
                }}
            >
                <DialogContent className="sm:max-w-lg">
                    <form className="space-y-4" onSubmit={handleCreateFeature}>
                        <DialogHeader>
                            <DialogTitle className="text-white">
                                Create a new feature journey
                            </DialogTitle>
                        </DialogHeader>
                        <div className="space-y-3">
                            <div className="space-y-1.5">
                                <label
                                    className="text-sm font-medium text-foreground"
                                    htmlFor="feature-title"
                                >
                                    Feature name
                                </label>
                                <Input
                                    id="feature-title"
                                    value={title}
                                    className="text-white"
                                    onChange={(event) =>
                                        setTitle(event.target.value)
                                    }
                                    placeholder="E.g. Unified student planner"
                                />
                            </div>
                            <div className="space-y-1.5">
                                <label
                                    className="text-sm font-medium text-foreground"
                                    htmlFor="feature-description"
                                >
                                    Problem statement / initial brief
                                </label>
                                <Textarea
                                    id="feature-description"
                                    className="text-white"
                                    value={description}
                                    onChange={(event) =>
                                        setDescription(event.target.value)
                                    }
                                    rows={5}
                                    placeholder="Describe the problem you want the agent collective to explore"
                                />
                            </div>
                            {formError && (
                                <p className="text-sm text-destructive">
                                    {formError}
                                </p>
                            )}
                        </div>
                        <DialogFooter className="gap-2">
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => {
                                    setIsDialogOpen(false);
                                    resetForm();
                                }}
                            >
                                Cancel
                            </Button>
                            <Button
                                type="submit"
                                className="gap-2"
                                disabled={createLoading}
                            >
                                {createLoading && (
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                )}
                                Save &amp; open graph
                            </Button>
                        </DialogFooter>
                    </form>
                </DialogContent>
            </Dialog>
        </div>
    );
}
