import React, { useEffect, useMemo, useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Loader2,
  MousePointer,
  ShoppingBag,
  Sparkles,
} from "lucide-react";
import { formatINR, type JobResultResponse } from "../lib/api";
import { HotspotDot } from "../components/HotspotDot";
import { ProductCard, type ProductCardData } from "../components/ProductCard";
import { PrimaryButton } from "../components/PrimaryButton";
import { useHotspotFocus } from "../hooks/useHotspotFocus";
import {
  useGenerationJob,
  type GenerationPhase,
} from "../hooks/useGenerationJob";

interface ResultSectionProps {
  phase: GenerationPhase;
  result: JobResultResponse | null;
  error: string | null;
  elapsedSeconds: number;
  onRetryOrDemo?: () => void;
}

export const ResultSection: React.FC<ResultSectionProps> = ({
  phase,
  result,
  error,
  elapsedSeconds,
  onRetryOrDemo,
}) => {
  const [viewMode, setViewMode] = useState<"hotspots" | "buy">("hotspots");
  const shelfRef = useRef<HTMLDivElement | null>(null);

  const hotspots = result?.hotspots ?? [];
  const { activeIndex, activeHotspot, focusHotspot } = useHotspotFocus(hotspots);

  // Build single active bottom horizontal row: lead matched item + deduplicated similar items
  const activeShelfCards: ProductCardData[] = useMemo(() => {
    if (!activeHotspot) return [];
    const cards: ProductCardData[] = [
      {
        id: activeHotspot.product_id,
        name: activeHotspot.product_name,
        category: activeHotspot.category,
        image_url: activeHotspot.product_image_url,
        price: activeHotspot.price,
        buy_link: activeHotspot.buy_link,
        badgeText: "Pinned Match",
        isPrimaryMatch: true,
      },
    ];

    const seen = new Set<string>([activeHotspot.product_id]);
    for (const sim of activeHotspot.similar_products ?? []) {
      if (!seen.has(sim.product_id)) {
        seen.add(sim.product_id);
        cards.push({
          id: sim.product_id,
          name: sim.name,
          category: sim.category,
          image_url: sim.image_url,
          price: sim.price,
          buy_link: sim.buy_link,
          badgeText: "Similar",
        });
      }
    }
    return cards;
  }, [activeHotspot]);

  // Reset horizontal scroll to left smoothly whenever hovered hotspot changes
  useEffect(() => {
    if (shelfRef.current) {
      shelfRef.current.scrollTo({ left: 0, behavior: "smooth" });
    }
  }, [activeIndex]);

  const scrollShelf = (direction: "left" | "right") => {
    if (!shelfRef.current) return;
    const offset = direction === "left" ? -520 : 520;
    shelfRef.current.scrollBy({ left: offset, behavior: "smooth" });
  };

  if (phase === "idle") {
    return null;
  }

  if (phase === "uploading" || phase === "processing") {
    const stepIdx =
      elapsedSeconds < 4 ? 0 : elapsedSeconds < 10 ? 1 : elapsedSeconds < 28 ? 2 : 3;
    const steps = [
      "Analyzing room structure & Pinterest style reference...",
      "Retrieving real buyable decor from pgvector catalog...",
      "Generating your styled room visualization...",
      "Detecting shoppable hotspots & matching similar items...",
    ];

    return (
      <div className="rounded-3xl bg-white border border-[#E58575]/30 p-8 sm:p-12 shadow-[0_20px_50px_-20px_rgba(35,31,29,0.14)] text-center">
        <div className="w-16 h-16 mx-auto rounded-2xl pinspo-hero-gradient flex items-center justify-center text-white shadow-lg mb-6">
          <Loader2 className="w-8 h-8 animate-spin" />
        </div>
        <span className="inline-block px-3.5 py-1 rounded-full text-xs font-semibold bg-[#F7BAA7]/35 text-[#D93027] mb-3">
          Styling in Progress · {elapsedSeconds}s
        </span>
        <h3 className="font-serif text-3xl sm:text-4xl font-semibold text-[#231F1D]">
          {steps[stepIdx]}
        </h3>
        <p className="text-sm text-[#6B605B] max-w-md mx-auto mt-2">
          Keeping your core furniture intact while matching real products from
          our 383-piece catalog.
        </p>

        <div className="max-w-md mx-auto mt-7 grid grid-cols-4 gap-2">
          {[0, 1, 2, 3].map((i) => (
            <div
              key={i}
              className={[
                "h-1.5 rounded-full transition-all duration-500",
                i <= stepIdx
                  ? "bg-gradient-to-r from-[#718679] via-[#EDB95E] to-[#D93027]"
                  : "bg-[#F5EDE4]",
              ].join(" ")}
            />
          ))}
        </div>
      </div>
    );
  }

  if (phase === "failed") {
    return (
      <div className="rounded-3xl bg-white border border-[#D93027]/30 p-8 sm:p-10 text-center shadow-sm">
        <div className="w-12 h-12 mx-auto rounded-2xl bg-[#D93027]/10 text-[#D93027] flex items-center justify-center mb-4">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="font-serif text-2xl sm:text-3xl font-semibold text-[#231F1D]">
          Generation Couldn&apos;t Complete
        </h3>
        <p className="text-sm text-[#6B605B] max-w-lg mx-auto mt-2">
          {error || "Please make sure both the FastAPI backend and GPU server are running."}
        </p>
        {onRetryOrDemo && (
          <div className="mt-6 flex justify-center">
            <PrimaryButton variant="sage" onClick={onRetryOrDemo}>
              <Sparkles className="w-4 h-4" />
              <span>Preview Interactive Hotspot Demo</span>
            </PrimaryButton>
          </div>
        )}
      </div>
    );
  }

  if (!result) return null;

  const totalLookPrice = hotspots.reduce((sum, h) => sum + (h.price > 0 ? h.price : 0), 0);

  return (
    <div className="space-y-6">
      {/* Studio Result Header + Option Toggle: Interactive Hotspots vs Buy Products */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white/85 backdrop-blur-md p-4 sm:px-6 rounded-3xl border border-[#887D4C]/20 shadow-sm">
        <div>
          <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#718679]">
            Styled Output Ready
          </span>
          <h2 className="font-serif text-2xl sm:text-3xl font-semibold text-[#231F1D]">
            Your Styled Space{" "}
            <span className="text-base font-sans font-medium text-[#6B605B]">
              ({hotspots.length} shoppable {hotspots.length === 1 ? "piece" : "pieces"})
            </span>
          </h2>
        </div>

        {/* Mode Switcher: Hotspot Explorer vs Direct Buy Products */}
        <div className="inline-flex p-1.5 rounded-full bg-[#F5EDE4] border border-[#887D4C]/15 self-start sm:self-auto">
          <button
            type="button"
            onClick={() => setViewMode("hotspots")}
            className={[
              "inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs sm:text-sm font-semibold transition-all",
              viewMode === "hotspots"
                ? "bg-[#D93027] text-white shadow-sm"
                : "text-[#4A433F] hover:text-[#231F1D]",
            ].join(" ")}
          >
            <MousePointer className="w-3.5 h-3.5" />
            <span>Explore Hotspots</span>
          </button>

          <button
            type="button"
            onClick={() => setViewMode("buy")}
            className={[
              "inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs sm:text-sm font-semibold transition-all",
              viewMode === "buy"
                ? "bg-[#718679] text-white shadow-sm"
                : "text-[#4A433F] hover:text-[#231F1D]",
            ].join(" ")}
          >
            <ShoppingBag className="w-3.5 h-3.5" />
            <span>Buy Products ({hotspots.length})</span>
          </button>
        </div>
      </div>

      {viewMode === "hotspots" ? (
        <div className="space-y-6">
          {/* Generated Image Stage with Hoverable Hotspots (tight inline-block wrapper so % coordinates never drift on portrait images) */}
          <div className="relative rounded-3xl overflow-hidden bg-[#231F1D] border border-[#887D4C]/25 shadow-[0_24px_56px_-20px_rgba(35,31,29,0.28)] max-w-4xl mx-auto flex justify-center">
            <div className="relative inline-block">
              <img
                src={result.generated_image_url}
                alt="AI Styled Room"
                className="block max-h-[680px] w-auto max-w-full select-none"
              />

              {hotspots.map((hs, idx) => (
                <HotspotDot
                  key={`${hs.product_id}-${idx}`}
                  hotspot={hs}
                  index={idx}
                  isActive={idx === activeIndex}
                  onActivate={focusHotspot}
                />
              ))}
            </div>

            {hotspots.length > 0 && (
              <div className="absolute bottom-4 left-4 right-4 sm:right-auto pointer-events-none z-30">
                <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-medium bg-black/60 text-white backdrop-blur-md border border-white/20">
                  <span className="w-2 h-2 rounded-full bg-[#EDB95E] animate-ping" />
                  Hover any hotspot dot to browse similar products below
                </span>
              </div>
            )}
          </div>

          {/* Quick Hotspot Switcher Pills */}
          {hotspots.length > 1 && (
            <div className="flex items-center justify-center flex-wrap gap-2">
              {hotspots.map((hs, idx) => (
                <button
                  key={`${hs.product_id}-pill-${idx}`}
                  type="button"
                  onMouseEnter={() => focusHotspot(idx)}
                  onClick={() => focusHotspot(idx)}
                  className={[
                    "px-3.5 py-1.5 rounded-full text-xs font-semibold transition-all border",
                    idx === activeIndex
                      ? "bg-[#231F1D] text-white border-[#231F1D] shadow-sm"
                      : "bg-white hover:bg-[#F7BAA7]/30 text-[#4A433F] border-[#887D4C]/25",
                  ].join(" ")}
                >
                  {idx + 1}. {hs.category}
                </button>
              ))}
            </div>
          )}

          {/* SINGLE Active Bottom Horizontal Scrollable Row (Replaces on Hover — Never Stacks) */}
          {activeHotspot ? (
            <div className="rounded-3xl bg-white border border-[#E58575]/30 p-5 sm:p-6 shadow-[0_16px_40px_-18px_rgba(229,133,117,0.28)]">
              <div className="flex items-center justify-between gap-4 mb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-[#F7BAA7]/45 text-[#D93027]">
                      {activeHotspot.category}
                    </span>
                    <span className="text-xs text-[#6B605B]">
                      Showing matched item + {Math.max(0, activeShelfCards.length - 1)} similar finds
                    </span>
                  </div>
                  <h3 className="font-serif text-xl sm:text-2xl font-semibold text-[#231F1D] mt-1 line-clamp-1">
                    {activeHotspot.product_name}
                  </h3>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => scrollShelf("left")}
                    aria-label="Scroll left"
                    className="p-2 rounded-full bg-[#F5EDE4] hover:bg-[#F7BAA7]/50 text-[#231F1D] transition"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => scrollShelf("right")}
                    aria-label="Scroll right"
                    className="p-2 rounded-full bg-[#F5EDE4] hover:bg-[#F7BAA7]/50 text-[#231F1D] transition"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div
                ref={shelfRef}
                className="flex items-stretch gap-4 overflow-x-auto pb-3 pt-1 pinspo-shelf-scroll"
              >
                {activeShelfCards.map((card) => (
                  <ProductCard key={card.id} product={card} compact />
                ))}
              </div>
            </div>
          ) : (
            <div className="rounded-2xl bg-white/80 border border-[#887D4C]/20 p-6 text-center text-sm text-[#6B605B]">
              No individual decor hotspots exceeded the detection threshold on this image — browse the full{" "}
              <Link to="/catalogue" className="text-[#D93027] font-semibold underline">
                Catalogue
              </Link>{" "}
              for matching pieces.
            </div>
          )}
        </div>
      ) : (
        /* "Buy Products" Direct Shop-the-Room View */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-5 rounded-3xl overflow-hidden bg-[#231F1D] border border-[#887D4C]/25 shadow-md sticky top-24">
            <img
              src={result.generated_image_url}
              alt="Styled Room Preview"
              className="w-full max-h-[460px] object-contain mx-auto"
            />
            <div className="p-4 bg-white border-t border-[#F5EDE4] flex items-center justify-between">
              <div>
                <p className="text-xs text-[#6B605B]">Complete Room Bundle</p>
                <p className="font-serif text-2xl font-bold text-[#231F1D]">
                  {totalLookPrice > 0 ? formatINR(totalLookPrice) : "Curated Picks"}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setViewMode("hotspots")}
                className="text-xs font-semibold text-[#D93027] hover:underline"
              >
                Back to Hotspots →
              </button>
            </div>
          </div>

          <div className="lg:col-span-7 space-y-3">
            {hotspots.map((hs, idx) => (
              <div
                key={`${hs.product_id}-buy-${idx}`}
                className="flex items-center gap-4 p-4 rounded-2xl bg-white border border-[#887D4C]/20 hover:border-[#E58575] shadow-sm transition"
              >
                <img
                  src={hs.product_image_url}
                  alt={hs.product_name}
                  className="w-20 h-20 rounded-xl object-contain bg-[#FCF8F4] p-1.5 border border-[#F5EDE4] shrink-0"
                />
                <div className="flex-1 min-w-0">
                  <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#718679]/15 text-[#718679]">
                    {hs.category}
                  </span>
                  <h4 className="font-medium text-sm sm:text-base text-[#231F1D] truncate mt-1">
                    {hs.product_name}
                  </h4>
                  <p className="font-bold text-[#231F1D] text-base mt-1">
                    {formatINR(hs.price)}
                  </p>
                </div>
                <a
                  href={hs.buy_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-full text-xs sm:text-sm font-semibold bg-[#D93027] hover:bg-[#B8251E] text-white shadow-sm shrink-0 transition"
                >
                  <span>Buy Now</span>
                  <ArrowUpRight className="w-4 h-4" />
                </a>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

/* Standalone route wrapper (/result/:jobId) for direct shareable links */
export const Result: React.FC = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const { phase, result, error, elapsedSeconds, loadExistingJob, loadDemoPreview } =
    useGenerationJob();

  useEffect(() => {
    if (jobId === "demo") {
      void loadDemoPreview();
    } else if (jobId) {
      void loadExistingJob(jobId);
    }
  }, [jobId, loadDemoPreview, loadExistingJob]);

  return (
    <main className="min-h-screen pt-24 pb-20 px-4 sm:px-8 max-w-6xl mx-auto">
      <div className="mb-6">
        <Link
          to="/visualize"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#6B605B] hover:text-[#231F1D]"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Generator
        </Link>
      </div>
      <ResultSection
        phase={phase}
        result={result}
        error={error}
        elapsedSeconds={elapsedSeconds}
        onRetryOrDemo={() => void loadDemoPreview()}
      />
    </main>
  );
};
