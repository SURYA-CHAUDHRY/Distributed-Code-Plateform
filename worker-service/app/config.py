from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://mongodb:27017/codeplatform"
    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"
    redis_url: str = "redis://redis:6379/0"
    queue_name: str = "code_jobs"
    redis_channel_prefix: str = "submission:"
    execution_timeout_sec: int = 10
    max_output_bytes: int = 65536
    python_execution_image: str = "codeplatform-python:latest"
    node_execution_image: str = "codeplatform-node:latest"
    java_execution_image: str = "codeplatform-java:latest"
    cpp_execution_image: str = "codeplatform-cpp:latest"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
