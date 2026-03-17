# services/bitrix_client.py — работа с Битрикс24
import requests
import logging
from typing import Dict, Any, List, Optional
import time

logger = logging.getLogger(__name__)


class Bitrix24Client:
    def __init__(self, tokens):
        self.access_token = tokens['access_token']
        self.client_endpoint = tokens['client_endpoint']

    def create_lead_and_chat(self, user_data, telegram_chat_id):
        # 1. Создаём лид
        lead_id = self.create_lead(user_data)

        # 2. Получаем список открытых линий
        lines = self._call_method('imopenlines.config.list')
        # Берём первую активную линию (или можно указать конкретную)
        line_id = lines['result'][0]['ID']

        # 3. Запускаем сессию открытой линии для этого лида
        # Это СОЗДАЁТ НОВЫЙ ЧАТ, привязанный к вашему приложению!
        session = self._call_method('imopenlines.crm.session.start', {
            'CRM_ENTITY_TYPE': 'lead',
            'CRM_ENTITY_ID': lead_id,
            'USER_ID': 1,  # ID менеджера
            'LINE_ID': line_id
        })

        # 4. Получаем ID созданного чата
        chat_id = self._call_method('imopenlines.crm.chat.get', {
            'CRM_ENTITY_TYPE': 'lead',
            'CRM_ENTITY_ID': lead_id
        })['result'][0]['ID']

        # 5. Сохраняем связь в БД
        save_mapping(lead_id, chat_id, telegram_chat_id)

        return {'lead_id': lead_id, 'chat_id': chat_id}

    def _call_method(self, method, params=None):
        """Вызов метода API с токеном приложения"""
        url = f"{self.client_endpoint}{method}"
        params = params or {}
        params['auth'] = self.access_token
        response = requests.post(url, json=params)
        return response.json()