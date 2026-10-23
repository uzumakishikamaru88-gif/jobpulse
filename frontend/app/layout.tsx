import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'JobPulse — AI-Powered Job Alerts',
  description: 'Get personalized DS/ML/AI job alerts delivered to your Telegram. AI-scored against your resume.',
  viewport: 'width=device-width, initial-scale=1, maximum-scale=1',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{
          __html: `(function(){try{var t=localStorage.getItem('theme');if(t==='dark'||(!t&&window.matchMedia('(prefers-color-scheme:dark)').matches))document.documentElement.classList.add('dark')}catch(e){}})()`,
        }} />
      </head>
      <body className="min-h-screen antialiased bg-[var(--bg)] text-[var(--ink)]">{children}</body>
    </html>
  );
}