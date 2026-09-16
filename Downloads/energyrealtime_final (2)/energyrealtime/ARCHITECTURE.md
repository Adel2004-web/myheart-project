# Architecture — EnergyRealtime

## Vue d'ensemble

Le backend est organisé en **monolithe modulaire** : un seul déploiement (un
conteneur, une base de données), mais le code est structuré comme s'il
s'agissait de microservices — chaque domaine métier a son propre routeur,
ses propres responsabilités, et ne connaît pas les détails d'implémentation
des autres.

```
┌─────────────────────────────────────────────────────────┐
│                     FastAPI (main.py)                    │
│              authentification, CORS, WebSocket           │
├───────────────┬───────────────┬───────────────┬─────────┤
│  Service Auth  │ Service Données│Service Analyse│ Service │
│  /api/auth     │  /api/data     │ /api/analytics│ Alertes │
│                │                │               │/api/alerts│
│ • login        │ • mesures/recent│ • kpis       │ • log   │
│ • me           │ • pipeline/run  │ • models     │ • config│
└───────────────┴───────┬───────┴───────┬───────┴────┬────┘
                         │               │            │
                         ▼               ▼            ▼
                  ┌─────────────────────────────────────┐
                  │            PostgreSQL                │
                  │ dim_site, dim_capteur, fact_mesures,  │
                  │ fact_resultats, model_registry        │
                  └─────────────────────────────────────┘
```

## Pourquoi un monolithe modulaire plutôt que de vrais microservices ?

Avec un seul site et un seul capteur, découper en services réseau séparés
(chacun avec sa propre base, son propre déploiement, communiquant en HTTP/
message queue) ajouterait de la latence, de la complexité opérationnelle
(orchestration, découverte de service, gestion des pannes partielles) sans
bénéfice réel à cette échelle. Le découpage en services réseau devient
pertinent quand des **équipes différentes** doivent déployer et faire
évoluer leurs services indépendamment, ou quand des **charges très
différentes** justifient une mise à l'échelle séparée — aucun des deux
critères ne s'applique ici.

Le monolithe modulaire donne le même bénéfice de **clarté et de
responsabilité unique** (chaque service a un fichier, un préfixe d'API, un
rôle défini) tout en restant simple à déployer et à faire évoluer. C'est un
compromis reconnu (Martin Fowler l'appelle un "modular monolith") : la
frontière entre les services est déjà tracée dans le code, donc une
extraction vers de vrais microservices plus tard (si le besoin apparaît)
serait mécanique plutôt qu'une réécriture.

## Détail des services

### Service Auth (`app/auth_api.py`, `app/security.py`)
Authentification JWT, compte administrateur unique (pas de base
utilisateurs — le besoin réel est de protéger l'accès, pas de gérer des
rôles multiples). Le mot de passe est stocké hashé (bcrypt), jamais en
clair, y compris dans `.env`.

### Service Données (`app/data_api.py`, `app/data_cleaning.py`, `app/features.py`, `app/pipeline.py`)
Tout ce qui concerne la donnée brute : nettoyage, feature engineering,
insertion en base, lecture de l'historique. Ne fait aucune interprétation
(pas de score, pas de règle métier).

### Service Analyse (`app/analytics_api.py`, `app/model.py`, `app/rules.py`, `app/scoring.py`, `app/evaluation.py`, `app/registry.py`)
Interprétation des données : modèle Isolation Forest, règles métier,
évaluation, versioning des modèles, indicateurs de synthèse (KPIs).

### Service Alertes (`app/alerts_api.py`, `app/notifications.py`)
Journal des alertes et notifications externes (Slack/Discord). Ne calcule
jamais de score lui-même — il consomme les résultats déjà produits par le
service Analyse.

### Moteur temps réel (`app/realtime.py`, `app/simulator.py`)
Transversal aux trois services : à chaque tick, il génère un point
(simulateur), calcule ses features et son score (réutilise les fonctions du
service Analyse), le persiste (service Données), et déclenche une
notification si besoin (service Alertes) — avant de le diffuser via
WebSocket.

## Authentification

- Connexion : `POST /api/auth/login` → jeton JWT (valide 60 min par défaut)
- Toutes les routes `/api/data/*`, `/api/analytics/*`, `/api/alerts/*`
  exigent un jeton valide (header `Authorization: Bearer <token>`)
- Le WebSocket (`/ws/mesures`) exige le jeton en paramètre de requête
  (`?token=...`), seule option possible au moment du handshake WebSocket
- `/api/health` reste public (nécessaire au healthcheck Docker)

## Frontend

Application React séparée (`frontend/`), consommant l'API via HTTP/WebSocket
uniquement — aucun accès direct à la base de données. Le token JWT est
conservé côté client (`localStorage`) et joint à chaque appel.

## Observabilité (PB-16)

```
┌──────────┐   /metrics    ┌────────────┐   datasource   ┌─────────┐
│ backend  │ ────────────► │ prometheus │ ─────────────► │ grafana │
│          │  (scrape 15s) │            │                │         │
└──────────┘                └────────────┘                └─────────┘
```

- **Logs** : format JSON structuré (`app/logging_config.py`), un objet par ligne,
  exploitable par un agrégateur externe sans parsing fragile de texte libre.
- **Métriques** (`app/metrics.py`) : compteurs (requêtes HTTP, ticks, alertes),
  gauges (clients WebSocket, disponibilité DB, F1 du modèle), histogramme
  (latence HTTP). Le endpoint `/metrics` reste volontairement public — un
  scraper Prometheus n'a pas de moyen simple de porter un jeton JWT, et ces
  métriques ne contiennent aucune donnée métier sensible (que des compteurs).
- **Dashboard** : provisionné automatiquement (datasource + panels) au
  démarrage de Grafana, aucune configuration manuelle requise.

## Sauvegarde (PB-16)

Service `backup` dédié (image `postgres:16-alpine`, réutilise `pg_dump`/`psql`
déjà présents) : boucle infinie dump → purge des sauvegardes expirées → pause.
Volume séparé (`backup_data`), indépendant du volume de données actif
(`db_data`) — une corruption de la base ne peut pas entraîner la perte des
sauvegardes.
