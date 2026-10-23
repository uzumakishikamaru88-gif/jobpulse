/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: "var(--ink)",
        accent: "var(--accent)",
        muted: "var(--text-muted)",
        surface: { 1: "var(--surface-1)", 2: "var(--surface-2)" },
        "text-secondary": "var(--text-secondary)",
        "text-success": "var(--text-success)",
        "bg-accent": "var(--bg-accent)",
        "bg-success": "var(--bg-success)",
        "border-strong": "var(--border-strong)",
        "fill-primary": "var(--fill-primary)",
      },
      borderRadius: {
        card: "12px",
        chip: "6px",
      },
      fontSize: {
        "t-stat": ["22px", { fontWeight: "500" }],
        "t-stat-label": ["12px", { lineHeight: "1.3" }],
      },
    },
  },
  plugins: [],
};