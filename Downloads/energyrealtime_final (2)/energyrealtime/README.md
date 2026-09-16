# EnergyRealtime

![CI](https://github.com/VOTRE-USER/VOTRE-REPO/actions/workflows/ci.yml/badge.svg)

Supervision énergétique temps réel — détection d'anomalies & alerting.
Architecture en **monolithe modulaire** (services Auth / Données / Analyse /
Alertes) — voir [ARCHITECTURE.md](./ARCHITECTURE.md) pour le détail.

## Démarrage rapide

```bash
cp .env.example .env          # adapter le mot de passe PostgreSQL
docker-compose up --build     # démarre db + backend + frontend
```

**Créer le compte administrateur** (obligatoire — sans ça, aucune route
protégée ni le dashboard ne fonctionnent) :
```bash
docker-compose exec backend python generate_password_hash.py "VotreMotDePasse"
```
Copiez la ligne `ADMIN_PASSWORD_HASH=...` affichée dans votre `.env`, puis :
```bash
docker-compose up -d --build
```

Vérifications :
- API : http://localhost:8000/api/health → `{"status": "ok", "database": "up", ...}`
- Doc OpenAPI : http://localhost:8000/docs
- Dashboard : http://localhost:5173 (connexion avec `admin` / le mot de passe choisi)

## Authentification

Compte administrateur unique, protégé par JWT. Toutes les routes `/api/data/*`,
`/api/analytics/*`, `/api/alerts/*`, et le WebSocket, exigent un jeton valide.

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"VotreMotDePasse"}'
# -> {"access_token": "...", "token_type": "bearer", "expires_in_minutes": 60}

curl http://localhost:8000/api/analytics/kpis \
  -H "Authorization: Bearer <token>"
```

## Vérifier le schéma (critère d'acceptation PB-04)

```bash
docker-compose exec backend python /app/../db/sanity_checks/check_schema.py
# ou, depuis l'hôte avec psycopg2 installé :
DATABASE_URL=postgresql://energy_user:change_me@localhost:5432/energyrealtime \
  python db/sanity_checks/check_schema.py
