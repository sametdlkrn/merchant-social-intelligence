/**
 * Merchant domain visibility config (spec section 34). Only SHOW_DOMAIN
 * is wired as the development default; the config exists so a future
 * social-facing surface can switch modes without a data model change.
 */
export type DomainVisibilityMode = "SHOW_DOMAIN" | "ANONYMIZE_DOMAIN" | "HIDE_DOMAIN";

export const DEFAULT_DOMAIN_VISIBILITY: DomainVisibilityMode = "SHOW_DOMAIN";

export function applyDomainVisibility(label: string, mode: DomainVisibilityMode): string {
  switch (mode) {
    case "HIDE_DOMAIN":
      return "Merchant";
    case "ANONYMIZE_DOMAIN":
      return anonymize(label);
    case "SHOW_DOMAIN":
    default:
      return label;
  }
}

function anonymize(label: string): string {
  // Deterministic, non-reversible-looking placeholder — same input always
  // maps to the same output within a session, without exposing the real
  // domain string.
  let hash = 0;
  for (let i = 0; i < label.length; i++) hash = (hash * 31 + label.charCodeAt(i)) >>> 0;
  return `Merchant #${hash % 9000 + 1000}`;
}
