-- ============================================================================
-- EnergyRealtime — Schéma PostgreSQL (PB-04)
-- Exécuté automatiquement au premier démarrage du conteneur PostgreSQL
-- (mécanisme /docker-entrypoint-initdb.d/ de l'image officielle postgres).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- dim_site : référentiel des sites supervisés
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_site (
    site_id         SERIAL PRIMARY KEY,
    nom             VARCHAR(120) NOT NULL,
    type_site       VARCHAR(50)  NOT NULL,   -- ex: 'tertiaire', 'industriel'
    ville           VARCHAR(120),
    fuseau_horaire  VARCHAR(50)  NOT NULL DEFAULT 'Europe/Paris',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- dim_capteur : référentiel des capteurs/canaux rattachés à un site
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_capteur (
    capteur_id      SERIAL PRIMARY KEY,
    site_id         INTEGER NOT NULL REFERENCES dim_site(site_id) ON DELETE CASCADE,
    nom             VARCHAR(120) NOT NULL,          -- ex: 'Canal 1'
    logical_name    VARCHAR(50),                     -- code DLMS/COSEM, ex: '1.1.1.27.0.255'
    grandeur        VARCHAR(120) NOT NULL,           -- ex: 'Puissance Active Import Triphasée'
    unite           VARCHAR(20)  NOT NULL,           -- ex: 'kW'
    actif           BOOLEAN      NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (site_id, nom)
);

-- ----------------------------------------------------------------------------
-- fact_mesures : série temporelle brute des mesures (historique + temps réel)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fact_mesures (
    mesure_id       BIGSERIAL PRIMARY KEY,
    capteur_id      INTEGER      NOT NULL REFERENCES dim_capteur(capteur_id) ON DELETE CASCADE,
    horodatage      TIMESTAMPTZ  NOT NULL,
    valeur          NUMERIC(10, 3) NOT NULL,
    source          VARCHAR(20)  NOT NULL DEFAULT 'import',  -- 'import' | 'simulateur' | 'live'
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (capteur_id, horodatage)
);

CREATE INDEX IF NOT EXISTS idx_fact_mesures_horodatage ON fact_mesures (horodatage);
CREATE INDEX IF NOT EXISTS idx_fact_mesures_capteur ON fact_mesures (capteur_id, horodatage DESC);

-- ----------------------------------------------------------------------------
-- model_registry : traçabilité des modèles entraînés (PB-09)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS model_registry (
    model_id         SERIAL PRIMARY KEY,
    nom              VARCHAR(120) NOT NULL DEFAULT 'isolation_forest',
    version          VARCHAR(50)  NOT NULL UNIQUE,   -- ex: horodatage '20240905_143000'
    chemin_fichier   VARCHAR(255) NOT NULL,           -- chemin du .pkl
    metriques        JSONB,                            -- {"f1": 0.63, "precision": ..., "recall": ...}
    date_entrainement TIMESTAMPTZ NOT NULL DEFAULT now(),
    statut           VARCHAR(20)  NOT NULL DEFAULT 'inactif'
                     CHECK (statut IN ('actif', 'inactif'))
);

-- ----------------------------------------------------------------------------
-- fact_resultats : sorties du pipeline de détection (score ML + règles métier)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fact_resultats (
    resultat_id       BIGSERIAL PRIMARY KEY,
    mesure_id         BIGINT      NOT NULL REFERENCES fact_mesures(mesure_id) ON DELETE CASCADE,
    model_id          INTEGER     REFERENCES model_registry(model_id),
    score_anomalie    NUMERIC(5, 4),                    -- score normalisé [0,1]
    niveau_alerte     VARCHAR(20) NOT NULL DEFAULT 'normal'
                      CHECK (niveau_alerte IN ('normal', 'warning', 'critical')),
    regle_declenchee  VARCHAR(50),                       -- ex: 'pic', 'derive', 'nuit', 'capteur_mort'
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (mesure_id)
);

CREATE INDEX IF NOT EXISTS idx_fact_resultats_niveau ON fact_resultats (niveau_alerte);

-- ----------------------------------------------------------------------------
-- Données de référence (seed) — issues de PB-02
-- ----------------------------------------------------------------------------
INSERT INTO dim_site (nom, type_site, ville, fuseau_horaire)
VALUES ('Bâtiment tertiaire - Site 1', 'tertiaire', 'À préciser', 'Europe/Paris')
ON CONFLICT DO NOTHING;

INSERT INTO dim_capteur (site_id, nom, logical_name, grandeur, unite)
SELECT site_id, 'Canal 1', '1.1.1.27.0.255', 'Puissance Active Import Triphasée', 'kW'
FROM dim_site WHERE nom = 'Bâtiment tertiaire - Site 1'
ON CONFLICT DO NOTHING;
