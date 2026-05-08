import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    print("WARNING: BOT_TOKEN environment variable is missing! Using a dummy token.")
    BOT_TOKEN = "dummy_token_to_prevent_import_crash"

DB_PATH = os.getenv("DB_PATH", "finance.db")
