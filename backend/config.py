from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    finnhub_api_key: str = ""
    fmp_api_key: str = ""
    marketaux_api_key: str = ""
    gemini_api_key: str = ""
    database_url: str = "sqlite:///./plasius.db"

    finnhub_calls_per_minute: int = 55
    fmp_calls_per_day: int = 240
    marketaux_calls_per_day: int = 90

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
