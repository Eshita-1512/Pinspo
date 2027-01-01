import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { NavBar } from "./components/NavBar";
import { Home } from "./pages/Home";
import { Visualize } from "./pages/Visualize";
import { Result } from "./pages/Result";
import { Catalogue } from "./pages/Catalogue";

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#FCF8F4] text-[#231F1D]">
        <NavBar />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/visualize" element={<Visualize />} />
          <Route path="/result/:jobId" element={<Result />} />
          <Route path="/catalogue" element={<Catalogue />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
};

export default App;
