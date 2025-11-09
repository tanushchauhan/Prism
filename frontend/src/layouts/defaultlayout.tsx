import { Navbar01 } from "@/components/ui/navbar";

export const DefaultLayout = ({ children }: { children: React.ReactNode }) => {
    return (
        <div className="flex flex-col min-h-screen bg-background text-foreground">
            <Navbar01 />
            <main className="flex-grow">{children}</main>
        </div>
    );
};
