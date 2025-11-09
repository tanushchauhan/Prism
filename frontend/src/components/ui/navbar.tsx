"use client";

import * as React from "react";
import { Button } from "@/components/ui/button";
import { useEffect, useState, useRef } from "react";
import {
    NavigationMenu,
    NavigationMenuItem,
    NavigationMenuLink,
    NavigationMenuList,
} from "@/components/ui/navigation-menu";
import {
    Popover,
    PopoverContent,
    PopoverTrigger,
} from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import Logo from "@/assets/logo";
import {
    DollarSignIcon,
    FeatherIcon,
    GitGraphIcon,
    HomeIcon,
    InfoIcon,
    KeyIcon,
    UserIcon,
    XIcon,
} from "lucide-react";
import {
    Dialog,
    DialogTrigger,
    DialogContent,
    DialogFooter,
    DialogClose,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog";
import { LoginForm } from "@/components/ui/loginforms";
import { DialogDescription } from "@radix-ui/react-dialog";
import { useNavigate } from "react-router-dom";
import SignInForm from "./signinforms";
import { Tabs } from "@/components/ui/tabs";
import { TabsContent, TabsList, TabsTrigger } from "@radix-ui/react-tabs";

// Hamburger icon component
const HamburgerIcon = ({
    className,
    ...props
}: React.SVGAttributes<SVGElement>) => (
    <svg
        className={cn("pointer-events-none", className)}
        width={16}
        height={16}
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        xmlns="http://www.w3.org/2000/svg"
        {...props}
    >
        <path
            d="M4 12L20 12"
            className="origin-center -translate-y-[7px] transition-all duration-300 ease-[cubic-bezier(.5,.85,.25,1.1)] group-aria-expanded:translate-x-0 group-aria-expanded:translate-y-0 group-aria-expanded:rotate-[315deg]"
        />
        <path
            d="M4 12H20"
            className="origin-center transition-all duration-300 ease-[cubic-bezier(.5,.85,.25,1.8)] group-aria-expanded:rotate-45"
        />
        <path
            d="M4 12H20"
            className="origin-center translate-y-[7px] transition-all duration-300 ease-[cubic-bezier(.5,.85,.25,1.1)] group-aria-expanded:translate-y-0 group-aria-expanded:rotate-[135deg]"
        />
    </svg>
);

// Types
export interface Navbar01NavLink {
    href: string;
    label: string;
    active?: boolean;
    logo?: React.ReactNode;
}

export interface Navbar01Props extends React.HTMLAttributes<HTMLElement> {
    logo?: React.ReactNode;
    logoHref?: string;
    navigationLinks?: Navbar01NavLink[];
    signInText?: string;
    signInHref?: string;
    ctaText?: string;
    ctaHref?: string;
    onSignInClick?: () => void;
    onCtaClick?: () => void;
}

// Default navigation links
const defaultNavigationLinks: Navbar01NavLink[] = [
    {
        href: "/",
        label: "Home",
        active: true,
        logo: <HomeIcon className="h-5 w-5" />,
    },
    {
        href: "/feature-dashboard",
        label: "Features",
        active: false,
        logo: <FeatherIcon className="h-5 w-5" />,
    },
    {
        href: "/graph",
        label: "Graph",
        active: false,
        logo: <GitGraphIcon className="h-5 w-5" />,
    },
];

export const Navbar01 = React.forwardRef<HTMLElement, Navbar01Props>(
    (
        {
            className,
            logo = <Logo className="h-20 w-20"></Logo>,
            logoHref = "#",
            navigationLinks = defaultNavigationLinks,
            signInText = "Sign In",
            signInHref = "#signin",
            ctaText = "Get Started",
            ctaHref = "#get-started",
            onSignInClick,
            onCtaClick,
            ...props
        },
        ref
    ) => {
        const [isMobile, setIsMobile] = useState(false);
        const containerRef = useRef<HTMLElement>(null);
        const navigate = useNavigate();
        const [useSignIn, setUseSignIn] = useState(true);

        useEffect(() => {
            const checkWidth = () => {
                if (containerRef.current) {
                    const width = containerRef.current.offsetWidth;
                    setIsMobile(width < 768); // 768px is md breakpoint
                }
            };

            checkWidth();

            const resizeObserver = new ResizeObserver(checkWidth);
            if (containerRef.current) {
                resizeObserver.observe(containerRef.current);
            }

            return () => {
                resizeObserver.disconnect();
            };
        }, []);

        // Combine refs
        const combinedRef = React.useCallback(
            (node: HTMLElement | null) => {
                containerRef.current = node;
                if (typeof ref === "function") {
                    ref(node);
                } else if (ref) {
                    ref.current = node;
                }
            },
            [ref]
        );

        return (
            <header
                ref={combinedRef}
                className={cn(
                    "sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 px-4 md:px-6 [&_*]:no-underline",
                    className
                )}
                {...props}
            >
                <div className="container mx-auto flex h-16 max-w-screen-2xl items-center justify-between gap-4">
                    {/* Left side */}
                    <div className="flex items-center gap-2">
                        {/* Mobile menu trigger */}
                        {isMobile && (
                            <Popover>
                                <PopoverTrigger asChild>
                                    <Button
                                        className="group h-9 w-9 hover:bg-accent hover:text-accent-foreground"
                                        variant="ghost"
                                        size="icon"
                                    >
                                        <HamburgerIcon />
                                    </Button>
                                </PopoverTrigger>
                                <PopoverContent
                                    align="start"
                                    className="w-48 p-2"
                                >
                                    <NavigationMenu className="max-w-none">
                                        <NavigationMenuList className="flex-col items-start gap-1">
                                            {navigationLinks.map(
                                                (link, index) => (
                                                    <NavigationMenuItem
                                                        key={index}
                                                        className="w-full"
                                                    >
                                                        <button
                                                            onClick={(e) => {
                                                                e.preventDefault();
                                                                navigate(
                                                                    link.href
                                                                );
                                                                navigationLinks.forEach(
                                                                    (
                                                                        navLink
                                                                    ) => {
                                                                        navLink.active =
                                                                            false;
                                                                    }
                                                                );
                                                                navigationLinks[0].active =
                                                                    true;
                                                            }}
                                                            className={cn(
                                                                "flex w-full items-center rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground cursor-pointer no-underline",
                                                                link.active
                                                                    ? "bg-accent text-accent-foreground"
                                                                    : "text-foreground/80"
                                                            )}
                                                        >
                                                            {link.label}
                                                        </button>
                                                    </NavigationMenuItem>
                                                )
                                            )}
                                        </NavigationMenuList>
                                    </NavigationMenu>
                                </PopoverContent>
                            </Popover>
                        )}
                        {/* Main nav */}
                        <div className="flex items-center gap-6">
                            <button
                                onClick={(e) => {
                                    e.preventDefault();
                                    navigate("/");
                                }}
                                className="flex items-center justify-center space-x-2 text-primary hover:text-primary/90 transition-colors cursor-pointer"
                            >
                                <div className="text-2xl">{logo}</div>
                            </button>
                            {/* Navigation menu */}
                            {!isMobile && (
                                <NavigationMenu className="flex">
                                    <NavigationMenuList className="gap-1">
                                        {navigationLinks.map((link, index) => (
                                            <NavigationMenuItem key={index}>
                                                <button
                                                    onClick={(e) => {
                                                        e.preventDefault();
                                                        navigate(link.href);
                                                        link.active = true;
                                                        navigationLinks.forEach(
                                                            (navLink) => {
                                                                if (
                                                                    navLink.href !==
                                                                    link.href
                                                                ) {
                                                                    navLink.active =
                                                                        false;
                                                                }
                                                            }
                                                        );
                                                    }}
                                                    className={cn(
                                                        "group inline-flex h-9 w-max items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus:bg-accent focus:text-accent-foreground focus:outline-none disabled:pointer-events-none disabled:opacity-50 cursor-pointer no-underline",
                                                        link.active
                                                            ? "bg-accent text-accent-foreground"
                                                            : "text-foreground/80 hover:text-foreground"
                                                    )}
                                                >
                                                    {link.logo}
                                                    <span className="ml-2">
                                                        {link.label}
                                                    </span>
                                                </button>
                                            </NavigationMenuItem>
                                        ))}
                                    </NavigationMenuList>
                                </NavigationMenu>
                            )}
                        </div>
                    </div>
                    {/* Right side */}
                    <div className="flex items-center gap-3">
                        <Dialog>
                            <DialogTrigger asChild>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="text-sm font-medium hover:bg-accent hover:text-accent-foreground"
                                    onClick={() => {
                                        setUseSignIn(true);
                                    }}
                                >
                                    <KeyIcon className="mr-2" />
                                    {signInText}
                                </Button>
                            </DialogTrigger>

                            <DialogContent>
                                <DialogHeader className="text-white">
                                    {(useSignIn && (
                                        <DialogTitle>Sign In</DialogTitle>
                                    )) || <DialogTitle>Register</DialogTitle>}
                                </DialogHeader>
                                <DialogDescription>
                                    <Tabs defaultValue="login" className="mb-4">
                                        <TabsList className="flex flex-row gap-x-2 text-foreground border-border">
                                            <TabsTrigger value="login">
                                                Login
                                            </TabsTrigger>
                                            <TabsTrigger value="signin">
                                                Sign Up
                                            </TabsTrigger>
                                        </TabsList>
                                        <TabsContent value="login">
                                            <LoginForm />
                                        </TabsContent>
                                        <TabsContent value="signin">
                                            <SignInForm />
                                        </TabsContent>
                                    </Tabs>
                                </DialogDescription>
                                <DialogFooter>
                                    <DialogClose asChild>
                                        <Button variant="destructive">
                                            <XIcon className="mr-2" />
                                            Close
                                        </Button>
                                    </DialogClose>
                                </DialogFooter>
                            </DialogContent>
                        </Dialog>

                        <Button
                            size="sm"
                            className="text-sm font-medium px-4 h-9 rounded-md shadow-sm"
                            onClick={(e) => {
                                e.preventDefault();
                                if (onCtaClick) onCtaClick();
                            }}
                        >
                            <UserIcon className="mr-2" />
                            {ctaText}
                        </Button>
                    </div>
                </div>
            </header>
        );
    }
);

Navbar01.displayName = "Navbar01";

export { Logo, HamburgerIcon };
