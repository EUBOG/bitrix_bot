# db.py
import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict


class Database:
    def __init__(self, db_path: str = "bot.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Инициализация таблиц"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS leads (
                    lead_id INTEGER PRIMARY KEY,
                    telegram_chat_id INTEGER NOT NULL,
                    chat_id TEXT,
                    last_message_id INTEGER DEFAULT 0,
                    user_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(lead_id)
                )
            ''')

            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_telegram_chat 
                ON leads(telegram_chat_id)
            ''')

    def add_lead(self, lead_id: int, telegram_chat_id: int, chat_id: str, user_data: dict):
        """Добавление связи лида с Telegram чатом"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                'INSERT OR REPLACE INTO leads (lead_id, telegram_chat_id, chat_id, user_data) VALUES (?, ?, ?, ?)',
                (lead_id, telegram_chat_id, chat_id, json.dumps(user_data, ensure_ascii=False))
            )

    def get_active_leads(self) -> List[Dict]:
        """Получение всех активных лидов"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT lead_id, telegram_chat_id, chat_id, last_message_id, user_data FROM leads'
            )
            rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append({
                'lead_id': row[0],
                'telegram_chat_id': row[1],
                'chat_id': row[2],
                'last_message_id': row[3],
                'user_data': json.loads(row[4]) if row[4] else {}
            })
        return result

    def update_last_message(self, lead_id: int, last_message_id: int):
        """Обновление последнего обработанного сообщения"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                'UPDATE leads SET last_message_id = ? WHERE lead_id = ?',
                (last_message_id, lead_id)
            )

    def get_lead_by_telegram_chat(self, telegram_chat_id: int) -> Optional[Dict]:
        """Получение лида по Telegram chat ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT lead_id, chat_id, last_message_id FROM leads WHERE telegram_chat_id = ?',
                (telegram_chat_id,)
            )
            row = cursor.fetchone()

        if row:
            return {
                'lead_id': row[0],
                'chat_id': row[1],
                'last_message_id': row[2]
            }
        return None

    def get_lead_by_bitrix_chat(self, bitrix_chat_id: str) -> Optional[Dict]:
        """Получение лида по ID чата Битрикс24"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                'SELECT telegram_chat_id FROM leads WHERE chat_id = ?',
                (bitrix_chat_id,)
            )
            row = cursor.fetchone()

        if row:
            return {'telegram_chat_id': row[0]}
        return None