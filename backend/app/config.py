from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    app_name = "剧本思路开发小程序 API"
    version = "0.1.0"
    database_url = os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'data.db').as_posix()}"
    seed_demo = os.getenv("SEED_DEMO", "1").lower() not in ("0", "false", "no")
    llm_api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    )
    llm_base_url = os.getenv("LLM_BASE_URL") or (
        "https://api.deepseek.com/v1"
        if os.getenv("DEEPSEEK_API_KEY")
        else "https://api.openai.com/v1"
    )
    llm_model = os.getenv("LLM_MODEL") or (
        "deepseek-chat" if os.getenv("DEEPSEEK_API_KEY") else "gpt-4o-mini"
    )
    llm_timeout = float(os.getenv("LLM_TIMEOUT", "60"))


settings = Settings()
