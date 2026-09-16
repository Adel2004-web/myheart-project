"""
PB-16 — Métriques Prometheus (exposées sur /metrics, scrapées par prometheus/).

Design : un seul registre par défaut (prometheus_client.REGISTRY), pas de
dépendance à l'ORM ni à la DB — ce module est délibérément indépendant du
reste de l'application pour pouvoir être importé partout sans cycle.
"""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

# --- HTTP (rempli par le middleware, main.py) ---
http_requests_total = Counter(
    "energyrealtime_http_requests_total",
    "Nombre de requêtes HTTP traitées",
    ["method", "path", "status"],
)

http_request_duration_seconds = Histogram(
    "energyrealtime_http_request_duration_seconds",
    "Durée des requêtes HTTP",
    ["method", "path"],
)

# --- Temps réel (PB-11/PB-12, rempli par app/realtime.py) ---
realtime_ticks_total = Counter(
    "energyrealtime_realtime_ticks_total",
    "Nombre de points générés par le simulateur temps réel",
)

realtime_tick_errors_total = Counter(
    "energyrealtime_realtime_tick_errors_total",
    "Nombre de ticks ayant levé une exception (capturée, boucle non interrompue)",
)

alerts_total = Counter(
    "energyrealtime_alerts_total",
    "Nombre d'alertes détectées, par niveau",
    ["niveau"],
)

websocket_clients = Gauge(
    "energyrealtime_websocket_clients",
    "Nombre de clients WebSocket actuellement connectés",
)

# --- État applicatif (rempli à la demande, ex. dans /api/health) ---
database_up = Gauge(
    "energyrealtime_database_up",
    "1 si la connexion PostgreSQL est disponible, 0 sinon",
)

model_f1_critical = Gauge(
    "energyrealtime_model_f1_critical",
    "F1-score du modèle actif sur les alertes critical (dernière évaluation, PB-10)",
)