```

## Tests

```bash
docker-compose exec backend pytest
```

## Schéma de données (PB-04)

| Table | Rôle |
|---|---|
| `dim_site` | Référentiel des sites supervisés |
| `dim_capteur` | Référentiel des capteurs/canaux par site |
| `fact_mesures` | Série temporelle brute des mesures |
| `model_registry` | Traçabilité des modèles entraînés (PB-09) |
| `fact_resultats` | Scores d'anomalie + niveau d'alerte par mesure |

## Entraîner le modèle (PB-07 / PB-08)

Après avoir lancé `POST /api/pipeline/run` (PB-05) au moins une fois :

```bash
docker-compose exec backend python train.py
```

Ce script entraîne l'Isolation Forest (2 derniers mois réservés pour PB-10), calibre les
règles métier du dictionnaire des anomalies (PB-06), combine les deux, sauvegarde le
modèle versionné dans `model_registry`, et persiste les résultats dans `fact_resultats`.

Options :
```bash
python train.py --dataset app/data/features_dataset.parquet --test-months 2
```

## Persistance des données

- `db_data` : les tables PostgreSQL (mesures, résultats, modèles enregistrés).
- `backend_data` : le dataset de features (`app/data/features_dataset.parquet`) et les
  modèles entraînés (`app/data/models/*.pkl`). Ces fichiers survivent désormais aux
  rebuilds d'image (`docker-compose up --build`) grâce à ce volume — plus besoin de
  relancer `POST /api/pipeline/run` à chaque reconstruction.

## Temps réel (PB-11 / PB-12)

Un simulateur démarre automatiquement avec l'API (voir `REALTIME_ENABLED` dans `.env`) :
il génère une nouvelle mesure plausible toutes les `REALTIME_INTERVAL_SECONDS` secondes
(profil statistique appris sur l'historique réel), la score avec le modèle actif +
les règles métier, la persiste, et la diffuse à tous les clients connectés.

```
ws://localhost:8001/ws/mesures
```

Message diffusé à chaque tick :
```json
{
  "horodatage": "2024-09-06T00:10:00",
  "valeur_kw": 678.2,
  "score_anomalie": 0.264,
  "niveau_alerte": "normal",
  "regle_declenchee": null,
  "anomaly_injected": null
}
```

Une anomalie synthétique (`pic` ou `coupure`) est injectée occasionnellement
(`REALTIME_ANOMALY_PROBA`, 1 % par défaut) pour pouvoir démontrer les alertes sans
attendre un vrai incident — `anomaly_injected` distingue alors ce cas de démo d'une
vraie anomalie détectée en conditions réelles.

Statut du simulateur : `GET /api/realtime/status`.

Le simulateur démarre même sans modèle entraîné (diffuse les valeurs brutes, sans
score) — relancez `train.py` puis redémarrez le conteneur backend pour activer le scoring.

## Suivi en direct (PB-13, aperçu)

Page de suivi minimale, sans rien installer : `http://localhost:8001/live`
Affiche le flux WebSocket en direct (dernière valeur, score, niveau d'alerte,
historique des 25 derniers points, code couleur normal/warning/critical).

## Alerting externe (PB-14)

Une notification Slack et/ou Discord est envoyée automatiquement au passage
d'une mesure en niveau `critical` (jamais pour `warning`), avec anti-doublon :
une seule notification par épisode, plus un délai de garde de 30 min (temps
"métier" simulé) pour absorber le bruit si le niveau oscille.

Pour activer, dans `.env` :
```
NOTIFICATION_CHANNEL=slack        # ou discord, ou both
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
```
(`NOTIFICATION_CHANNEL=none` par défaut — aucun envoi tant que ce n'est pas configuré.)

## Dashboard de supervision (PB-13)

Application React séparée (Vite), dans `frontend/`. Consomme l'API REST du backend
(historique, journal des alertes, KPIs) et le canal WebSocket (PB-11) pour les mises
à jour en direct.

**Fonctionnalités :**
- Connexion protégée (voir section Authentification ci-dessus)
- 4 indicateurs de synthèse (puissance actuelle, score, alertes 24h, F1 du modèle)
- Graphique de tendance (courbe de charge) avec les anomalies marquées directement dessus
- Journal des alertes (warning/critical), mis à jour en temps réel

**Lancer en développement local** (hors Docker, pour itérer plus vite) :
```bash
cd frontend
cp .env.example .env      # ajuster les ports si besoin
npm install
npm run dev                # http://localhost:5173
```

**Via Docker** : le service `frontend` est inclus dans `docker-compose.yml` et démarre
automatiquement avec le reste (`docker-compose up -d --build`), accessible sur le port
`FRONTEND_PORT` (5173 par défaut) → `http://localhost:5173`.

Endpoints backend associés (protégés par authentification, cf. `ARCHITECTURE.md`) :
`GET /api/data/mesures/recent`, `GET /api/alerts/log`, `GET /api/analytics/kpis`.

## CI/CD (PB-15)

Un workflow GitHub Actions (`.github/workflows/ci.yml`) se déclenche à chaque push/PR
sur `main`, en 3 étapes séquentielles :

1. **Lint** — `ruff check` sur tout le code Python
2. **Tests** — la suite pytest complète (aucune base de données requise, tout est testé
   avec des fonctions pures / mocks)
3. **Build** — construction de l'image Docker backend + vérification qu'elle démarre
   correctement (dégradation propre même sans DB accessible, cf. PB-11)

Critère d'acceptation (PB-01) : pipeline verte sur push main.

### Mettre en place le dépôt GitHub

```bash
cd energyrealtime
git init
git add .
git commit -m "Initial commit — PB-01 à PB-15"
git branch -M main
git remote add origin https://github.com/VOTRE-USER/VOTRE-REPO.git
git push -u origin main
```

Puis mettez à jour le badge en haut de ce README avec votre `USER/REPO` réel.
Le workflow se lance automatiquement dès le premier push — onglet **Actions** du dépôt.

## Monitoring (PB-16)

**Logs structurés** — tous les logs applicatifs sont émis en JSON (un objet par ligne :
`timestamp`, `level`, `logger`, `message`, + contexte), exploitables directement par
un agrégateur (Loki, ELK, CloudWatch) plutôt que du texte libre :
```bash
docker-compose logs -f backend
```

**Métriques Prometheus** — exposées sur `GET /metrics` (public, pas d'authentification,
pour permettre le scraping) : requêtes HTTP, ticks temps réel, alertes par niveau,
clients WebSocket connectés, F1 du modèle actif, disponibilité de la base.

**Dashboard Grafana** — provisionné automatiquement au démarrage, aucune configuration
manuelle requise :
```
http://localhost:3000   (admin / admin par défaut — à changer via GRAFANA_ADMIN_PASSWORD)
```

**Prometheus** (interface brute, utile pour tester des requêtes PromQL) :
```
http://localhost:9090
```

## Sauvegarde PostgreSQL (PB-16)

Le service `backup` exécute un `pg_dump` compressé automatiquement (toutes les 24h par
défaut, `BACKUP_INTERVAL_SECONDS`), avec purge des sauvegardes de plus de 7 jours
(`BACKUP_RETENTION_DAYS`). Les fichiers sont stockés dans le volume Docker `backup_data`.

Lister les sauvegardes disponibles :
```bash
docker-compose exec backup ls -lh /backups
```

Restaurer une sauvegarde (⚠️ écrase les données actuelles) :
```bash
docker-compose exec backup sh /scripts/restore.sh /backups/energyrealtime_20260101T000000Z.sql.gz
```

Extraire une sauvegarde vers votre machine :
```bash
docker cp energyrealtime-backup:/backups/energyrealtime_20260101T000000Z.sql.gz .
```

## Prochaine étape

PB-17 (documentation), PB-18 (démo finale).
