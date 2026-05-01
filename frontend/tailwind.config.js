/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#070811',
          900: '#0b0d18',
          800: '#11142a',
          700: '#181b35',
          600: '#222648',
          500: '#2c3055',
          400: '#3a4070',
        },
        accent: {
          50: '#eef1ff',
          100: '#dde3ff',
          200: '#b9c4ff',
          300: '#8e9fff',
          400: '#6a7eff',
          500: '#4b5dff',
          600: '#3243f0',
          700: '#2733c2',
          800: '#1d2592',
          900: '#131871',
        },
        success: '#22c55e',
        warning: '#f59e0b',
        danger: '#ef4444',
        muted: '#64748b',
      },
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          'Segoe UI',
          'Roboto',
          'Helvetica Neue',
          'Arial',
        ],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(108,126,255,0.18), 0 8px 28px -10px rgba(75,93,255,0.55)',
      },
      backgroundImage: {
        'grid-fade':
          'radial-gradient(circle at 1px 1px, rgba(108,126,255,0.08) 1px, transparent 0)',
        'aurora':
          'radial-gradient(60% 80% at 80% 0%, rgba(106,126,255,0.18) 0%, transparent 60%), radial-gradient(50% 60% at 20% 100%, rgba(34,197,94,0.12) 0%, transparent 60%)',
      },
    },
  },
  plugins: [],
};
