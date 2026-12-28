"""Settings read from backend/.env; never hard-code credentials."""

from pathlib import Path
from urllib.parse import quote_plus

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "rentapp"
    db_password: SecretStr = SecretStr("")
    db_name: str = "rentdb_dev"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    mysql_bin_dir: str = ""

    def _url_for(self, name: str) -> str:
        password = quote_plus(self.db_password.get_secret_value())
        return (
            f"mysql+pymysql://{self.db_user}:{password}"
            f"@{self.db_host}:{self.db_port}/{name}?charset=utf8mb4"
        )

    @property
    def database_url(self) -> str:
        return self._url_for(self.db_name)

    def test_database_url(self) -> str:
        """Return a URL for the test database (rentdb_dev -> rentdb_test)."""
        if self.db_name.endswith("_test"):
            name = self.db_name
        elif self.db_name.endswith("_dev"):
            name = self.db_name[:-4] + "_test"
        else:
            name = self.db_name + "_test"
        if not name.endswith("_test"):
            raise ValueError("Test database name must end with _test")
        return self._url_for(name)

    def __repr__(self) -> str:
        return f"Settings(db_host={self.db_host!r}, db_name={self.db_name!r})"


settings = Settings()
