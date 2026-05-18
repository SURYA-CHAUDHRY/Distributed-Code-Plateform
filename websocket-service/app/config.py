from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "redis://redis:6379/0"
    mongodb_uri: str = "mongodb://mongodb:27017/codeplatform"
    redis_channel_prefix: str = "submission:"
    cors_origins: str = "http://localhost,http://localhost:5173,http://localhost:80"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
