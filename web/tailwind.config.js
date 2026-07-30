/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#020A12",
        bg2: "#061421",
        card: "rgba(7, 25, 39, 0.82)",
        edge: "rgba(30, 157, 210, 0.25)",
        primary: "#20C8F6",
        teal: "#19E3D0",
        sky: "#83E6FF",
        ok: "#4ADE9B",
        warn: "#FF8A32",
        crit: "#FF4E3D",
        ink: "#E5F4FA",
        muted: "#7F9BAB",
      },
      fontFamily: {
        sans: ["Inter", "Manrope", "system-ui", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 10px 40px rgba(1, 8, 15, 0.55)",
        glow: "0 0 24px rgba(32, 200, 246, 0.18)",
      },
    },
  },
  plugins: [],
};
