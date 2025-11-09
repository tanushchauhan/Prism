import { ThemeProvider } from "./themes/themeprovider";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Hero } from "./pages/hero";

function App() {
    return (
        <ThemeProvider>
            <BrowserRouter>
                <Routes>
                    <Route path="/" element={<Hero />} />
                </Routes>
            </BrowserRouter>
        </ThemeProvider>
    );
}

export default App;
