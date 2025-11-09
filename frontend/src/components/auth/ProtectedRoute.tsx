import React, { useEffect } from "react";
import { useAuth0 } from "@auth0/auth0-react";

interface ProtectedRouteProps {
    children: React.ReactNode;
}

export default function ProtectedRoute({ children }: ProtectedRouteProps) {
    const { isLoading, isAuthenticated, loginWithRedirect } = useAuth0();

    useEffect(() => {
        if (!isLoading && !isAuthenticated) {
            // Redirect to Auth0 login
            loginWithRedirect().catch((e) => console.error(e));
        }
    }, [isLoading, isAuthenticated, loginWithRedirect]);

    if (isLoading) return null; // or a spinner

    if (!isAuthenticated) return null; // loginWithRedirect will run in effect

    return <>{children}</>;
}
