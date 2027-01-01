import React from "react";
import { NavLink, useLocation } from "react-router-dom";
import { Sparkles, Compass, ShoppingBag } from "lucide-react";

export const NavBar: React.FC = () => {
  const { pathname } = useLocation();
  const isHome = pathname === "/";

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    [
      "inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-sm font-medium transition-all duration-200",
      isActive
        ? isHome
          ? "bg-white/95 text-[#231F1D] shadow-sm"
          : "bg-[#231F1D] text-[#FCF8F4] shadow-sm"
        : isHome
          ? "text-white/90 hover:text-white hover:bg-white/15"
          : "text-[#4A433F] hover:text-[#231F1D] hover:bg-[#F5EDE4]",
    ].join(" ");

  return (
    <header className="fixed top-0 inset-x-0 z-50 px-4 sm:px-8 pt-4 pointer-events-none">
      <nav
        className={[
          "max-w-6xl mx-auto flex items-center justify-between px-4 sm:px-6 py-2.5 rounded-full pointer-events-auto transition-all duration-300 border",
          isHome
            ? "bg-white/18 backdrop-blur-md border-white/30 shadow-[0_8px_32px_rgba(35,31,29,0.12)]"
            : "bg-[#FCF8F4]/90 backdrop-blur-md border-[#E58575]/25 shadow-[0_8px_28px_rgba(35,31,29,0.06)]",
        ].join(" ")}
      >
        <NavLink to="/" className="flex items-center gap-2.5 group">
          <span className="flex -space-x-1">
            <span className="w-3 h-3 rounded-full bg-[#718679] ring-1 ring-white/70" />
            <span className="w-3 h-3 rounded-full bg-[#EDB95E] ring-1 ring-white/70" />
            <span className="w-3 h-3 rounded-full bg-[#D93027] ring-1 ring-white/70" />
          </span>
          <span
            className={[
              "font-serif text-2xl font-semibold tracking-tight transition-colors",
              isHome ? "text-white" : "text-[#231F1D]",
            ].join(" ")}
          >
            Pinspo
          </span>
        </NavLink>

        <div className="flex items-center gap-1 sm:gap-2">
          <NavLink to="/" end className={linkClass}>
            <Compass className="w-3.5 h-3.5" />
            <span>Home</span>
          </NavLink>
          <NavLink to="/visualize" className={linkClass}>
            <Sparkles className="w-3.5 h-3.5" />
            <span>Generate</span>
          </NavLink>
          <NavLink to="/catalogue" className={linkClass}>
            <ShoppingBag className="w-3.5 h-3.5" />
            <span>Catalogue</span>
          </NavLink>
        </div>
      </nav>
    </header>
  );
};
