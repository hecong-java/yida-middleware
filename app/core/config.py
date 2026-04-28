from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables.

    Required fields (no default) will cause ValidationError at startup
    if missing from both environment and .env file (fail-fast per D-06).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Authentication ---
    # API Key for YiDa inbound requests (Header: X-API-Key)
    API_KEY: str

    # --- Kingdee K3 Cloud ---
    KINGDEE_HOST: str
    KINGDEE_APP_ID: str
    KINGDEE_APP_SECRET: str
    KINGDEE_IDENTITY: str
    KINGDEE_API_PREFIX: str = "/kapi/v2/lyw8/"

    # --- DingTalk / YiDa ---
    DINGTALK_APP_KEY: str
    DINGTALK_APP_SECRET: str
    DINGTALK_HOST: str = "https://oapi.dingtalk.com"
    YIDA_HOST: str = "https://api.dingtalk.com"

    # --- Kingdee (continued) ---
    KINGDEE_USERNAME: str
    KINGDEE_ACCOUNT_ID: str
    KINGDEE_WEBHOOK_SECRET: str = ""

    # --- YiDa (continued) ---
    YIDA_APP_TYPE: str = ""
    YIDA_FORM_UUID: str = ""
    YIDA_SYSTEM_TOKEN: str = ""
    YIDA_USER_ID: str = ""

    # --- Database ---
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/middleware.db"

    # --- Admin JWT ---
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480  # 8 hours

    # --- DingTalk Alert Webhook ---
    DINGTALK_WEBHOOK_URL: str = ""
    DINGTALK_WEBHOOK_SECRET: str = ""

    # --- Server ---
    LOG_LEVEL: str = "INFO"
    SERVER_PORT: int = 8000
    LOG_DIR: str = ""


# Module-level singleton -- fails at import time if required vars are missing
settings = Settings()
