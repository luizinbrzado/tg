const TOKEN_KEY = 'lupa_token';
const EMAIL_KEY = 'lupa_email';
const PAPEL_KEY = 'lupa_papel';

export function saveSession(token: string, email: string, papel?: string) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(EMAIL_KEY, email);
  if (papel) localStorage.setItem(PAPEL_KEY, papel);
  else localStorage.removeItem(PAPEL_KEY);
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(EMAIL_KEY);
  localStorage.removeItem(PAPEL_KEY);
}

export function getEmail(): string | null {
  return localStorage.getItem(EMAIL_KEY);
}

export function isLoggedIn(): boolean {
  return !!localStorage.getItem(TOKEN_KEY);
}

// Só controla a visibilidade do link no menu; a autorização real é feita pelo backend (403).
export function isAdmin(): boolean {
  return localStorage.getItem(PAPEL_KEY) === 'admin';
}
