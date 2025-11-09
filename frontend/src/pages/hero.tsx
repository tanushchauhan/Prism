import Logo from "@/assets/logo";
import { PrismAnimation } from "@/components/PrismAnimation";
import GridCirclesBackground from "@/components/GridCirclesBackground";
import FloatingIconsBackground from "@/components/FloatingIconsBackground";
import { Button } from "@/components/ui/button";
import { InfoIcon, SendIcon } from "lucide-react";

export const Hero = () => {
    return (
        <section className="relative bg-background hero-section flex flex-col items-center justify-center text-center px-6 py-20 h-screen text-foreground">
            <GridCirclesBackground />
            <PrismAnimation />
            <FloatingIconsBackground />
            <Logo />
            <div className="p-7 z-1">
                "Empowering Product Managers to Build Better Products with
                Agentic Processes"
            </div>
            <div className="flex flex-row items-center gap-x-5">
                <Button variant="secondary" className="mb-20" size="default">
                    <SendIcon className="mr-2" />
                    Get Started
                </Button>
                <Button variant="outline" className="mb-20" size="default">
                    <InfoIcon className="mr-2" />
                    More Info
                </Button>
            </div>
        </section>
    );
};
