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

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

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
                    throw new Error(`Failed to load features: ${response.status}`);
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

    const handleCreateFeature = async (event: React.FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const trimmedTitle = title.trim();
        const trimmedDescription = description.trim();

        setFormError(null);

        if (!trimmedTitle || !trimmedDescription) {
            setFormError("Both a feature name and problem statement are required.");
            return;
        }

        setCreateLoading(true);
        try {
            const response = await fetch(`${API_BASE_URL}/v1/features`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ title: trimmedTitle, description: trimmedDescription }),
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
                backgroundImage:
                    "linear-gradient(160deg, rgba(67, 40, 24, 0.92) 0%, rgba(21, 27, 45, 0.96) 55%, rgba(8, 12, 22, 0.98) 100%)," +
                    "radial-gradient(circle at 20% 15%, rgba(255, 214, 170, 0.35), transparent 55%)," +
                    "radial-gradient(circle at 80% 10%, rgba(255, 186, 135, 0.3), transparent 50%)",
                backgroundBlendMode: "overlay",
            }}
        >
            <div
                className="pointer-events-none absolute inset-0 opacity-30"
                style={{
                    backgroundImage:
                        "radial-gradient(ellipse at bottom, rgba(255, 189, 119, 0.35) 0%, transparent 55%)," +
                        "linear-gradient(0deg, rgba(14, 16, 31, 0.8) 0%, transparent 40%)",
                }}
            />
            <div className="relative z-10 mx-auto flex w-full max-w-6xl flex-col gap-10 px-6 py-12 text-foreground">
                <header className="space-y-3 text-center">
                    <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Feature Caravan</h1>
                    <p className="mx-auto max-w-2xl text-sm text-muted-foreground sm:text-base">
                        Revisit past product explorations or start a new journey. Each card captures the original
                        problem statement so you can jump back into the agent graph with context intact.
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
                            <CardTitle className="text-xl">Create a new feature</CardTitle>
                            <CardDescription>
                                Capture a fresh problem statement and launch straight into the strategy graph.
                            </CardDescription>
                        </CardHeader>
                        <CardFooter className="justify-center">
                            <Button variant="outline" className="gap-2" onClick={() => setIsDialogOpen(true)}>
                                <Plus className="h-4 w-4" /> Start drafting
                            </Button>
                        </CardFooter>
                    </Card>

                    {isLoading && (
                        <Card className="flex w-full max-w-sm flex-col items-center justify-center gap-4 bg-background/70 py-10 text-muted-foreground">
                            <Loader2 className="h-6 w-6 animate-spin" />
                            <div className="text-sm">Gathering your saved features…</div>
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
                                No saved features yet. Create one to begin charting your product roadmap.
                            </div>
                        </Card>
                    )}

                    {features.map((feature) => {
                        const createdDate = new Date(feature.created_at);
                        const formattedDate = Number.isNaN(createdDate.getTime())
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
                                        <Clock className="h-3.5 w-3.5" /> {formattedDate}
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <p className="line-clamp-4 text-sm text-muted-foreground/90">
                                        {feature.description}
                                    </p>
                                </CardContent>
                                <CardFooter>
                                    <Button className="ml-auto gap-2" onClick={() => handleOpenFeature(feature)}>
                                        Continue in graph <ArrowRight className="h-4 w-4" />
                                    </Button>
                                </CardFooter>
                            </Card>
                        );
                    })}
                </div>
            </div>

            <Dialog open={isDialogOpen} onOpenChange={(open) => {
                setIsDialogOpen(open);
                if (!open) {
                    resetForm();
                }
            }}>
                <DialogContent className="sm:max-w-lg">
                    <form className="space-y-4" onSubmit={handleCreateFeature}>
                        <DialogHeader>
                            <DialogTitle>Create a new feature journey</DialogTitle>
                        </DialogHeader>
                        <div className="space-y-3">
                            <div className="space-y-1.5">
                                <label className="text-sm font-medium text-foreground" htmlFor="feature-title">
                                    Feature name
                                </label>
                                <Input
                                    id="feature-title"
                                    value={title}
                                    onChange={(event) => setTitle(event.target.value)}
                                    placeholder="E.g. Unified student planner"
                                />
                            </div>
                            <div className="space-y-1.5">
                                <label className="text-sm font-medium text-foreground" htmlFor="feature-description">
                                    Problem statement / initial brief
                                </label>
                                <Textarea
                                    id="feature-description"
                                    value={description}
                                    onChange={(event) => setDescription(event.target.value)}
                                    rows={5}
                                    placeholder="Describe the problem you want the agent collective to explore"
                                />
                            </div>
                            {formError && <p className="text-sm text-destructive">{formError}</p>}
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
                            <Button type="submit" className="gap-2" disabled={createLoading}>
                                {createLoading && <Loader2 className="h-4 w-4 animate-spin" />}
                                Save &amp; open graph
                            </Button>
                        </DialogFooter>
                    </form>
                </DialogContent>
            </Dialog>
        </div>
    );
}

