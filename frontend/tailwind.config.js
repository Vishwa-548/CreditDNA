/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        // Brand neutrals
        ink: {
          DEFAULT: '#0A0A0F',
          light: '#1A1A2E',
        },
        slate: {
          950: '#0B0F1A',
        },
        // Score band colors (the only accent colors)
        strong: {
          DEFAULT: '#16A34A',
          light: '#DCFCE7',
          muted: '#4ADE80',
        },
        moderate: {
          DEFAULT: '#D97706',
          light: '#FEF3C7',
          muted: '#FCD34D',
        },
        weak: {
          DEFAULT: '#DC2626',
          light: '#FEE2E2',
          muted: '#F87171',
        },
      },
      animation: {
        'fade-in': 'fadeIn 0.4s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'pulse-slow': 'pulse 3s ease-in-out infinite',
        'score-fill': 'scoreFill 1.2s ease-out forwards',
      },
      keyframes: {
        fadeIn: {
          from: { opacity: '0' },
          to: { opacity: '1' },
        },
        slideUp: {
          from: { opacity: '0', transform: 'translateY(16px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        scoreFill: {
          from: { strokeDashoffset: '339.3' },
          to: { strokeDashoffset: 'var(--target-offset)' },
        },
      },
    },
  },
  plugins: [],
}
