'use client';

import { useEffect, useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { api, getToken, clearToken } from '@/lib/api';
import Link from 'next/link';
import { ThemeToggle } from '@/components/ThemeToggle';

interface User {
  id: number;
  email: string;
  name: string;
}

interface Config {
  companies: string[];
  keywords: string[];
  frequency: number;
  notify_hour_1: number;
  notify_hour_2: number;
  telegram_chat_id: string;
  telegram_verified: boolean;
  verify_pending: boolean;
  resume_text: string;
  optional_zen_api_key: string;
  max_days: number;
}

export default function Dashboard() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [config, setConfig] = useState<Config | null>(null);
  const [companies, setCompanies] = useState<string[]>([]);
  const [defaultKeywords, setDefaultKeywords] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [newKeyword, setNewKeyword] = useState('');
  const [error, setError] = useState('');
  const [dirty, setDirty] = useState(false);
  const [verifyUrl, setVerifyUrl] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [showCompanySearch, setShowCompanySearch] = useState(false);
  const [companySearch, setCompanySearch] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);

  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      router.push('/login');
      return;
    }
    Promise.all([
      api.getMe().then(u => { setUser(u); setIsActive(u.is_active); }).catch(() => { clearToken(); router.push('/login'); }),
      api.getConfig().then(setConfig).catch(() => {}),
      api.getCompanies().then(r => setCompanies(r.companies)).catch(() => {}),
      api.getDefaultKeywords().then(r => setDefaultKeywords(r.keywords)).catch(() => {}),
    ]).finally(() => setLoading(false));
  }, [router]);

  useEffect(() => {
    if (!verifyUrl) return;
    pollRef.current = setInterval(async () => {
      try {
        const fresh = await api.getConfig();
        if (fresh.telegram_verified) {
          update('telegram_verified', true);
          update('telegram_chat_id', fresh.telegram_chat_id);
          update('verify_pending', false);
          setVerifyUrl('');
          if (pollRef.current) clearInterval(pollRef.current);
        }
      } catch {}
    }, 3000);
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [verifyUrl]);

  const update = (field: keyof Config, value: any) => {
    setConfig(prev => prev ? { ...prev, [field]: value } : null);
    setDirty(true);
    setSavedMsg('');
  };
  const clamp = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v)) || min;

  const addCompany = (name: string) => {
    if (!config || config.companies.includes(name)) return;
    update('companies', [...config.companies, name].sort());
  };
  const removeCompany = (name: string) => {
    if (!config) return;
    update('companies', config.companies.filter(c => c !== name));
  };
  const addKeyword = () => {
    if (!newKeyword.trim() || !config) return;
    if (config.keywords.includes(newKeyword.toLowerCase().trim())) return;
    update('keywords', [...config.keywords, newKeyword.toLowerCase().trim()]);
    setNewKeyword('');
  };
  const removeKeyword = (kw: string) => {
    if (!config) return;
    update('keywords', config.keywords.filter(k => k !== kw));
  };
  const selectAllCompanies = () => update('companies', [...companies].sort());
  const deselectAllCompanies = () => update('companies', []);

  const save = async () => {
    if (!config) return;
    setSaving(true); setError('');
    try { await api.updateConfig(config); setDirty(false); setSavedMsg('Saved!'); }
    catch (e: any) { setError(e.message); }
    setSaving(false);
  };

  const testTelegram = async () => {
    if (!config?.telegram_chat_id) return;
    try { await api.testTelegram(config.telegram_chat_id); setSavedMsg('Test sent!'); setTimeout(() => setSavedMsg(''), 3); }
    catch (e: any) { setError(e.message); }
  };

  const toggleNotifications = async () => {
    try { const r = await api.toggleActive(); setIsActive(r.is_active); setSavedMsg(r.message); setTimeout(() => setSavedMsg(''), 3); }
    catch (err: any) { setError(err.message); }
  };

  const logout = () => { clearToken(); router.push('/'); };

  if (loading) return <main className="min-h-screen flex items-center justify-center"><div className="text-muted">Loading…</div></main>;
  if (!user || !config) return null;

  const filteredCompanies = companies.filter(c =>
    !config.companies.includes(c) && c.toLowerCase().includes(companySearch.toLowerCase())
  );

  return (
    <main className="min-h-screen max-w-4xl mx-auto px-4 sm:px-6 py-6">
      {/* Header */}
      <div className="flex justify-between items-center mb-5">
        <div>
          <p className="text-[15px] font-medium text-accent">JobPulse</p>
          <p className="text-xs text-muted mt-0.5">{user.email}</p>
        </div>
        <div className="flex gap-2">
          <ThemeToggle />
          <button
            onClick={toggleNotifications}
            className={`h-8 px-3 text-xs rounded-md font-medium transition ${
              isActive ? 'bg-amber-50 text-amber-700 hover:bg-amber-100 dark:bg-amber-900/30 dark:text-amber-400' : 'bg-green-50 text-green-700 hover:bg-green-100 dark:bg-green-900/30 dark:text-green-400'
            }`}
          >
            {isActive ? '⏸ Pause' : '▶ Resume'}
          </button>
          <button onClick={logout} className="h-8 px-3 text-xs rounded-md border border-gray-200 dark:border-[var(--border-color)] hover:bg-gray-50 dark:hover:bg-[var(--surface-1)] text-ink">Sign out</button>
        </div>
      </div>

      {/* Stats bar */}
      <div className="grid grid-cols-3 gap-3 mb-5">
        <div className="bg-surface-1 rounded-xl p-3 sm:p-4">
          <p className="text-xs text-muted mb-1">Companies</p>
          <p className="text-t-stat text-ink">{config.companies.length} <span className="text-[13px] text-muted font-normal">/ {companies.length}</span></p>
        </div>
        <div className="bg-surface-1 rounded-xl p-3 sm:p-4">
          <p className="text-xs text-muted mb-1">Keywords</p>
          <p className="text-t-stat text-ink">{config.keywords.length}</p>
        </div>
        <div className={`rounded-xl p-3 sm:p-4 ${config.telegram_verified ? 'bg-bg-success' : 'bg-surface-1'}`}>
          <p className={`text-xs mb-1 ${config.telegram_verified ? 'text-text-success' : 'text-muted'}`}>Telegram</p>
          <p className={`text-sm font-medium mt-1.5 ${config.telegram_verified ? 'text-text-success' : 'text-muted'}`}>
            {config.telegram_verified ? '✅ Connected' : 'Not connected'}
          </p>
        </div>
      </div>

      <>
          {/* Two-column settings */}
          <div className="grid grid-cols-1 md:grid-cols-[1.3fr_1fr] gap-4">
            {/* Left column: Companies + Keywords */}
            <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4 sm:p-5">
              <div className="flex justify-between items-center mb-3">
                <p className="text-sm font-medium text-ink">Companies</p>
                <p className="text-xs text-muted">{config.companies.length} of {companies.length} selected</p>
              </div>
              <div className="flex flex-wrap gap-1.5 mb-3 min-h-[28px]">
                {config.companies.map(c => (
                  <span key={c} className="inline-flex items-center gap-1 bg-bg-accent text-accent text-xs px-2.5 py-1 rounded-chip">
                    {c}
                    <button onClick={() => removeCompany(c)} className="text-accent/60 hover:text-accent min-w-[18px] h-[18px] inline-flex items-center justify-center">&times;</button>
                  </span>
                ))}
                <button onClick={() => { setShowCompanySearch(true); setCompanySearch(''); }} className="inline-flex items-center gap-1 border border-dashed border-border-strong text-text-secondary text-xs px-2.5 py-1 rounded-chip hover:border-accent hover:text-accent transition">
                  + Add company
                </button>
              </div>

              <p className="text-sm font-medium text-ink mb-2 mt-4">Keywords</p>
              <div className="flex flex-wrap gap-1.5 mb-3 min-h-[28px]">
                {config.keywords.map(kw => (
                  <span key={kw} className="inline-flex items-center gap-1 bg-surface-1 text-xs px-2.5 py-1 rounded-chip">
                    {kw}
                    <button onClick={() => removeKeyword(kw)} className="text-muted hover:text-ink min-w-[18px] h-[18px] inline-flex items-center justify-center">&times;</button>
                  </span>
                ))}
              </div>
              <div className="flex gap-2">
                <input type="text" value={newKeyword} onChange={e => setNewKeyword(e.target.value)} onKeyDown={e => e.key === 'Enter' && addKeyword()}
                  placeholder="Add keyword" className="flex-1 h-8 px-3 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md focus:border-accent focus:outline-none bg-transparent text-ink" />
                <button onClick={addKeyword} className="h-8 px-3 text-xs bg-bg-accent text-accent rounded-md hover:bg-accent/10">Add</button>
                <button onClick={() => update('keywords', [...defaultKeywords])} className="h-8 px-2 text-xs text-muted hover:text-ink">Reset</button>
              </div>
            </div>

            {/* Right column: Telegram + Frequency */}
            <div className="space-y-4">
              <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4 sm:p-5">
                <p className="text-sm font-medium text-ink mb-3">Telegram delivery</p>
                {config.telegram_verified ? (
                  <>
                    <div className="flex items-center gap-2 bg-surface-1 rounded-md px-3 py-2 mb-3">
                      <span className="text-sm text-muted">🔒</span>
                      <span className="text-xs text-text-secondary truncate">{config.telegram_chat_id}</span>
                      <span className="ml-auto text-[11px] text-text-success font-medium">Verified</span>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={testTelegram} className="flex-1 h-8 text-xs bg-bg-accent text-accent rounded-md hover:bg-accent/10">Send test</button>
                      <button onClick={async () => { try { await api.disconnectTelegram(); update('telegram_verified', false); update('telegram_chat_id', ''); } catch (err: any) { setError(err.message); } }} className="h-8 px-3 text-xs text-red-600 hover:bg-red-50 rounded-md">Disconnect</button>
                    </div>
                  </>
                ) : (
                  <div className="text-center">
                    {verifyUrl ? (
                      <div className="space-y-2">
                        <a href={verifyUrl} target="_blank" rel="noreferrer" className="block w-full h-8 flex items-center justify-center bg-accent text-white text-xs rounded-md hover:bg-accent/90">Open Telegram to Verify</a>
                        <p className="text-[11px] text-muted">Return here — auto-detected in 3s</p>
                        <button onClick={() => setVerifyUrl('')} className="text-[11px] text-muted hover:underline">Cancel</button>
                      </div>
                    ) : (
                      <button onClick={async () => { setVerifying(true); try { const r = await api.generateVerifyToken(); setVerifyUrl(r.url); update('verify_pending', true); } catch (err: any) { setError(err.message); } setVerifying(false); }}
                        disabled={verifying} className="w-full h-8 bg-accent text-white text-xs rounded-md hover:bg-accent/90 disabled:opacity-50">
                        {verifying ? 'Generating…' : 'Connect Telegram'}
                      </button>
                    )}
                  </div>
                )}
              </div>

              <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4 sm:p-5">
                <p className="text-sm font-medium text-ink mb-3">Frequency</p>
                <div className="flex gap-2 mb-3">
                  {[1, 2].map(f => (
                    <button key={f} onClick={() => update('frequency', f)}
                      className={`flex-1 h-8 text-xs rounded-md font-medium transition ${
                        config.frequency === f ? 'bg-bg-accent text-accent border border-accent' : 'border border-gray-200 dark:border-[var(--border-color)] text-text-secondary hover:border-gray-300'
                      }`}
                    >{f === 1 ? 'Once' : 'Twice'}</button>
                  ))}
                </div>
                <p className="text-xs text-muted mb-1">Time (IST)</p>
                <div className="flex gap-2">
                  <input type="number" min={0} max={23} value={config.notify_hour_1} onChange={e => update('notify_hour_1', clamp(parseInt(e.target.value), 0, 23))}
                    className="w-full h-8 px-2 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md focus:border-accent focus:outline-none bg-transparent text-ink" />
                  {config.frequency === 2 && (
                    <input type="number" min={0} max={23} value={config.notify_hour_2} onChange={e => update('notify_hour_2', clamp(parseInt(e.target.value), 0, 23))}
                      className="w-full h-8 px-2 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md focus:border-accent focus:outline-none bg-transparent text-ink" />
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Advanced section */}
          <div className="mt-4">
            <button onClick={() => setShowAdvanced(!showAdvanced)} className="flex items-center gap-1 text-xs text-muted hover:text-ink transition">
              {showAdvanced ? '▼' : '▶'} Advanced
            </button>
            {showAdvanced && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-3">
                <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4">
                  <p className="text-sm font-medium text-ink mb-2">Max job age (days)</p>
                  <input type="number" min={1} max={90} value={config.max_days} onChange={e => update('max_days', clamp(parseInt(e.target.value), 1, 90))}
                    className="w-24 h-8 px-2 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md bg-transparent text-ink" />
                </div>
                <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4">
                  <p className="text-sm font-medium text-ink mb-2">Resume (for AI scoring)</p>
                  <label className="inline-block h-8 px-3 text-xs bg-bg-accent text-accent rounded-md cursor-pointer hover:bg-accent/10 leading-8">
                    {config.resume_text ? 'Replace PDF' : 'Upload PDF'}
                    <input type="file" accept=".pdf" className="hidden" onChange={async (e) => {
                      const file = e.target.files?.[0]; if (!file) return;
                      try { const r = await api.uploadResume(file); update('resume_text', r.text); setSavedMsg(`Parsed ${r.chars} chars`); setTimeout(() => setSavedMsg(''), 3); }
                      catch (err: any) { setError(err.message); }
                    }} />
                  </label>
                  {config.resume_text && (
                    <>
                      <span className="text-[11px] text-muted ml-2">{config.resume_text.length} chars</span>
                      <button onClick={async () => { try { await api.clearResume(); update('resume_text', ''); } catch (err: any) { setError(err.message); } }}
                        className="ml-2 text-[11px] text-red-600 hover:underline">Remove</button>
                    </>
                  )}
                </div>
                <div className="bg-surface-2 border border-gray-200 dark:border-[var(--border-color)] rounded-card p-4">
                  <p className="text-sm font-medium text-ink mb-2">Custom LLM key (optional)</p>
                  <input type="password" value={config.optional_zen_api_key} onChange={e => update('optional_zen_api_key', e.target.value)}
                    placeholder="Your OpenRouter key" className="w-full h-8 px-2 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md bg-transparent text-ink" />
                </div>
              </div>
            )}
          </div>

          {/* Save */}
          <div className="sticky bottom-0 bg-white dark:bg-[var(--bg)] py-3 mt-4 border-t border-gray-200 dark:border-[var(--border-color)]">
            <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
              <button onClick={save} disabled={saving || !dirty}
                className="w-full sm:w-auto h-9 px-8 bg-fill-primary text-white text-xs font-medium rounded-md hover:bg-accent/90 disabled:opacity-50">
                {saving ? 'Saving…' : dirty ? 'Save Settings' : 'Saved'}
              </button>
              {savedMsg && !dirty && <span className="text-xs font-medium text-text-success bg-bg-success px-3 py-1 rounded-full">{savedMsg}</span>}
              {error && <span className="text-xs text-red-500">{error}</span>}
            </div>
          </div>
      </>

      {/* Company search popup */}
      {showCompanySearch && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh]" onClick={() => setShowCompanySearch(false)}>
          <div className="bg-white dark:bg-[var(--surface-1)] rounded-card shadow-lg border border-gray-200 dark:border-[var(--border-color)] w-full max-w-md mx-4 p-4" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-medium text-ink">Add companies</p>
              <button onClick={() => setShowCompanySearch(false)} className="text-muted hover:text-ink text-lg leading-none">&times;</button>
            </div>
            <input type="text" value={companySearch} onChange={e => setCompanySearch(e.target.value)} placeholder="Search..." autoFocus
              className="w-full h-9 px-3 text-xs border border-gray-200 dark:border-[var(--border-color)] rounded-md mb-2 focus:border-accent focus:outline-none bg-transparent text-ink" />
            <div className="flex gap-2 mb-3">
              <button onClick={selectAllCompanies} className="text-[11px] text-accent hover:underline">Select all</button>
              <button onClick={deselectAllCompanies} className="text-[11px] text-muted hover:underline">Clear all</button>
            </div>
            <div className="max-h-64 overflow-y-auto space-y-0.5">
              {filteredCompanies.map(c => (
                <button key={c} onClick={() => addCompany(c)}
                  className="w-full text-left px-2 py-1.5 text-xs rounded hover:bg-bg-accent hover:text-accent transition">{c}</button>
              ))}
              {filteredCompanies.length === 0 && <p className="text-xs text-muted px-2 py-3">No matching companies</p>}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}