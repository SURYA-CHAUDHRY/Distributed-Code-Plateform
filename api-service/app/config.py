from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://mongodb:27017/codeplatform"
    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"
    queue_name: str = "code_jobs"
    max_code_bytes: int = 32768
    cors_origins: str = "http://localhost,http://localhost:5173,http://localhost:80"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
