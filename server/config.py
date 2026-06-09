from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DB_HOST: str = 'localhost'
    DB_PORT: int = 3306
    DB_NAME: str = 'life_simulator'
    DB_USER: str = 'root'
    DB_PASS: str = 'FTCEJ3^bPDkC6p%p'
    JWT_SECRET: str = 'life_simulator_secret'
    JWT_EXPIRE_DAYS: int = 7
    AI_ENDPOINT: str = 'https://api.deepseek.com/v1/chat/completions'
    AI_API_KEY: str = ''
    AI_MODEL: str = 'deepseek-chat'
    AI_TEMPERATURE: float = 0.9
    AI_MAX_TOKENS: int = 1000000
    AI_ENABLE_THINKING: bool = False

    class Config:
        env_file = '.env'


settings = Settings()
