'use client';

import React, { useState, useRef } from 'react';

interface UploadCardProps {
  phaseText: string;
  title: string;
  description: string;
  iconName: string;
  badgeBg: string;
  badgeText: string;
  iconBg: string;
  iconText: string;
  hoverBg: string;
  previewUrl: string | null;
  onImageSelected: (url: string | null) => void;
  showBrowseGallery?: boolean;
  onOpenGallery?: () => void;
}

export default function UploadCard({
  phaseText,
  title,
  description,
  iconName,
  badgeBg,
  badgeText,
  iconBg,
  iconText,
  hoverBg,
  previewUrl,
  onImageSelected,
  showBrowseGallery = false,
  onOpenGallery,
}: UploadCardProps) {
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  const processFile = (file: File) => {
    setIsAnalyzing(true);
    const reader = new FileReader();
    reader.onload = (event) => {
      setTimeout(() => {
        setIsAnalyzing(false);
        onImageSelected(event.target?.result as string);
      }, 1400);
    };
    reader.readAsDataURL(file);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  return (
    <div className="group relative flex flex-col glass-panel rounded-xl sunrise-glow-shadow p-sm h-[400px] md:h-[520px] transition-all duration-300 hover:shadow-xl hover:bg-white/50 bg-white/40">
      {/* Badge Header */}
      <div className="absolute top-md left-md z-10">
        <span
          className={`${badgeBg} ${badgeText} px-sm py-xs rounded-full font-label-md text-label-md backdrop-blur-md font-semibold`}
        >
          {phaseText}
        </span>
      </div>

      {/* Main Upload Dropzone */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`flex-1 upload-dashed relative flex flex-col items-center justify-center cursor-pointer overflow-hidden transition-all duration-500 ${
          isDragging ? 'bg-primary/10 scale-[0.99]' : hoverBg
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          className="absolute inset-0 opacity-0 cursor-pointer z-20"
        />

        {/* Default Card Content */}
        <div className="flex flex-col items-center text-center p-lg space-y-md">
          <div
            className={`w-16 h-16 rounded-full ${iconBg} flex items-center justify-center ${iconText}`}
          >
            <span className="material-symbols-outlined text-[32px]">
              {iconName}
            </span>
          </div>

          <div>
            <h3 className="font-headline-md text-headline-md text-on-surface">
              {title}
            </h3>
            <p className="text-on-surface-variant font-body-md text-body-md mt-xs max-w-sm">
              {description}
            </p>
          </div>

          {showBrowseGallery && onOpenGallery ? (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onOpenGallery();
              }}
              className="mt-md px-md py-xs rounded-full border border-secondary text-secondary font-label-md text-label-md hover:bg-secondary hover:text-on-secondary transition-all z-30 relative"
            >
              Browse Gallery
            </button>
          ) : (
            <div className="flex gap-xs mt-md">
              <div className="w-2 h-2 rounded-full bg-primary animate-pulse"></div>
              <div className="w-2 h-2 rounded-full bg-primary/40"></div>
              <div className="w-2 h-2 rounded-full bg-primary/20"></div>
            </div>
          )}
        </div>

        {/* Loading Spinner Overlay */}
        {isAnalyzing && (
          <div className="absolute inset-0 glass-panel flex items-center justify-center z-30 transition-opacity duration-300 bg-white/80">
            <div className="flex flex-col items-center">
              <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
              <span className="mt-md font-label-md text-primary font-bold">
                Analyzing Space...
              </span>
            </div>
          </div>
        )}

        {/* Image Preview Overlay */}
        {previewUrl && !isAnalyzing && (
          <div className="absolute inset-0 z-20 flex transition-opacity duration-500">
            <div
              className="w-full h-full bg-cover bg-center"
              style={{ backgroundImage: `url('${previewUrl}')` }}
            />
            <div className="absolute inset-0 bg-black/20 group-hover:bg-black/40 transition-colors"></div>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onImageSelected(null);
                if (fileInputRef.current) fileInputRef.current.value = '';
              }}
              title="Remove image"
              className="absolute top-md right-md bg-white/80 backdrop-blur-sm p-sm rounded-full text-on-surface hover:bg-white transition-colors z-30"
            >
              <span className="material-symbols-outlined">
                {showBrowseGallery ? 'close' : 'edit'}
              </span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
