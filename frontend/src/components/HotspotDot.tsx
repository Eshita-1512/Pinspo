import React from "react";
import { formatINR, type Hotspot } from "../lib/api";

interface HotspotDotProps {
  hotspot: Hotspot;
  index: number;
  isActive: boolean;
  onActivate: (index: number) => void;
}

export const HotspotDot: React.FC<HotspotDotProps> = ({
  hotspot,
  index,
  isActive,
  onActivate,
}) => {
  const showTooltipBelow = hotspot.y_percent < 22;

  return (
    <div
      style={{
        left: `${hotspot.x_percent}%`,
        top: `${hotspot.y_percent}%`,
      }}
      className="absolute -translate-x-1/2 -translate-y-1/2 z-20"
      onMouseEnter={() => onActivate(index)}
    >
      <button
        type="button"
        onClick={() => onActivate(index)}
        aria-label={`Inspect ${hotspot.category}: ${hotspot.product_name}`}
        className="relative flex items-center justify-center w-9 h-9 rounded-full focus:outline-none group"
      >
        <span
          className={[
            "absolute inset-0 rounded-full animate-pulse-ring",
            isActive ? "bg-[#D93027]" : "bg-[#EDB95E]",
          ].join(" ")}
        />
        <span
          className={[
            "relative flex items-center justify-center w-7 h-7 rounded-full border-2 border-white shadow-[0_4px_14px_rgba(35,31,29,0.38)] transition-transform duration-200",
            isActive
              ? "bg-[#D93027] scale-115 ring-4 ring-[#EDB95E]/55"
              : "bg-[#E58575] hover:bg-[#D93027] hover:scale-110",
          ].join(" ")}
        >
          <span className="w-2 h-2 rounded-full bg-white" />
        </span>
      </button>

      {/* Floating pill badge on active/hovered hotspot */}
      <div
        className={[
          "pointer-events-none absolute left-1/2 -translate-x-1/2 whitespace-nowrap px-3 py-1.5 rounded-full text-xs font-semibold shadow-lg transition-all duration-200 border",
          showTooltipBelow ? "top-10" : "-top-10",
          isActive
            ? "opacity-100 scale-100 bg-[#231F1D]/95 text-[#FCF8F4] border-white/20"
            : "opacity-0 scale-95",
        ].join(" ")}
      >
        <span className="text-[#EDB95E] mr-1.5">{hotspot.category}</span>
        <span>{formatINR(hotspot.price)}</span>
      </div>
    </div>
  );
};
