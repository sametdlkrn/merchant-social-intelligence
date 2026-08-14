"use client";

import { createContext, useContext } from "react";
import { ZOOM_LEVELS, type ZoomLevel } from "./semanticZoom";

/** Current semantic zoom level (spec sections 8-9), read by Explore node
 * components to decide how much detail to render. */
export const ZoomLevelContext = createContext<ZoomLevel>(ZOOM_LEVELS.NODE);

export function useZoomLevel(): ZoomLevel {
  return useContext(ZoomLevelContext);
}
