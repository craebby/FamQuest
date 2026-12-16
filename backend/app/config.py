from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# Lokal liegt die .env im Repo-Wurzelverzeichnis; im Container kommt alles aus der Umgebung.
REPO_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT_ENV, extra="ignore")

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "famquest"
    postgres_password: str = ""
    postgres_db: str = "famquest"

    # Verzeichnis mit dem gebauten Frontend; leer = nur API (lokale Entwicklung mit Vite).
    static_dir: Path | None = None
    # debug, info, warning, error, critical; debug protokolliert z. B. die eingegebene E-Mail
    # bei fehlgeschlagenen Anmeldungen.
    log_level: str = "info"
    upload_dir: Path = Path("data/uploads")

    # Öffentliche Adresse der App, z. B. "https://familie.example.com". Optional; ohne sie wird die
    # Adresse aus der Anfrage (bzw. den Proxy-Headern) gebildet. Nötig für die Google-Anmeldung,
    # wenn der Reverse Proxy Schema oder Host nicht zuverlässig weitergibt.
    public_url: str = ""

    # Google Kalender (Phase 2). Ohne diese drei Werte ist der Kalender abgeschaltet.
    google_client_id: str = ""
    google_client_secret: str = ""
    # Beliebige lange Zufallszeichenkette; verschlüsselt die OAuth-Tokens in der Datenbank.
    token_encryption_key: str = ""
    # Abstand der Kalender-Synchronisation im Hintergrund in Minuten; 0 = aus.
    calendar_sync_minutes: int = 5
    # Abstand des Mealie-Abgleichs im Hintergrund in Minuten; 0 = aus (nur von Hand).
    mealie_sync_minutes: int = 10

    # Öffentliche Demo: "de" oder "en" = Sprache der Beispielfamilie, leer = aus. Die Demo legt die
    # Familie selbst an, setzt sie alle `demo_reset_minutes` Minuten zurück und sperrt Aktionen,
    # die anderen Besuchern schaden könnten (PIN ändern, Bilder hochladen …). Siehe README.
    demo_mode: Literal["", "de", "en"] = ""
    demo_reset_minutes: int = 60

    # Mehrere Familien auf einer Installation (Phase 17): Das Login entscheidet die Familie, jede
    # hat ihre eigene Datenbank. Aus = genau eine Familie wie bisher, ohne zentrale Datenbank.
    multi_family: bool = False

    @property
    def central_db(self) -> str:
        """Zentrale Datenbank mit der Familien- und Kontenliste (nur bei MULTI_FAMILY)."""
        return f"{self.postgres_db}_central"

    @property
    def calendar_configured(self) -> bool:
        return bool(
            self.google_client_id and self.google_client_secret and self.token_encryption_key
        )

    def database_url(self, database: str | None = None) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=database or self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
