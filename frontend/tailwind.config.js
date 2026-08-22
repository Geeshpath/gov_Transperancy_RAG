/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0a0e14",
          900: "#0f1420",
          800: "#161d2b",
          700: "#1f2937",
          600: "#2d3748",
        },
        parchment: {
          50: "#faf9f6",
          100: "#f2f0e9",
          200: "#e5e1d3",
        },
        accent: {
          500: "#3b6fd6",
          600: "#2d5bc4",
          700: "#2447a3",
        },
        signal: {
          amber: "#c9822a",
          green: "#2f8f5b",
          red: "#c14343",
        },
      },
      fontFamily: {
        serif: ["'Source Serif 4'", "Georgia", "serif"],
        sans: ["'Inter'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
