from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DB_HOST: str = 'localhost'
    DB_PORT: int = 3306
    DB_NAME: str = 'life_simulator'
    DB_USER: str = 'root'
    DB_PASS: str = 'FTCEJ3^bPDkC6p%p'
    JWT_SECRET: str = 'life_simulator_secret'
    JWT_EXPIRE_DAYS: int = 7
    AI_ENDPOINT: str = 'https://nayuyu.top/api/ai/external/chat'
    AI_API_KEY: str = 'nyai_878cb357a1bf0bc9b43a3aa3dfd49aafa3d13969fc922bbff8dcd6770bd5da60'
    AI_MODEL: str = 'MiniMax-M2.5-highspeed'
    AI_TEMPERATURE: float = 0.9
    AI_MAX_TOKENS: int = 2000
    REDIS_HOST: str = 'localhost'
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ''

    class Config:
        env_file = '.env'


settings = Settings()
