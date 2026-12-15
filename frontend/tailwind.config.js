/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        // GitHub Dark: canvas #0d1117, subtle panels #161b22, blue accent.
        surface: {
          DEFAULT: "#0d1117", // page canvas
          inset: "#010409", // header bar / sunken areas
          elevated: "#161b22", // panels (output)
          raised: "#21262d", // dropdown trigger + menu (above elevated)
          border: "#30363d", // dividers / panel borders
          borderStrong: "#6e7681", // hover / emphasized border
        },
        accent: {
          DEFAULT: "#2f81f7", // GitHub link/action blue
          hover: "#1f6feb",
        },
      },
      fontFamily: {
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
