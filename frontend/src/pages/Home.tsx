import React, { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Sparkles, MousePointerClick, ShoppingBag } from "lucide-react";

const PALETTE_SWATCHES = [
  { hex: "#718679", name: "Lake Sage" },
  { hex: "#887D4C", name: "Warm Olive" },
  { hex: "#EDB95E", name: "Honey Gold" },
  { hex: "#F7BAA7", name: "Blush Peach" },
  { hex: "#E58575", name: "Coral Rose" },
  { hex: "#D93027", name: "Poppy Red" },
];

export const Home: React.FC = () => {
  const navigate = useNavigate();
  const heroRef = useRef<HTMLElement | null>(null);
  const cursorBlobRef = useRef<HTMLDivElement | null>(null);

  // 60fps spring-damped cursor tracking (updates CSS variables directly with zero React re-renders)
  useEffect(() => {
    const el = heroRef.current;
    if (!el) return;

    let targetX = 50;
    let targetY = 50;
    let currentX = 50;
    let currentY = 50;
    let rafId = 0;

    const onPointerMove = (e: PointerEvent) => {
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return;
      targetX = Math.max(0, Math.min(100, ((e.clientX - rect.left) / rect.width) * 100));
      targetY = Math.max(0, Math.min(100, ((e.clientY - rect.top) / rect.height) * 100));
    };

    const tick = () => {
      currentX += (targetX - currentX) * 0.08;
      currentY += (targetY - currentY) * 0.08;

      el.style.setProperty("--mx", `${currentX.toFixed(2)}%`);
      el.style.setProperty("--my", `${currentY.toFixed(2)}%`);
      el.style.setProperty("--inv-mx", `${(100 - currentX).toFixed(2)}%`);
      el.style.setProperty("--inv-my", `${(100 - currentY).toFixed(2)}%`);

      if (cursorBlobRef.current) {
        cursorBlobRef.current.style.left = `${currentX.toFixed(2)}%`;
        cursorBlobRef.current.style.top = `${currentY.toFixed(2)}%`;
      }

      rafId = window.requestAnimationFrame(tick);
    };

    el.addEventListener("pointermove", onPointerMove);
    rafId = window.requestAnimationFrame(tick);

    return () => {
      el.removeEventListener("pointermove", onPointerMove);
      window.cancelAnimationFrame(rafId);
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-[#FCF8F4]">
      {/* Full-viewport continuously flowing + cursor-responsive 6-color gradient hero */}
      <section
        ref={heroRef}
        className="relative min-h-screen w-full overflow-hidden pinspo-hero-gradient flex flex-col items-center justify-center px-6 text-center"
      >
        {/* Autonomous continuously orbiting palette color clouds */}
        <div className="pointer-events-none absolute -top-20 left-[6%] w-[28rem] h-[28rem] rounded-full bg-[#718679]/80 blur-[95px] pinspo-orb-a" />
        <div className="pointer-events-none absolute top-[12%] right-[5%] w-[30rem] h-[30rem] rounded-full bg-[#887D4C]/70 blur-[105px] pinspo-orb-b" />
        <div className="pointer-events-none absolute bottom-[8%] left-[14%] w-[32rem] h-[32rem] rounded-full bg-[#F7BAA7]/80 blur-[100px] pinspo-orb-c" />
        <div
          className="pointer-events-none absolute -bottom-20 right-[10%] w-[30rem] h-[30rem] rounded-full bg-[#D93027]/65 blur-[105px] pinspo-orb-a"
          style={{ animationDelay: "-6s" }}
        />

        {/* Tight, subtle cursor-following color shift */}
        <div
          ref={cursorBlobRef}
          style={{ left: "50%", top: "50%" }}
          className="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 w-44 h-44 rounded-full bg-gradient-to-br from-[#EDB95E]/22 via-[#F7BAA7]/16 to-[#E58575]/10 blur-[55px]"
        />

        <div className="pointer-events-none absolute inset-0 pinspo-grain opacity-40" />

        {/* Centered Editorial Brand Lockup */}
        <div className="relative z-10 max-w-3xl mx-auto flex flex-col items-center">

          <h1 className="font-serif text-7xl sm:text-8xl md:text-[9.5rem] font-semibold leading-none tracking-tight text-white drop-shadow-[0_10px_35px_rgba(35,31,29,0.18)] select-none">
            Pinspo
          </h1>

          <p className="mt-6 text-base sm:text-xl text-white/95 font-normal max-w-xl leading-relaxed drop-shadow-[0_2px_12px_rgba(35,31,29,0.15)]">
            See your room styled in your favourite Pinterest aesthetic.
          </p>

        </div>
      </section>

      {/* Compact editorial 3-step strip below the fold */}
      <section className="py-20 px-6 max-w-6xl mx-auto w-full">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <span className="text-xs font-bold uppercase tracking-[0.2em] text-[#718679]">
            How Pinspo Works
          </span>
          <h2 className="font-serif text-4xl sm:text-5xl font-semibold text-[#231F1D] mt-2">
            From inspiration board to buyable reality
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="rounded-3xl p-7 bg-white border border-[#718679]/20 shadow-[0_10px_30px_-15px_rgba(113,134,121,0.2)]">
            <div className="w-11 h-11 rounded-2xl bg-[#718679]/15 text-[#718679] flex items-center justify-center font-serif text-xl font-bold mb-5">
              01
            </div>
            <h3 className="font-serif text-2xl font-semibold text-[#231F1D]">
              Upload Room & Inspo
            </h3>
            <p className="text-sm text-[#6B605B] mt-2 leading-relaxed">
              Drop a photo of your current desk or room alongside any Pinterest
              reference aesthetic you love.
            </p>
          </div>

          <div className="rounded-3xl p-7 bg-white border border-[#EDB95E]/35 shadow-[0_10px_30px_-15px_rgba(237,185,94,0.25)]">
            <div className="w-11 h-11 rounded-2xl bg-[#EDB95E]/20 text-[#887D4C] flex items-center justify-center mb-5">
              <Sparkles className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-2xl font-semibold text-[#231F1D]">
              Visual RAG Styling
            </h3>
            <p className="text-sm text-[#6B605B] mt-2 leading-relaxed">
              Our pipeline grounds the reference style against real catalog items
              in pgvector and generates your restyled space.
            </p>
          </div>

          <div className="rounded-3xl p-7 bg-white border border-[#E58575]/30 shadow-[0_10px_30px_-15px_rgba(217,48,39,0.18)]">
            <div className="w-11 h-11 rounded-2xl bg-[#F7BAA7]/35 text-[#D93027] flex items-center justify-center mb-5">
              <MousePointerClick className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-2xl font-semibold text-[#231F1D]">
              Hover Hotspots & Buy
            </h3>
            <p className="text-sm text-[#6B605B] mt-2 leading-relaxed">
              Hover over any glowing hotspot on your generated image to browse
              similar real products in the bottom row or buy directly.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};
