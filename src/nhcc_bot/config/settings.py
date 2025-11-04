import os
from dataclasses import dataclass
from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    GOOGLE_API_CREDENTIALS: str = os.getenv("GOOGLE_API_CREDENTIALS", "")
    CALENDAR_ID: str = os.getenv("CALENDAR_ID", "")


settings = Settings()

