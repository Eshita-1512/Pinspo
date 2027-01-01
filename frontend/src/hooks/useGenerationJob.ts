import { useCallback, useEffect, useRef, useState } from "react";
import {
  createGenerationJob,
  fetchJobResult,
  fetchJobStatus,
  fetchProducts,
  type Hotspot,
  type JobResultResponse,
  type Product,
} from "../lib/api";

export type GenerationPhase =
  | "idle"
  | "uploading"
  | "processing"
  | "done"
  | "failed";

const DEMO_IMAGE_URL =
  "https://images.unsplash.com/photo-1518455027359-f3f8164ba6bd?auto=format&fit=crop&w=1400&q=85";

export function useGenerationJob() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [phase, setPhase] = useState<GenerationPhase>("idle");
  const [result, setResult] = useState<JobResultResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState<number>(0);

  const pollTimerRef = useRef<number | null>(null);
  const clockTimerRef = useRef<number | null>(null);

  const clearTimers = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
    if (clockTimerRef.current !== null) {
      window.clearInterval(clockTimerRef.current);
      clockTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => clearTimers();
  }, [clearTimers]);

  const pollUntilComplete = useCallback(
    (id: string) => {
      clearTimers();
      const startedAt = Date.now();
      clockTimerRef.current = window.setInterval(() => {
        setElapsedSeconds(Math.floor((Date.now() - startedAt) / 1000));
      }, 1000);

      const check = async () => {
        try {
          const statusRes = await fetchJobStatus(id);
          if (statusRes.status === "done") {
            clearTimers();
            const finalResult = await fetchJobResult(id);
            setResult(finalResult);
            setPhase("done");
          } else if (statusRes.status === "failed") {
            clearTimers();
            setPhase("failed");
            setError(
              "The GPU generation server returned an error or is currently offline. Check your GPU endpoint or preview with Demo Space."
            );
          }
        } catch (err) {
          clearTimers();
          setPhase("failed");
          setError(
            err instanceof Error
              ? err.message
              : "Lost connection to the Pinspo backend."
          );
        }
      };

      void check();
      pollTimerRef.current = window.setInterval(() => {
        void check();
      }, 2400);
    },
    [clearTimers]
  );

  const startGeneration = useCallback(
    async (roomFile: File, styleFile: File) => {
      clearTimers();
      setError(null);
      setResult(null);
      setElapsedSeconds(0);
      setPhase("uploading");

      try {
        const created = await createGenerationJob(roomFile, styleFile);
        setJobId(created.job_id);
        setPhase("processing");
        pollUntilComplete(created.job_id);
      } catch (err) {
        setPhase("failed");
        setError(
          err instanceof Error
            ? err.message
            : "Could not reach backend at http://localhost:8000."
        );
      }
    },
    [clearTimers, pollUntilComplete]
  );

  const loadExistingJob = useCallback(
    async (id: string) => {
      clearTimers();
      setJobId(id);
      setError(null);
      setPhase("processing");
      pollUntilComplete(id);
    },
    [clearTimers, pollUntilComplete]
  );

  const loadDemoPreview = useCallback(async () => {
    clearTimers();
    setError(null);
    setPhase("uploading");
    try {
      // Load our verified generated study room job directly from the backend if available
      const latestDemoJobId = "d4a9bcda-0b8c-45ad-91ec-75328bbc5186";
      try {
        const realRes = await fetchJobResult(latestDemoJobId);
        if (realRes.hotspots.length > 0) {
          setResult(realRes);
          setJobId(latestDemoJobId);
          setPhase("done");
          return;
        }
      } catch {
        /* Fallback to curated Unsplash desk with verified object positions below */
      }

      const catalog = await fetchProducts({ limit: 80 });
      const byCategory = (cat: string): Product[] =>
        catalog.filter((p) => p.category.toLowerCase() === cat.toLowerCase());

      // Exact verified positions on DEMO_IMAGE_URL (1400x933 study desk)
      const spots: Array<{ cat: string; x: number; y: number }> = [
        { cat: "Plants", x: 20.5, y: 52.0 },
        { cat: "Monitor stand", x: 50.0, y: 63.5 },
        { cat: "Table Lamp", x: 81.0, y: 45.0 },
      ];

      const builtHotspots: Hotspot[] = spots
        .map((slot, idx) => {
          const matches = byCategory(slot.cat);
          const pool = matches.length > 0 ? matches : catalog.slice(idx * 5, idx * 5 + 6);
          const lead = pool[0];
          if (!lead) return null;
          return {
            x_percent: slot.x,
            y_percent: slot.y,
            product_id: lead.id,
            product_name: lead.name,
            product_image_url: lead.image_url,
            price: lead.price,
            category: lead.category,
            buy_link: lead.buy_link,
            confidence_score: 0.92 - idx * 0.03,
            similar_products: pool.slice(0, 6).map((p, sIdx) => ({
              product_id: p.id,
              name: p.name,
              category: p.category,
              price: p.price,
              image_url: p.image_url,
              buy_link: p.buy_link,
              confidence_score: 0.92 - sIdx * 0.02,
            })),
          };
        })
        .filter((h): h is Hotspot => h !== null);

      setResult({
        generated_image_url: DEMO_IMAGE_URL,
        hotspots: builtHotspots,
      });
      setJobId("demo-showcase");
      setPhase("done");
    } catch {
      setPhase("failed");
      setError("Start the FastAPI backend on port 8000 to load live catalog matches.");
    }
  }, [clearTimers]);

  const resetJob = useCallback(() => {
    clearTimers();
    setJobId(null);
    setResult(null);
    setError(null);
    setElapsedSeconds(0);
    setPhase("idle");
  }, [clearTimers]);

  return {
    jobId,
    phase,
    result,
    error,
    elapsedSeconds,
    startGeneration,
    loadExistingJob,
    loadDemoPreview,
    resetJob,
  };
}
