"use client";

import { createContext, useContext } from "react";

/**
 * Development-only "Debug Graph" toggle (spec section 56). Reads id /
 * depth / importance / semantic_type on node cards. Must never be on by
 * default in a production build.
 */
export const DebugModeContext = createContext(false);

export function useDebugMode(): boolean {
  return useContext(DebugModeContext);
}
