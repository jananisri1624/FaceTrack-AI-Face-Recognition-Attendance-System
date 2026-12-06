/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0B1020",
          900: "#11182B",
          800: "#1A233A",
          700: "#24304D",
        },
        electric: {
          500: "#3B82F6",
          400: "#60A5FA",
        },
        violetaccent: {
          500: "#8B5CF6",
          400: "#A78BFA",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
