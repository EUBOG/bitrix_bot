# config.py — загрузка конфигурации
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
BITRIX_WEBHOOK_URL = os.getenv('BITRIX_WEBHOOK_URL')
APP_HOST = os.getenv('APP_HOST', '0.0.0.0')
APP_PORT = int(os.getenv('APP_PORT', 8080))
WEBHOOK_DOMAIN = os.getenv('WEBHOOK_DOMAIN')
WEBHOOK_PATH = os.getenv('WEBHOOK_PATH', '/webhook')
BITRIX_WEBHOOK_PATH = os.getenv('BITRIX_WEBHOOK_PATH', '/bitrix-webhook')

# Полный URL для webhook Telegram
WEBHOOK_URL = f"{WEBHOOK_DOMAIN}{WEBHOOK_PATH}"