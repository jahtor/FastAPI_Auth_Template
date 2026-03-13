from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8'
    )

    secret_key: SecretStr
    algorithm: str = 'HS256'
    access_token_expire_minutes: int = 15

    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str

    yandex_client_id: str
    yandex_client_secret: str
    yandex_redirect_uri: str

# загружаем конфиг из .env
settings = Settings() # type: ignore[call-arg]