import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'midnight-void': 'var(--color-void)',
        'midnight-bg': 'var(--color-bg)',
        'primary-teal': 'var(--color-primary)',
        'accent-amber': 'var(--color-accent)',
        'danger-crimson': 'var(--color-danger)',
        'safe-green': 'var(--color-safe)',
        'text-main': 'var(--color-text)',
        'text-muted': 'var(--color-text-muted)',
      },
      fontFamily: {
        display: ['Space Grotesk', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      fontSize: {
        'display': 'clamp(3rem, 9vw, 11rem)',
      },
      letterSpacing: {
        'display': '-0.04em',
      },
    },
  },
  plugins: [],
};

export default config;
