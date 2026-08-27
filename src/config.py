import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # PostgreSQL Warehouse Configuration
    POSTGRES_USER: str = Field(default="postgres")
    POSTGRES_PASSWORD: str = Field(default="postgres")
    POSTGRES_DB: str = Field(default="flight_warehouse")
    POSTGRES_PORT: int = Field(default=5432)
    POSTGRES_HOST: str = Field(default="postgres")
    POSTGRES_LOCAL_HOST: str = Field(default="localhost")
    POSTGRES_LOCAL_PORT: int = Field(default=5433)

    # MinIO S3 Lake Configuration
    MINIO_ROOT_USER: str = Field(default="minioadmin")
    MINIO_ROOT_PASSWORD: str = Field(default="minioadmin")
    MINIO_PORT: int = Field(default=9000)
    MINIO_CONSOLE_PORT: int = Field(default=9001)
    MINIO_ENDPOINT: str = Field(default="http://minio:9000")
    MINIO_LOCAL_ENDPOINT: str = Field(default="http://localhost:9002")
    MINIO_BUCKET_NAME: str = Field(default="flight-lake")
    AWS_ACCESS_KEY_ID: str = Field(default="minioadmin")
    AWS_SECRET_ACCESS_KEY: str = Field(default="minioadmin")
    AWS_DEFAULT_REGION: str = Field(default="us-east-1")

    # Pipeline Settings
    LOG_LEVEL: str = Field(default="INFO")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def postgres_uri(self) -> str:
        is_docker = os.getenv("RUNNING_IN_DOCKER") or os.path.exists("/.dockerenv")
        host = self.POSTGRES_HOST if is_docker else self.POSTGRES_LOCAL_HOST
        port = self.POSTGRES_PORT if is_docker else self.POSTGRES_LOCAL_PORT
        return f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{host}:{port}/{self.POSTGRES_DB}"

    @property
    def s3_endpoint_url(self) -> str:
        if os.getenv("RUNNING_IN_DOCKER") or os.path.exists("/.dockerenv"):
            return self.MINIO_ENDPOINT
        return self.MINIO_LOCAL_ENDPOINT

settings = Settings()
