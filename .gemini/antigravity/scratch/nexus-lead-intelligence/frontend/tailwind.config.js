/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        nexus: {
          bg: "#070b14",
          surface: "#0d1424",
          panel: "#111b30",
          border: "#1e2d4a",
          accent: "#38bdf8",
          blue: "#3b82f6",
        },
      },
    },
  },
  plugins: [],
};
