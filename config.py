from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    USE_VERTEX: bool = False
    GCP_PROJECT: str = ""
    GCS_BUCKET: str = ""
    TAVILY_API_KEY: str

    class Config:
        env_file = ".env"


settings = Settings()
