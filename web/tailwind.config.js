/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#02050B",
        bg2: "#071321",
        card: "rgba(7, 21, 36, 0.76)",
        edge: "rgba(86, 214, 255, 0.18)",
        primary: "#47D7FF",
        teal: "#6FFFD2",
        sky: "#B9F0FF",
        ok: "#64F5B3",
        warn: "#FFB24A",
        crit: "#FF5B4D",
        ink: "#ECF8FF",
        muted: "#8CA8B7",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "Segoe UI", "sans-serif"],
        display: ["Space Grotesk", "Manrope", "system-ui", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        card: "0 24px 70px rgba(0, 3, 8, 0.42)",
        glow: "0 0 34px rgba(71, 215, 255, 0.2)",
      },
    },
  },
  plugins: [],
};
