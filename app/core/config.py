from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "LLM Workflow Automation Service"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/workflow_db"
    sync_database_url: str = "postgresql://postgres:postgres@localhost:5432/workflow_db"
    openai_api_key: str = "your-openai-api-key"
    openai_base_url: str = "https://api.openai.com/v1"
    chat_model: str = "gpt-4o-mini"

    class Config:
        env_file = ".env"


settings = Settings()
