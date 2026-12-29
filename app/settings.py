from pydantic_settings import BaseSettings , SettingsConfigDict



class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env",extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 3309
    db_user: str 


    db_password: str 
    db_name: str 
    db_pool_size: int = 6
    admin_password: str

    log_json: bool = False
    log_level: str = "INFO"

settings = Settings()

# added admin password 