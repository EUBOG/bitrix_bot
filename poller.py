# poller.py
import asyncio
import logging
from aiogram import Bot
from services.bitrix_client import Bitrix24Client
from db import Database

logger = logging.getLogger(__name__)


class MessagePoller:
    def __init__(self, bot: Bot, bitrix_client: Bitrix24Client, db: Database, interval: int = 10):
        self.bot = bot
        self.bitrix = bitrix_client
        self.db = db
        self.interval = interval
        self.running = False

    async def start(self):
        """Запуск опроса"""
        self.running = True
        logger.info("Сервис опроса запущен")

        while self.running:
            try:
                await self.check_all_chats()
            except Exception as e:
                logger.error(f"Ошибка в опросе: {e}", exc_info=True)

            await asyncio.sleep(self.interval)

    async def check_all_chats(self):
        """Проверка всех активных чатов"""
        leads = self.db.get_active_leads()

        for lead in leads:
            if not lead['chat_id']:
                continue

            # Получаем новые сообщения от менеджеров
            messages = self.bitrix.get_new_manager_messages(
                lead['chat_id'],
                lead['last_message_id']
            )

            for msg in messages:
                # Отправляем клиенту
                try:
                    await self.bot.send_message(
                        chat_id=lead['telegram_chat_id'],
                        text=f"✍️ **Ответ от менеджера:**\n\n{msg['MESSAGE']}",
                        parse_mode='Markdown'
                    )

                    # Обновляем last_message_id
                    if msg['ID'] > lead['last_message_id']:
                        lead['last_message_id'] = msg['ID']

                    logger.info(f"Отправлено сообщение клиенту {lead['telegram_chat_id']}: {msg['MESSAGE'][:50]}...")

                except Exception as e:
                    logger.error(f"Ошибка отправки клиенту {lead['telegram_chat_id']}: {e}")

            # Сохраняем последний ID
            if messages:
                self.db.update_last_message(lead['lead_id'], lead['last_message_id'])

    def stop(self):
        """Остановка опроса"""
        self.running = False
        logger.info("Сервис опроса остановлен")