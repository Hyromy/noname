from pathlib import Path
from typing import Annotated, Self

from pydantic import (
    Field,
    field_validator,
    model_validator,
)
from pydantic_settings import (
    BaseSettings,
    NoDecode,
    SettingsConfigDict,
)

BASE_DIR = Path(__file__).resolve().parent.parent


class _Env(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent / ".env",
        extra="ignore",
    )

    DEBUG: bool = Field(False)
    SECRET_KEY: str = Field("", repr=False)
    ALLOWED_HOSTS: Annotated[list[str], NoDecode] = Field([])

    DB_NAME: str = Field("")
    DB_USER: str = Field("")
    DB_PASS: str = Field("", repr=False)
    DB_HOST: str = Field("")
    DB_PORT: int = Field(5432)

    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def split_host(cls, value: object) -> object:
        if isinstance(value, str):
            return [host.strip() for host in value.split(",") if host.strip()]

        return value

    @model_validator(mode="after")
    def validate_environment(self) -> Self:
        if self.DEBUG:
            self.SECRET_KEY = self.SECRET_KEY or "insecure-secret"
            self.ALLOWED_HOSTS = self.ALLOWED_HOSTS or ["localhost", "127.0.0.1"]

            return self

        errs: list[str] = []

        if len(self.SECRET_KEY) <= 64:
            errs.append("SECRET_KEY must be more than 64 characters")
        if not self.ALLOWED_HOSTS:
            errs.append("ALLOWED_HOSTS mustn't be empty")
        for name in ("DB_NAME", "DB_USER", "DB_PASS", "DB_HOST", "DB_PORT"):
            if not getattr(self, name):
                errs.append(f"{name} mustn't be empty")

        if errs:
            raise ValueError(f"Invalid env config with DEBUG=False: {'; '.join(errs)}")

        return self


ENV = _Env()
