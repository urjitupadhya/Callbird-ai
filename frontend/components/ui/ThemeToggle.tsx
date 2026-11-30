'use client';

import { useEffect, useState } from 'react';

export default function ThemeToggle() {
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'light') {
      root.setAttribute('data-theme', 'light');
    } else {
      root.removeAttribute('data-theme');
    }
  }, [theme]);

  return (
    <button
      onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
      className="w-10 h-10 rounded-full glass flex items-center justify-center hover:bg-callbird-teal/20 transition-colors"
      aria-label="Toggle theme"
    >
      <span className="text-lg">{theme === 'dark' ? '🌙' : '☀️'}</span>
    </button>
  );
}
