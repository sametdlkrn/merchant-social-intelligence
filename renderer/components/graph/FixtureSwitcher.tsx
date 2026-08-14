"use client";

import { FIXTURES } from "@/lib/fixtures";

export interface FixtureSwitcherProps {
  activeKey: string;
  onSelect: (key: string) => void;
}

/**
 * Development-only fixture selector (spec section 55) — must never render
 * in a production build.
 */
export function FixtureSwitcher({ activeKey, onSelect }: FixtureSwitcherProps) {
  if (process.env.NODE_ENV === "production") return null;

  return (
    <div className="flex items-center gap-1 rounded-md border border-border bg-surface/90 px-2 py-1.5 text-[11px]">
      <span className="text-textMuted mr-1 uppercase tracking-wide text-[10px]">Fixture</span>
      {FIXTURES.map((f) => (
        <button
          key={f.key}
          onClick={() => onSelect(f.key)}
          className={`px-2 py-1 rounded text-[10.5px] ${
            activeKey === f.key ? "bg-accent/20 text-accent border border-accent/40" : "text-textSecondary hover:text-textPrimary"
          }`}
        >
          {f.label}
        </button>
      ))}
    </div>
  );
}
