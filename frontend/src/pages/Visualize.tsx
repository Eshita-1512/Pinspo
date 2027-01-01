import React, { useEffect, useRef, useState } from "react";
import { Sparkles, Wand2, Eye } from "lucide-react";
import { UploadPanel } from "../components/UploadPanel";
import { PrimaryButton } from "../components/PrimaryButton";
import { useGenerationJob } from "../hooks/useGenerationJob";
import { ResultSection } from "./Result";

export const Visualize: React.FC = () => {
  const [roomFile, setRoomFile] = useState<File | null>(null);
  const [styleFile, setStyleFile] = useState<File | null>(null);
  const [roomPreview, setRoomPreview] = useState<string | null>(null);
  const [stylePreview, setStylePreview] = useState<string | null>(null);

  const resultAnchorRef = useRef<HTMLDivElement | null>(null);

  const {
    phase,
    result,
    error,
    elapsedSeconds,
    startGeneration,
    loadDemoPreview,
    resetJob,
  } = useGenerationJob();

  useEffect(() => {
    if (!roomFile) {
      setRoomPreview(null);
      return;
    }
    const url = URL.createObjectURL(roomFile);
    setRoomPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [roomFile]);

  useEffect(() => {
    if (!styleFile) {
      setStylePreview(null);
      return;
    }
    const url = URL.createObjectURL(styleFile);
    setStylePreview(url);
    return () => URL.revokeObjectURL(url);
  }, [styleFile]);

  const scrollToResult = () => {
    window.setTimeout(() => {
      resultAnchorRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    }, 120);
  };

  const handleGenerate = async () => {
    if (!roomFile || !styleFile) return;
    scrollToResult();
    await startGeneration(roomFile, styleFile);
  };

  const handleDemo = async () => {
    scrollToResult();
    await loadDemoPreview();
  };

  const isBusy = phase === "uploading" || phase === "processing";
  const canGenerate = Boolean(roomFile && styleFile) && !isBusy;

  return (
    <main className="min-h-screen pt-28 pb-24 px-4 sm:px-8">
      <div className="max-w-6xl mx-auto space-y-12">
        {/* Studio Header */}
        <section className="rounded-3xl p-7 sm:p-10 pinspo-soft-wash border border-[#E58575]/25 flex flex-col md:flex-row md:items-end justify-between gap-6">
          <div>
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.2em] text-[#718679]">
              <Sparkles className="w-3.5 h-3.5 text-[#D93027]" />
              Pinspo Design Studio
            </span>
            <h1 className="font-serif text-4xl sm:text-5xl font-semibold text-[#231F1D] mt-2">
              Upload, Generate & Shop Your Room
            </h1>
          </div>
        </section>

        {/* Dual Side-by-Side Upload Panels */}
        <section className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <UploadPanel
              stepBadge="01 · Your Space"
              title="Your Current Room or Desk"
              subtitle="Upload a clear photo of the desk or room corner you want to restyle."
              accentHex="#718679"
              previewUrl={roomPreview}
              onSelectFile={(file) => {
                setRoomFile(file);
                if (phase === "done" || phase === "failed") resetJob();
              }}
              onClear={() => {
                setRoomFile(null);
                resetJob();
              }}
            />

            <UploadPanel
              stepBadge="02 · Pinterest Reference"
              title="Your Style Inspiration"
              subtitle="Upload the aesthetic reference photo whose lighting and decor vibe you love."
              accentHex="#E58575"
              previewUrl={stylePreview}
              onSelectFile={(file) => {
                setStyleFile(file);
                if (phase === "done" || phase === "failed") resetJob();
              }}
              onClear={() => {
                setStyleFile(null);
                resetJob();
              }}
            />
          </div>

          {/* Generate CTA Bar */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
            <PrimaryButton
              variant="crimson"
              size="lg"
              disabled={!canGenerate}
              onClick={() => void handleGenerate()}
              className="min-w-[260px]"
            >
              <Wand2 className="w-4 h-4" />
              <span>
                {isBusy
                  ? "Styling Your Space..."
                  : roomFile && styleFile
                    ? "Generate Styled Space"
                    : "Upload Both Photos to Generate"}
              </span>
            </PrimaryButton>
          </div>
        </section>

        {/* Inline Result Stage (Rendered directly on the Generating Page) */}
        <div ref={resultAnchorRef} className="scroll-mt-24">
          <ResultSection
            phase={phase}
            result={result}
            error={error}
            elapsedSeconds={elapsedSeconds}
            onRetryOrDemo={() => void handleDemo()}
          />
        </div>
      </div>
    </main>
  );
};
