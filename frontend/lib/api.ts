const API_BASE = process.env.NEXT_PUBLIC_API_URL || '';

export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  const params = new URLSearchParams(window.location.search);
  const tokenFromUrl = params.get('token');
  if (tokenFromUrl) {
    localStorage.setItem('token', tokenFromUrl);
    window.history.replaceState({}, '', window.location.pathname);
    return tokenFromUrl;
  }
  return localStorage.getItem('token');
}

export function setToken(token: string) {
  localStorage.setItem('token', token);
}

export function clearToken() {
  localStorage.removeItem('token');
}

async function apiFetch(path: string, options: RequestInit = {}): Promise<any> {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || 'API Error');
  }
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return res.json();
  }
  return res.text();
}

export const api = {
  getMe: () => apiFetch('/api/auth/me'),
  toggleActive: () => apiFetch('/api/auth/toggle-active', { method: 'PUT' }),
  getConfig: () => apiFetch('/api/config'),
  updateConfig: (data: any) => apiFetch('/api/config', { method: 'PUT', body: JSON.stringify(data) }),
  getCompanies: () => apiFetch('/api/config/companies'),
  getDefaultKeywords: () => apiFetch('/api/config/keywords/defaults'),
  getLatestJobs: (limit = 100) => apiFetch(`/api/jobs/latest?limit=${limit}`),
  testTelegram: (chat_id: string) => apiFetch('/api/telegram/test', { method: 'POST', body: JSON.stringify({ chat_id }) }),
  uploadResume: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const token = getToken();
    const headers: Record<string, string> = {};
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}/api/config/resume-upload`, { method: 'POST', headers, body: formData });
    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || 'Upload failed');
    }
    return res.json();
  },
  clearResume: () => apiFetch('/api/config/resume', { method: 'DELETE' }),
  generateVerifyToken: () => apiFetch('/api/config/generate-verify-token', { method: 'POST' }),
  disconnectTelegram: () => apiFetch('/api/config/disconnect-telegram', { method: 'POST' }),
  googleLoginUrl: () => `${API_BASE}/api/auth/google`,
};