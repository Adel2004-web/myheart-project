from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuration centralisée, lue depuis les variables d'environnement (.env)."""

    database_url: str = "postgresql://energy_user:change_me@db:5432/energyrealtime"
    env: str = "dev"

    # PB-11/PB-12 — simulateur temps réel
    realtime_enabled: bool = True
    realtime_interval_seconds: float = 5.0       # 1 tick = 1 nouvelle mesure simulée (10 min "métier")
    realtime_anomaly_proba: float = 0.01         # probabilité d'anomalie injectée par tick (démo)

    # PB-14 — alerting externe
    notification_channel: str = "none"           # 'slack' | 'discord' | 'both' | 'none'
    slack_webhook_url: str = ""
    discord_webhook_url: str = ""

    # PB-13 — origines autorisées pour le dashboard React (séparées par des virgules)
    cors_origins: str = "*"

    # Authentification — compte admin unique (voir generate_password_hash.py)
    admin_username: str = "admin"
    admin_password_hash: str = "$2b$12$4d42wbe7ppeJrrwP7hTuxO3wgtiiqlGoLwbhL6exWI8hBkIlomdsG"
    jwt_secret_key: str = "change_me_in_production"
    jwt_expire_minutes: int = 60

    # PB-16 — observabilité
    log_level: str = "INFO"

    @property
    def cors_allow_origins(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
