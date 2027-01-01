import { useCallback, useEffect, useState } from "react";
import type { Hotspot } from "../lib/api";

/**
 * Controls which single hotspot is currently active.
 * Hovering OR clicking a new hotspot replaces the active bottom product shelf (never stacks).
 */
export function useHotspotFocus(hotspots: Hotspot[]) {
  const [activeIndex, setActiveIndex] = useState<number>(0);

  useEffect(() => {
    setActiveIndex(0);
  }, [hotspots]);

  const focusHotspot = useCallback((index: number) => {
    setActiveIndex(index);
  }, []);

  const activeHotspot =
    hotspots.length > 0 && activeIndex >= 0 && activeIndex < hotspots.length
      ? hotspots[activeIndex]
      : hotspots[0] ?? null;

  return {
    activeIndex,
    activeHotspot,
    focusHotspot,
  };
}
