import Link from 'next/link';
import { ThemeToggle } from '@/components/ThemeToggle';

export default function Home() {
  return (
    <main className="min-h-screen max-w-4xl mx-auto px-4 sm:px-6 py-8">
      {/* Theme toggle — top right */}
      <div className="flex justify-end mb-2">
        <ThemeToggle />
      </div>

      {/* Hero — two column */}
      <div className="grid grid-cols-1 md:grid-cols-[1.1fr_1fr] gap-8 md:gap-8 items-center pb-8">
        <div>
          <div className="inline-flex items-center gap-1.5 bg-bg-accent text-accent text-[11px] px-2.5 py-1 rounded-chip mb-4">
            ⚡ 33+ companies tracked every 3h
          </div>
          <h1 className="text-[28px] sm:text-[32px] font-medium leading-tight text-ink mb-3">
            Your AI job search,<br />on autopilot
          </h1>
          <p className="text-[15px] text-text-secondary leading-relaxed mb-6">
            Scraped, scored against your resume, delivered straight to Telegram. No app to check.
          </p>
          <Link
            href="/login"
            className="inline-flex items-center gap-2 bg-fill-primary text-white border-none px-5 h-10 rounded-md text-sm font-medium hover:bg-accent/90 transition mb-7"
          >
            <svg className="w-4 h-4" viewBox="0 0 24 24">
              <path fill="currentColor" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
              <path fill="currentColor" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.15-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
              <path fill="currentColor" d="M5.85 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.82-.62z"/>
              <path fill="currentColor" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.67 2.84C6.71 7.31 9.14 5.38 12 5.38z"/>
            </svg>
            Sign in with Google
          </Link>
          <div className="flex gap-7">
            <div><p className="text-lg font-medium text-ink">33+</p><p className="text-[11px] text-muted mt-0.5">Companies</p></div>
            <div><p className="text-lg font-medium text-ink">1-10</p><p className="text-[11px] text-muted mt-0.5">AI score</p></div>
            <div><p className="text-lg font-medium text-ink">3h</p><p className="text-[11px] text-muted mt-0.5">Refresh</p></div>
          </div>
        </div>

        {/* Telegram mock preview */}
        <div className="bg-surface-1 rounded-2xl p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-full bg-accent flex items-center justify-center text-sm">🤖</div>
            <p className="text-[13px] font-medium text-ink">JobPulse Bot</p>
          </div>
          <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-xl p-3 mb-2">
            <div className="flex justify-between items-center mb-1.5">
              <p className="text-[13px] font-medium text-ink">Google</p>
              <span className="bg-bg-success text-text-success text-[11px] px-2 py-0.5 rounded-chip font-medium">Score 9</span>
            </div>
            <p className="text-[13px] text-ink mb-1">Senior Data Scientist, ML</p>
            <p className="text-[11px] text-muted">Bengaluru · Posted 4h ago</p>
          </div>
          <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-xl p-3">
            <div className="flex justify-between items-center mb-1.5">
              <p className="text-[13px] font-medium text-ink">Swiggy</p>
              <span className="bg-bg-accent text-accent text-[11px] px-2 py-0.5 rounded-chip font-medium">Score 8</span>
            </div>
            <p className="text-[13px] text-ink mb-1">NLP Engineer</p>
            <p className="text-[11px] text-muted">Remote · Posted 1h ago</p>
          </div>
        </div>
      </div>

      {/* Features — 3 cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pb-4">
        <div className="bg-surface-1 rounded-xl p-4 transition hover:translate-y-[-2px] hover:shadow-md cursor-default">
          <div className="text-xl mb-2.5">🔍</div>
          <p className="text-sm font-medium text-ink mb-1">33+ companies</p>
          <p className="text-[13px] text-text-secondary">Google, Amazon, Swiggy and more, scraped every 3 hours.</p>
        </div>
        <div className="bg-surface-1 rounded-xl p-4 transition hover:translate-y-[-2px] hover:shadow-md cursor-default">
          <div className="text-xl mb-2.5">✨</div>
          <p className="text-sm font-medium text-ink mb-1">AI resume scoring</p>
          <p className="text-[13px] text-text-secondary">Every listing scored 1-10 against your actual resume.</p>
        </div>
        <div className="bg-surface-1 rounded-xl p-4 transition hover:translate-y-[-2px] hover:shadow-md cursor-default">
          <div className="text-xl mb-2.5">⚙️</div>
          <p className="text-sm font-medium text-ink mb-1">Manage from Telegram</p>
          <p className="text-[13px] text-text-secondary">Pause, add keywords, add companies — no dashboard needed.</p>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-gray-200 dark:border-[var(--border-color)] py-6 text-center text-xs text-muted">
        JobPulse — Built with ❤️ for job seekers
      </footer>
    </main>
  );
}