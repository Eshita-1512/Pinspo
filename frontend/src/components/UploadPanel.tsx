import React, { useCallback, useRef, useState } from "react";
import { ImagePlus, RefreshCw, X } from "lucide-react";

interface UploadPanelProps {
  stepBadge: string;
  title: string;
  subtitle: string;
  accentHex: string;
  previewUrl: string | null;
  onSelectFile: (file: File) => void;
  onClear: () => void;
}

export const UploadPanel: React.FC<UploadPanelProps> = ({
  stepBadge,
  title,
  subtitle,
  accentHex,
  previewUrl,
  onSelectFile,
  onClear,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      const file = files?.[0];
      if (file && file.type.startsWith("image/")) {
        onSelectFile(file);
      }
    },
    [onSelectFile]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        handleFiles(e.dataTransfer.files);
      }}
      onClick={() => {
        if (!previewUrl) inputRef.current?.click();
      }}
      className={[
        "group relative rounded-3xl overflow-hidden transition-all duration-300 min-h-[320px] sm:min-h-[370px] flex flex-col justify-between border",
        previewUrl
          ? "bg-[#231F1D] border-[#887D4C]/25 shadow-[0_18px_40px_-15px_rgba(35,31,29,0.2)]"
          : isDragging
            ? "bg-[#F7BAA7]/25 border-2 border-[#D93027] cursor-pointer scale-[1.01]"
            : "bg-white/85 hover:bg-white border-[#887D4C]/25 hover:border-[#E58575] cursor-pointer shadow-[0_12px_32px_-12px_rgba(113,134,121,0.16)]",
      ].join(" ")}
    >
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      {previewUrl ? (
        <>
          <img
            src={previewUrl}
            alt={title}
            className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-[1.02]"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-black/35 pointer-events-none" />

          <div className="relative z-10 p-5 flex items-center justify-between">
            <span
              className="px-3.5 py-1 rounded-full text-xs font-semibold tracking-wide uppercase text-white backdrop-blur-md border border-white/30"
              style={{ backgroundColor: `${accentHex}CC` }}
            >
              {stepBadge}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  inputRef.current?.click();
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-white/90 hover:bg-white text-[#231F1D] shadow-sm transition"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Change
              </button>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onClear();
                }}
                aria-label="Remove image"
                className="p-1.5 rounded-full bg-black/55 hover:bg-[#D93027] text-white transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="relative z-10 p-5 text-white">
            <h3 className="font-serif text-2xl font-semibold leading-tight">
              {title}
            </h3>
            <p className="text-xs text-white/80 mt-0.5">{subtitle}</p>
          </div>
        </>
      ) : (
        <div className="flex-1 p-7 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span
              className="px-3.5 py-1 rounded-full text-xs font-semibold tracking-wide uppercase text-white"
              style={{ backgroundColor: accentHex }}
            >
              {stepBadge}
            </span>
            <span className="text-xs font-medium text-[#6B605B]">
              JPG, PNG, WEBP
            </span>
          </div>

          <div className="my-auto py-8 flex flex-col items-center text-center">
            <div
              className="w-16 h-16 rounded-2xl flex items-center justify-center mb-4 transition-transform duration-300 group-hover:scale-110 shadow-sm"
              style={{ backgroundColor: `${accentHex}20`, color: accentHex }}
            >
              <ImagePlus className="w-7 h-7" />
            </div>
            <h3 className="font-serif text-2xl sm:text-3xl font-semibold text-[#231F1D]">
              {title}
            </h3>
            <p className="text-sm text-[#6B605B] max-w-xs mt-1.5 leading-relaxed">
              {subtitle}
            </p>
            <span className="mt-5 inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-semibold bg-[#F5EDE4] group-hover:bg-[#F7BAA7]/50 text-[#231F1D] transition-colors">
              Drop image here or click to browse
            </span>
          </div>

          <div className="h-1.5 w-full rounded-full overflow-hidden bg-[#F5EDE4]">
            <div
              className="h-full w-1/3 rounded-full transition-all duration-500 group-hover:w-full"
              style={{ backgroundColor: accentHex }}
            />
          </div>
        </div>
      )}
    </div>
  );
};
