from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongodb_uri: str
    mongodb_db_name: str = "broscode"
    openai_api_key: str = ""
    groq_api_key: str = ""
    gmail_address: str = ""
    gmail_app_password: str = ""
    # .env file mein variable ka naam JWT_SECRET_KEY hai (JWT_SECRET nahi),
    # isliye alias use kar rahe hain — warna pydantic isko match nahi kar
    # pata aur chup-chaap default insecure value use kar leta (security bug tha).
    jwt_secret: str = Field(
        default="change-this-secret-in-production-please",
        alias="JWT_SECRET_KEY",
    )

    # Ye base URL forgot-password email ke andar reset link banane ke
    # kaam aati hai. Local testing ke liye default theek hai, lekin
    # jab tum ye app kahin live (server/domain) pe daalo ge to .env
    # mein APP_BASE_URL ko apni asal domain se replace kar dena.
    app_base_url: str = "http://127.0.0.1:8000"

    class Config:
        env_file = ".env"
        extra = "ignore"  # .env mein extra variables hon to crash na ho


settings = Settings()