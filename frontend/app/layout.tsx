import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Callbird | Governed AI Voice Agents',
  description: 'AI voice agents that speak like people and obey like software. Policy is never in the prompt.',
  keywords: ['AI', 'voice agents', 'governed AI', 'policy engine', 'call center', 'automation'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
