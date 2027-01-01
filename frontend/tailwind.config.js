/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        pinspo: {
          sage: "#718679",
          olive: "#887D4C",
          gold: "#EDB95E",
          peach: "#F7BAA7",
          coral: "#E58575",
          crimson: "#D93027",
          cream: "#FCF8F4",
          linen: "#F5EDE4",
          ink: "#231F1D",
          muted: "#6B605B",
        },
      },
      fontFamily: {
        serif: ['"Cormorant Garamond"', "Georgia", "serif"],
        sans: ['"Plus Jakarta Sans"', "system-ui", "sans-serif"],
      },
      keyframes: {
        floatSlow: {
          "0%, 100%": { transform: "translate(0px, 0px) scale(1)" },
          "50%": { transform: "translate(18px, -16px) scale(1.05)" },
        },
        pulseRing: {
          "0%": { transform: "scale(0.95)", opacity: "0.85" },
          "70%": { transform: "scale(1.9)", opacity: "0" },
          "100%": { transform: "scale(1.9)", opacity: "0" },
        },
      },
      animation: {
        "float-slow": "floatSlow 11s ease-in-out infinite",
        "pulse-ring": "pulseRing 2.1s cubic-bezier(0.22, 1, 0.36, 1) infinite",
      },
    },
  },
  plugins: [],
};
