import { ThemeProvider } from "./themes/themeprovider";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Hero } from "./pages/hero";
import GraphPage from "./pages/graph";
import { DefaultLayout } from "./layouts/defaultlayout";
import ProtectedRoute from "./components/auth/ProtectedRoute";

function App() {
    return (
        <ThemeProvider defaultTheme="dark">
            <BrowserRouter>
                <DefaultLayout>
                    <Routes>
                        <Route path="/" element={<Hero />} />
                        <Route
                            path="/graph"
                            element={
                                <ProtectedRoute>
                                    <GraphPage />
                                </ProtectedRoute>
                            }
                        />
                    </Routes>
                </DefaultLayout>
            </BrowserRouter>
        </ThemeProvider>
    );
}

export default App;
