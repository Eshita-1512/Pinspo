'use client';

import React from 'react';

interface StyleItem {
  id: string;
  name: string;
  description: string;
  imageUrl: string;
}

const PRESET_STYLES: StyleItem[] = [
  {
    id: 'japandi',
    name: 'Japandi Warmth',
    description: 'Organic textures, minimalist wood, calm beige accents.',
    imageUrl:
      'https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=800&q=80',
  },
  {
    id: 'minimalist',
    name: 'Modern Minimalist',
    description: 'Clean lines, monochrome tones, maximum function.',
    imageUrl:
      'https://images.unsplash.com/photo-1598928506311-c55ded91a20c?auto=format&fit=crop&w=800&q=80',
  },
  {
    id: 'scandinavian',
    name: 'Scandinavian Light',
    description: 'Bright natural sunlight, light oak, soft knitted fabrics.',
    imageUrl:
      'https://images.unsplash.com/photo-1586023492125-27b2c045efd7?auto=format&fit=crop&w=800&q=80',
  },
  {
    id: 'midcentury',
    name: 'Mid-Century Modern',
    description: 'Teak wood furniture, retro curves, warm earthy palettes.',
    imageUrl:
      'https://images.unsplash.com/photo-1556228453-efd6c1ff04f6?auto=format&fit=crop&w=800&q=80',
  },
  {
    id: 'boho',
    name: 'Bohemian Chic',
    description: 'Rattan details, indoor greens, warm patterned rugs.',
    imageUrl:
      'https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=800&q=80',
  },
];

interface StyleGalleryModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectStyle: (imageUrl: string) => void;
}

export default function StyleGalleryModal({
  isOpen,
  onClose,
  onSelectStyle,
}: StyleGalleryModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-md bg-black/50 backdrop-blur-md animate-fadeIn">
      <div className="bg-white/90 backdrop-blur-xl rounded-2xl max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl border border-white/60 overflow-hidden">
        {/* Modal Header */}
        <div className="flex justify-between items-center px-lg py-md border-b border-gray-200/60">
          <div>
            <h3 className="font-headline-md text-headline-md text-on-surface font-bold">
              Select Style Inspiration
            </h3>
            <p className="text-on-surface-variant text-body-md">
              Choose a curated aesthetic to inspire your room transformation
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full bg-gray-100 hover:bg-gray-200 flex items-center justify-center text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        {/* Gallery Grid */}
        <div className="p-lg overflow-y-auto grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-md">
          {PRESET_STYLES.map((style) => (
            <div
              key={style.id}
              onClick={() => {
                onSelectStyle(style.imageUrl);
                onClose();
              }}
              className="group cursor-pointer rounded-xl overflow-hidden bg-white border border-gray-200/80 hover:border-secondary transition-all hover:shadow-lg flex flex-col"
            >
              <div className="h-40 relative overflow-hidden bg-gray-100">
                <img
                  src={style.imageUrl}
                  alt={style.name}
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity flex items-end p-xs">
                  <span className="text-white font-label-md text-xs bg-secondary px-sm py-0.5 rounded-full">
                    Use Style
                  </span>
                </div>
              </div>
              <div className="p-sm flex-1 flex flex-col justify-between">
                <h4 className="font-headline-md text-base font-bold text-on-surface group-hover:text-secondary transition-colors">
                  {style.name}
                </h4>
                <p className="text-xs text-on-surface-variant mt-xs line-clamp-2">
                  {style.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
