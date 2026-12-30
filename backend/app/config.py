from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "sqlite:///./nutriprompt.db"
    jwt_secret: str = Field(min_length=32)
    session_days: int = 7
    cookie_secure: bool = False
    llm_api_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 180
    frontend_dist: Path = ROOT / "frontend" / "dist"

    @property
    def llm_configured(self) -> bool:
        return all(v.strip() for v in (self.llm_api_url, self.llm_api_key, self.llm_model))
