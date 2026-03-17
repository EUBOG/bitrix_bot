# handlers/bitrix_webhook.py — приём ответов от менеджеров

from aiohttp import web
from aiogram import Bot
import logging
import json

logger = logging.getLogger(__name__)


async def bitrix_webhook_handler(request):
    """
    Эндпоинт для приёма сообщений от менеджеров из Битрикс24
    Битрикс24 отправляет сюда POST-запросы с ответами
    """
    try:
        # Получаем данные из запроса
        data = await request.json()
        logger.info(f"Получен webhook от Битрикс24: {data}")

        # Извлекаем нужные поля (зависит от того, как настроен исх. вебхук)
        telegram_chat_id = data.get('telegram_chat_id')
        message_text = data.get('message')

        if not telegram_chat_id or not message_text:
            return web.Response(
                text=json.dumps({"error": "Missing required fields"}),
                status=400,
                content_type='application/json'
            )

        # Отправляем сообщение клиенту через Telegram бота
        bot = request.app['bot']
        await bot.send_message(
            chat_id=telegram_chat_id,
            text=f"✍️ Ответ от менеджера:\n\n{message_text}"
        )

        return web.Response(
            text=json.dumps({"status": "ok"}),
            content_type='application/json'
        )

    except Exception as e:
        logger.error(f"Ошибка в bitrix_webhook_handler: {e}")
        return web.Response(
            text=json.dumps({"error": str(e)}),
            status=500,
            content_type='application/json'
        )