from pydantic_settings import BaseSettings , SettingsConfigDict



class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env",)

    db_host: str = "127.0.0.1"
    db_port: int = 3309
    db_user: str = "coffee2"

    db_password: str = "coffee2"
    db_name: str = "coffee2"
    db_pool_size: int = 6

    log_json: bool = False
    log_level: str = "INFO"

settings = Settings()


