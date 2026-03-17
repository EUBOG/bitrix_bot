# main.py
import logging
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

import config
from handlers import commands, registration
from services.bitrix_client import Bitrix24Client
from db import Database
from poller import MessagePoller

from handlers.bitrix_app_handler import bitrix_app_handler

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()
bitrix = Bitrix24Client(config.BITRIX_WEBHOOK_URL)
db = Database()

# Подключаем роутеры
dp.include_router(commands.router)
dp.include_router(registration.router)

# Глобальная переменная для poller
poller = None

# Создаём aiohttp приложение
app = web.Application()
app['bot'] = bot

# Регистрируем webhook для Telegram
webhook_requests_handler = SimpleRequestHandler(
    dispatcher=dp,
    bot=bot
)
webhook_requests_handler.register(app, path=config.WEBHOOK_PATH)


async def on_startup():
    # Устанавливаем webhook для Telegram
    await bot.set_webhook(
        url=config.WEBHOOK_URL,
        allowed_updates=['message', 'callback_query'],
        secret_token=config.WEBHOOK_SECRET
    )
    logger.info(f"Webhook установлен на {config.WEBHOOK_URL}")

    # Запускаем фоновый опрос
    global poller
    poller = MessagePoller(bot, bitrix, db, interval=10)
    asyncio.create_task(poller.start())
    logger.info("Сервис опроса запущен")


async def on_shutdown():
    # Останавливаем опрос
    if poller:
        poller.stop()

    # Удаляем webhook
    await bot.delete_webhook()
    logger.info("Webhook удалён")


app.on_startup.append(on_startup)
app.on_shutdown.append(on_shutdown)

# Подключаем диспетчер
setup_application(app, dp)

if __name__ == "__main__":
    web.run_app(
        app,
        host=config.APP_HOST,
        port=config.APP_PORT
    )


# Новый эндпоинт для приёма сообщений от PHP-обработчика
async def bitrix_webhook_handler(request):
    """Принимает сообщения от менеджеров из PHP-обработчика"""
    try:
        data = await request.json()
        chat_id = data.get('chat_id')
        message = data.get('message')

        if chat_id and message:
            # Получаем telegram_chat_id по chat_id из БД
            lead_info = db.get_lead_by_bitrix_chat(chat_id)

            if lead_info:
                bot = request.app['bot']
                await bot.send_message(
                    chat_id=lead_info['telegram_chat_id'],
                    text=f"✍️ **Ответ от менеджера:**\n\n{message}",
                    parse_mode='Markdown'
                )
                logging.info(f"Сообщение отправлено клиенту {lead_info['telegram_chat_id']}")

        return web.Response(text="OK")
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        return web.Response(status=500, text=str(e))

# Регистрируем новый эндпоинт для событий от приложения
app.router.add_post('/bitrix-app-handler', bitrix_app_handler)
app.router.add_post('/bitrix-webhook', bitrix_webhook_handler)