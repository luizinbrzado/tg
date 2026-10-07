const BASE = '/api';

function getToken(): string | null {
  return localStorage.getItem('lupa_token');
}

function authHeaders(): HeadersInit {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...init.headers,
    },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error((body as { error?: string }).error ?? `HTTP ${res.status}`);
  }

  if (res.status === 204 || res.headers.get('content-length') === '0') {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

// ── auth ─────────────────────────────────────────────────────────────────────

export async function register(email: string, senha: string, nome?: string) {
  return request<{ token: string; email: string }>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, senha, nome }),
  });
}

export async function login(email: string, senha: string) {
  return request<{ token: string; email: string; papel?: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, senha }),
  });
}

// ── links ─────────────────────────────────────────────────────────────────────

export interface LinkSummary {
  slug: string;
  shortUrl: string;
  urlOriginal: string;
  status: string;
  erroMensagem: string | null;
  scoreFinal: number | null;
  tier: 'baixo' | 'alto' | 'critico' | null;
  criadoEm: string;
}

export interface HopDetail {
  sequencia: number;
  url: string;
  dominio: string;
  statusHttp: number;
  scoreParcial: number;
  analise: {
    sources?: Record<string, { score: number; max?: number; status: string; [k: string]: unknown }>;
  };
}

export async function logEvent(
  slug: string,
  tipo: 'clique_prosseguir' | 'clique_voltar',
): Promise<void> {
  await request(`/links/${slug}/event`, {
    method: 'POST',
    body: JSON.stringify({ tipo }),
  });
}

export async function retryLink(slug: string): Promise<void> {
  await request(`/links/${slug}/retry`, { method: 'POST' });
}

export async function deleteLink(slug: string): Promise<void> {
  await request(`/links/${slug}`, { method: 'DELETE' });
}

export interface LinkDetail extends LinkSummary {
  hopCritico: number | null;
  totalHops: number | null;
  fontes: Record<string, { score: number; max: number; status: string }> | null;
  hops: HopDetail[];
}

export async function createLink(url: string): Promise<LinkSummary> {
  return request<LinkSummary>('/links', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

export async function getUserLinks(): Promise<LinkSummary[]> {
  return request<LinkSummary[]>('/user/links');
}

export async function getLinkDetail(slug: string): Promise<LinkDetail> {
  return request<LinkDetail>(`/links/${slug}`);
}

// ── denúncias ─────────────────────────────────────────────────────────────────

export type Motivo = 'imita_instituicao' | 'pede_dados' | 'golpe_pix' | 'baixa_arquivo' | 'outro';
export type Vetor = 'whatsapp' | 'sms' | 'email' | 'redes_sociais' | 'outro' | 'nao_sei';
export interface ReportResult { status: 'registrada' | 'duplicada' }

export async function reportLink(
  slug: string,
  motivo: Motivo,
  vetor: Vetor | null,
  descricao: string,
): Promise<ReportResult> {
  return request<ReportResult>(`/links/${slug}/report`, {
    method: 'POST',
    body: JSON.stringify({ motivo, vetor, descricao: descricao || undefined }),
  });
}

export interface DenunciaResumo {
  slug: string;
  urlOriginal: string;
  scoreFinal: number | null;
  tier: string | null;
  pendentes: number;
  total: number;
  emRevisao: boolean;
  motivos: Record<string, number>;
  vetores: Record<string, number>;
  descricoes: string[];
  ultimaEm: string;
  decisao: 'pendente' | 'confirmada' | 'descartada';
}

export async function getAdminDenuncias(): Promise<{ limiar: number; links: DenunciaResumo[] }> {
  return request('/admin/denuncias');
}

export async function reviewDenuncia(slug: string, status: 'confirmada' | 'descartada'): Promise<void> {
  await request(`/admin/denuncias/${slug}`, { method: 'PATCH', body: JSON.stringify({ status }) });
}
