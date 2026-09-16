const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8001";
const WS_BASE = import.meta.env.VITE_WS_BASE_URL || "ws://localhost:8001";
const TOKEN_STORAGE_KEY = "energyrealtime_token";

let onUnauthorized = null;

export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn;
}

export function getToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

async function getJSON(path) {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (res.status === 401) {
    clearToken();
    onUnauthorized?.();
    throw new Error("Session expirée, veuillez vous reconnecter.");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Erreur ${res.status}`);
  }
  return res.json();
}

export async function login(username, password) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Identifiants invalides.");
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

export function logout() {
  clearToken();
}

// Service "Analyse" — indicateurs de synthèse
export function fetchKpis() {
  return getJSON("/api/analytics/kpis");
}

// Service "Données" — historique des mesures
export function fetchMesuresRecentes(limit = 300) {
  return getJSON(`/api/data/mesures/recent?limit=${limit}`);
}

// Service "Alertes" — journal
export function fetchAlertes(limit = 50) {
  return getJSON(`/api/alerts/log?limit=${limit}`);
}

/**
 * Ouvre le canal temps réel (PB-11) et appelle onPoint(point) à chaque nouveau
 * point diffusé. Se reconnecte automatiquement en cas de coupure. Le jeton est
 * transmis en paramètre de requête (un WebSocket ne porte pas de header).
 * Retourne une fonction de nettoyage à appeler dans un useEffect.
 */
export function connectRealtime(onPoint, onStatusChange) {
  let ws = null;
  let reconnectTimer = null;
  let stopped = false;

  function connect() {
    if (stopped) return;
    const token = getToken();
    if (!token) {
      onStatusChange?.("disconnected");
      return;
    }
    ws = new WebSocket(`${WS_BASE}/ws/mesures?token=${encodeURIComponent(token)}`);

    ws.onopen = () => onStatusChange?.("connected");
    ws.onclose = (event) => {
      onStatusChange?.("disconnected");
      if (event.code === 4401) {
        onUnauthorized?.();
        return; // jeton invalide/expiré : ne pas boucler, l'utilisateur doit se reconnecter
      }
      if (!stopped) reconnectTimer = setTimeout(connect, 3000);
    };
    ws.onerror = () => ws.close();
    ws.onmessage = (event) => {
      try {
        onPoint(JSON.parse(event.data));
      } catch {
        // message malformé, ignoré
      }
    };
  }

  connect();

  return () => {
    stopped = true;
    if (reconnectTimer) clearTimeout(reconnectTimer);
    ws?.close();
  };
}
