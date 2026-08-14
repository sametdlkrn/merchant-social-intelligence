import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        canvas: "#0a0c10",
        surface: "#12151b",
        surfaceElevated: "#181c24",
        border: "#262b35",
        borderStrong: "#3a4150",
        textPrimary: "#e7ebf3",
        textSecondary: "#8b93a5",
        textMuted: "#5b6172",
        accent: "#5fb9ff",
      },
      fontFamily: {
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
export default config;
