# handlers/registration.py
from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from services.bitrix_client import Bitrix24Client
from config import BITRIX_WEBHOOK_URL
from db import Database

router = Router()
bitrix = Bitrix24Client(BITRIX_WEBHOOK_URL)
db = Database()


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    selected_option = State()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    # Проверяем, есть ли уже активный лид
    existing_lead = db.get_lead_by_telegram_chat(message.from_user.id)
    if existing_lead:
        await message.answer(
            "У вас уже есть активная заявка. Ожидайте ответа менеджера или напишите /new для новой заявки."
        )
        return

    await state.set_state(LeadForm.name)
    await message.answer(
        "👋 Здравствуйте! Я помогу вам оформить заявку.\n"
        "Как я могу к вам обращаться?"
    )


@router.message(Command("new"))
async def cmd_new(message: Message, state: FSMContext):
    """Сброс и создание новой заявки"""
    await state.clear()
    await cmd_start(message, state)


@router.message(LeadForm.name)
async def process_name(message: Message, state: FSMContext):
    if len(message.text) < 2:
        await message.answer("Имя должно быть длиннее. Попробуйте ещё раз:")
        return

    await state.update_data(name=message.text)
    await state.set_state(LeadForm.phone)
    await message.answer(
        f"Приятно познакомиться, {message.text}!\n"
        "Укажите ваш номер телефона для связи:"
    )


@router.message(LeadForm.phone)
async def process_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    if len(phone) < 5:
        await message.answer("Пожалуйста, введите корректный номер телефона:")
        return

    await state.update_data(phone=phone)

    builder = InlineKeyboardBuilder()
    builder.button(text="🔹 Товар А", callback_data="option_a")
    builder.button(text="🔸 Товар Б", callback_data="option_b")
    builder.button(text="✨ Товар В", callback_data="option_c")
    builder.adjust(1)

    await state.set_state(LeadForm.selected_option)
    await message.answer(
        "Отлично! Теперь выберите, что вас интересует:",
        reply_markup=builder.as_markup()
    )


@router.callback_query(LeadForm.selected_option)
async def process_option(callback: CallbackQuery, state: FSMContext):
    option_map = {
        "option_a": "🔹 Товар А",
        "option_b": "🔸 Товар Б",
        "option_c": "✨ Товар В"
    }
    selected = option_map.get(callback.data, "Неизвестный выбор")

    await state.update_data(selected_option=selected)
    user_data = await state.get_data()

    await callback.message.edit_text(
        f"✅ Спасибо! Ваши данные:\n"
        f"Имя: {user_data['name']}\n"
        f"Телефон: {user_data['phone']}\n"
        f"Выбор: {selected}\n\n"
        f"Создаю заявку в CRM..."
    )

    # СОЗДАЁМ ЛИД С ЧАТОМ В БИТРИКС24
    result = bitrix.create_lead_with_chat(
        user_data=user_data,
        telegram_chat_id=callback.from_user.id
    )

    if 'error' in result:
        await callback.message.answer(
            "❌ Произошла ошибка при создании заявки. "
            "Пожалуйста, попробуйте позже."
        )
        logger.error(f"Ошибка создания лида: {result}")
    else:
        # Сохраняем связь в БД
        db.add_lead(
            lead_id=result['lead_id'],
            telegram_chat_id=callback.from_user.id,
            chat_id=result.get('chat_id'),
            user_data=user_data
        )

        await callback.message.answer(
            "✅ Заявка успешно создана! Менеджер скоро ответит вам.\n"
            "Все сообщения менеджера будут приходить в этот чат."
        )

    await state.clear()


@router.message()
async def handle_client_message(message: Message):
    """Обработка сообщений от клиента после создания лида"""
    # Проверяем, есть ли активный лид для этого пользователя
    lead_info = db.get_lead_by_telegram_chat(message.from_user.id)

    if lead_info and lead_info['chat_id']:
        # Отправляем сообщение клиента в открытую линию
        bitrix.send_client_message(lead_info['chat_id'], message.text)
        await message.answer("✅ Сообщение отправлено менеджеру")
    else:
        await message.answer(
            "Чтобы оставить заявку, напишите /start"
        )