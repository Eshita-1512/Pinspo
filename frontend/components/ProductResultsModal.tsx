'use client';

import React, { useState } from 'react';

interface Hotspot {
  id: string;
  xPercent: number;
  yPercent: number;
  label: string;
  price: string;
  imageUrl: string;
  category: string;
  buyLink: string;
}

const MOCK_HOTSPOTS: Hotspot[] = [
  {
    id: 'chair',
    xPercent: 38,
    yPercent: 62,
    label: 'Japandi Wood Armchair',
    price: '$249.00',
    category: 'Chairs',
    imageUrl:
      'https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=400&q=80',
    buyLink: '#',
  },
  {
    id: 'light',
    xPercent: 52,
    yPercent: 28,
    label: 'Nordic Pendant Light',
    price: '$129.00',
    category: 'Lamps',
    imageUrl:
      'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=400&q=80',
    buyLink: '#',
  },
  {
    id: 'rug',
    xPercent: 65,
    yPercent: 78,
    label: 'Textured Wool Area Rug',
    price: '$380.00',
    category: 'Rugs',
    imageUrl:
      'https://images.unsplash.com/photo-1600121848594-d8644e57abab?auto=format&fit=crop&w=400&q=80',
    buyLink: '#',
  },
];

interface ProductResultsModalProps {
  isOpen: boolean;
  onClose: () => void;
  roomImage: string | null;
  styleImage: string | null;
}

export default function ProductResultsModal({
  isOpen,
  onClose,
  roomImage,
  styleImage,
}: ProductResultsModalProps) {
  const [activeHotspot, setActiveHotspot] = useState<Hotspot | null>(
    MOCK_HOTSPOTS[0]
  );
  const [isGenerating, setIsGenerating] = useState(true);

  React.useEffect(() => {
    if (isOpen) {
      setIsGenerating(true);
      const timer = setTimeout(() => {
        setIsGenerating(false);
      }, 2500);
      return () => clearTimeout(timer);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const displayImage =
    styleImage ||
    roomImage ||
    'https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1200&q=80';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-md bg-black/60 backdrop-blur-md animate-fadeIn">
      <div className="bg-white/95 backdrop-blur-2xl rounded-3xl max-w-5xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-white/80 overflow-hidden">
        {/* Header */}
        <div className="flex justify-between items-center px-lg py-md border-b border-gray-200/80 bg-white/50">
          <div className="flex items-center gap-md">
            <div className="w-10 h-10 rounded-full sunrise-gradient flex items-center justify-center text-white shadow-md">
              <span className="material-symbols-outlined">auto_awesome</span>
            </div>
            <div>
              <h3 className="font-headline-md text-headline-md font-bold text-on-surface">
                AI Spatial Visualizer & Product Matcher
              </h3>
              <p className="text-on-surface-variant text-body-md text-xs">
                Interactive hotspots detected 3 shop-ready matches
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full bg-gray-100 hover:bg-gray-200 flex items-center justify-center text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-lg flex flex-col gap-lg">
          {isGenerating ? (
            <div className="h-96 flex flex-col items-center justify-center space-y-md">
              <div className="w-16 h-16 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
              <div className="text-center">
                <h4 className="font-headline-md text-headline-md text-primary font-bold">
                  Bridging the gap with AI...
                </h4>
                <p className="text-on-surface-variant font-body-md text-sm mt-xs">
                  Running ControlNet room geometry & IP-Adapter style transfer
                </p>
              </div>
            </div>
          ) : (
            <>
              {/* Canvas Area with Hotspots */}
              <div className="relative w-full h-[380px] md:h-[450px] rounded-2xl overflow-hidden shadow-inner border border-gray-200">
                <img
                  src={displayImage}
                  alt="Generated Styled Room"
                  className="w-full h-full object-cover"
                />
                <div className="absolute inset-0 bg-black/10"></div>

                {/* Hotspot Pulsing Markers */}
                {MOCK_HOTSPOTS.map((spot) => {
                  const isActive = activeHotspot?.id === spot.id;
                  return (
                    <button
                      key={spot.id}
                      onClick={() => setActiveHotspot(spot)}
                      style={{
                        top: `${spot.yPercent}%`,
                        left: `${spot.xPercent}%`,
                      }}
                      className="absolute -translate-x-1/2 -translate-y-1/2 group z-20 focus:outline-none"
                    >
                      <span className="relative flex h-8 w-8 items-center justify-center">
                        <span
                          className={`animate-ping absolute inline-flex h-full w-full rounded-full ${
                            isActive ? 'bg-primary/80' : 'bg-white/80'
                          } opacity-75`}
                        ></span>
                        <span
                          className={`relative inline-flex rounded-full h-6 w-6 border-2 border-white items-center justify-center shadow-lg transition-transform ${
                            isActive
                              ? 'bg-primary text-white scale-125'
                              : 'bg-white text-primary group-hover:scale-110'
                          }`}
                        >
                          <span className="w-2 h-2 rounded-full bg-current"></span>
                        </span>
                      </span>
                    </button>
                  );
                })}

                {/* Overlay Hint */}
                <div className="absolute bottom-md left-md bg-white/80 backdrop-blur-md px-md py-xs rounded-full text-xs font-label-md text-on-surface shadow-md">
                  Click pulsing dots to shop matching items
                </div>
              </div>

              {/* Matched Product Row */}
              {activeHotspot && (
                <div className="bg-white/80 backdrop-blur-md p-md rounded-2xl border border-gray-200 flex flex-col md:flex-row items-center justify-between gap-md shadow-md animate-fadeIn">
                  <div className="flex items-center gap-md w-full md:w-auto">
                    <img
                      src={activeHotspot.imageUrl}
                      alt={activeHotspot.label}
                      className="w-20 h-20 rounded-xl object-cover border border-gray-200 shadow-sm"
                    />
                    <div>
                      <span className="bg-primary/10 text-primary text-xs font-semibold px-2 py-0.5 rounded-full">
                        {activeHotspot.category}
                      </span>
                      <h4 className="font-headline-md text-lg font-bold text-on-surface mt-1">
                        {activeHotspot.label}
                      </h4>
                      <p className="text-primary font-bold text-base">
                        {activeHotspot.price}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-sm w-full md:w-auto justify-end">
                    <button className="px-lg py-sm rounded-full sunrise-gradient text-white font-label-md text-sm font-semibold active-scale shadow-md hover:opacity-90 transition-opacity">
                      Shop Now
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
