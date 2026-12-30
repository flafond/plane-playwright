from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PLANE_", env_file=".env", extra="ignore")

    base_url: str = "http://localhost"
    workspace_slug: str = "plane-tests"
    api_key: str = ""
    test_email: str = ""
    test_password: str = ""
    headed: bool = False


settings = Settings()
