from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    use_ollama: bool = True
    app_env: str = "development"
    log_level: str = "INFO"
    history_path: str = "data/review_history.json"
    confidence_threshold: float = 0.65

    base_dir: Path = Path(__file__).resolve().parents[2]
    data_dir: Path = base_dir / "data"
    prompts_dir: Path = base_dir / "prompts"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
