# handlers/bitrix_app_handler.py
from aiohttp import web
from aiogram import Bot
import logging
import hmac
import hashlib

logger = logging.getLogger(__name__)

# Конфигурация из .env
APP_TOKEN = "ваш_application_token"  # Из приложения


async def bitrix_app_handler(request):
    """
    Обработчик событий от приложения Битрикс24
    URL: https://ваш-домен.ru/bitrix-app-handler
    """
    try:
        data = await request.json()
        logger.info(f"Получено событие от приложения: {data.get('event')}")

        # Проверяем подлинность запроса (application_token)
        auth_data = data.get('auth', {})
        received_token = auth_data.get('application_token')

        if received_token != APP_TOKEN:
            logger.warning("Неверный токен приложения")
            return web.Response(status=403, text="Forbidden")

        # Обрабатываем события открытых линий
        event = data.get('event')

        if event == 'ONIMOPENLINEMESSAGEADD':
            # Новое сообщение в открытой линии
            await handle_openline_message(data)

        elif event == 'ONIMOPENLINEDIALOGSTART':
            # Новый диалог создан
            await handle_dialog_start(data)

        return web.Response(text="OK")

    except Exception as e:
        logger.error(f"Ошибка в обработчике: {e}", exc_info=True)
        return web.Response(status=500, text="Internal Error")


async def handle_openline_message(data):
    """
    Обработка нового сообщения в открытой линии
    """
    try:
        # Извлекаем данные сообщения
        event_data = data['data']['DATA'][0]
        message_data = event_data['message']
        chat_data = event_data['chat']

        message_id = message_data['id']
        message_text = message_data.get('text', '')
        chat_id = chat_data['id']

        # Определяем отправителя
        author_id = message_data.get('author_id')
        is_connector = message_data.get('is_connector', 'N')  # Y - от клиента, N - от менеджера

        # Нас интересуют только сообщения от менеджеров (is_connector = 'N')
        if is_connector == 'N':
            # Получаем telegram_chat_id по chat_id из вашей БД
            telegram_chat_id = get_telegram_chat_by_bitrix_chat(chat_id)

            if telegram_chat_id:
                bot = request.app['bot']
                await bot.send_message(
                    chat_id=telegram_chat_id,
                    text=f"✍️ **Ответ от менеджера:**\n\n{message_text}",
                    parse_mode='Markdown'
                )
                logger.info(f"Сообщение отправлено клиенту {telegram_chat_id}")

    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")


def get_telegram_chat_by_bitrix_chat(chat_id):
    """Получение telegram_chat_id по chat_id открытой линии"""
    # Реализуйте запрос к вашей БД
    # ...
    pass