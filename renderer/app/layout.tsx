import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Merchant Intelligence — Graph Renderer",
  description: "Interactive Intelligence Graph Renderer (V6) for Merchant Intelligence story output.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="bg-canvas text-textPrimary antialiased">{children}</body>
    </html>
  );
}
