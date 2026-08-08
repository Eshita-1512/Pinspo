'use client';

import React from 'react';

interface ActionSectionProps {
  onSearchProducts: () => void;
  hasSelection: boolean;
}

export default function ActionSection({
  onSearchProducts,
  hasSelection,
}: ActionSectionProps) {
  return (
    <div className="mt-xl flex flex-col items-center space-y-md">
      {/* AI Ready Badge */}
      <div className="flex items-center gap-sm text-on-surface-variant bg-white/30 backdrop-blur-md px-md py-xs rounded-full border border-white/40">
        <span
          className="material-symbols-outlined text-primary"
          style={{ fontVariationSettings: "'FILL' 1" }}
        >
          verified
        </span>
        <span className="font-label-md text-label-md tracking-widest uppercase font-semibold">
          AI Engine Ready
        </span>
      </div>

      {/* Primary CTA Button */}
      <button
        onClick={onSearchProducts}
        className="group relative sunrise-gradient text-on-primary px-xl py-md rounded-full font-headline-md text-headline-md sunrise-glow-shadow active-scale overflow-hidden transition-all hover:scale-[1.02] flex items-center gap-sm cursor-pointer shadow-xl"
      >
        <div className="absolute inset-0 bg-white/20 translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700"></div>
        <span className="material-symbols-outlined">search_spark</span>
        Look for similar products
      </button>

      {/* Average processing time */}
      <p className="text-on-surface-variant/70 font-label-md text-label-md bg-white/20 px-sm py-1 rounded-full backdrop-blur-sm border border-white/20">
        Average processing time: 4.2 seconds
      </p>
    </div>
  );
}
