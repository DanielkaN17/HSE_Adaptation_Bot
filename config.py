import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")

ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_IDS", "").split(",") if id.strip()]

DATABASE_NAME = "hse_bot.db"

# Настройки поиска
SEARCH_MIN_SCORE = 10
MAX_SEARCH_RESULTS = 5