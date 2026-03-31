from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    gemini_api_key: str
    retrieval_score_threshold: float
    chunk_size: int
    chunk_overlap: int

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()