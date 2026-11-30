import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#090d16",
        card: "#0f172a",
        "card-hover": "#162038",
        border: "#1e293b",
        primary: {
          DEFAULT: "#0ea5e9", // Sky cyan
          foreground: "#ffffff",
          glow: "rgba(14, 165, 233, 0.15)",
        },
        profit: "#10b981", // Emerald
        loss: "#f43f5e",   // Rose
        muted: "#64748b",
      },
      fontFamily: {
        mono: ["var(--font-mono)", "JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
export default config;
