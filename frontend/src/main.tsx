import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.tsx";
import { Auth0Provider } from "@auth0/auth0-react";

const domain = import.meta.env.VITE_AUTH0_DOMAIN as string | undefined;
const clientId = import.meta.env.VITE_AUTH0_CLIENT_ID as string | undefined;

if (!domain || !clientId) {
    // It's better to fail loudly in dev to remind the developer to set env vars.
    // But don't throw at module load - log a warning.
    console.warn(
        "VITE_AUTH0_DOMAIN or VITE_AUTH0_CLIENT_ID is not set. Auth0 will not be initialized."
    );
}

createRoot(document.getElementById("root")!).render(
    <StrictMode>
        <Auth0Provider
            domain={domain || ""}
            clientId={clientId || ""}
            authorizationParams={{ redirect_uri: "https://www.google.com" }}
        >
            <App />
        </Auth0Provider>
    </StrictMode>
);
