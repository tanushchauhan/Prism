import { PrismAnimation } from "@/components/PrismAnimation";

export const Hero = () => {
    return (
        <section className="relative hero-section flex flex-col items-center justify-center text-center px-6 py-20 h-screen text-foreground">
            <PrismAnimation />
            <div className="relative z-10">
                <h1 className="text-5xl font-bold mb-6">Welcome to Prism</h1>
                <p className="text-xl mb-8 max-w-2xl">
                    Empowering Product Managers to Build Better Products with
                    Data-Driven Insights and Seamless Collaboration.
                </p>
            </div>
        </section>
    );
};
