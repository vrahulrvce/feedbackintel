from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://feedback:feedback@localhost/feedbackintel"
    ollama_url: str = "http://localhost:11434"
    llm_model: str = "llama3"
    embed_model: str = "nomic-embed-text"

    top_k: int = 12               # feedback items retrieved per theme
    max_themes: int = 4           # max sub-themes planner produces
    min_relevance_score: float = 0.45  # topic anchor cosine similarity — below this = off-topic


settings = Settings()
