import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command
from aiogram.exceptions import TelegramForbiddenError
from config import BOT_TOKEN, ADMIN_ID, MANAGER_LINK
from database import Database
import time

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db = Database()

# -------- Антиспам --------
last_action = {}

def is_spam(user_id):
    now = time.time()
    if user_id in last_action and now - last_action[user_id] < 1:
        return True
    last_action[user_id] = now
    return False


# -------- Клавиатуры --------

def device_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Только смартфон (Android/iOS)", callback_data="device_phone")],
        [InlineKeyboardButton(text="💻 Есть доступ к ПК/Ноутбуку", callback_data="device_pc")],
        [InlineKeyboardButton(text="🔀 Буду совмещать (и то, и другое)", callback_data="device_both")]
    ])

def mode_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚡ Срочные задачи (1-2 часа)", callback_data="mode_fast")],
        [InlineKeyboardButton(text="🗓 Плановые задачи (24 часа)", callback_data="mode_planned")],
        [InlineKeyboardButton(text="❕ Пассивный режим", callback_data="mode_passive")]
    ])

def manager_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👩‍💼 Менеджер", url=MANAGER_LINK)]
    ])


# -------- START --------

@dp.message(CommandStart())
async def start_handler(message: Message):
    if is_spam(message.from_user.id):
        return

    await db.add_user(message.from_user.id)

    text = (
        "👋 Привет! Система подтвердила ваш профиль по категории «Активный».\n\n"
        "🎯 На основе вашего теста сформирован индивидуальный план доступа.\n\n"
        "💻📱 Чтобы система открыла подходящие по техническим параметрам задачи, уточните:\n\n"
        "С какого устройства вам удобнее работать сегодня?"
    )

    await message.answer(text, reply_markup=device_keyboard())


# -------- DEVICE --------

@dp.callback_query(F.data.startswith("device_"))
async def device_selected(callback: CallbackQuery):
    if is_spam(callback.from_user.id):
        return

    await db.update_device(callback.from_user.id, callback.data)
    await callback.message.answer("✅✅ Отлично! Ваш выбор сохранён ✅✅")
    await callback.message.answer(
        "📢 Теперь выберите режим получения уведомлений о новых проектах:",
        reply_markup=mode_keyboard()
    )
    await callback.answer()


# -------- MODE --------

@dp.callback_query(F.data.startswith("mode_"))
async def mode_selected(callback: CallbackQuery):
    if is_spam(callback.from_user.id):
        return

    await db.update_mode(callback.from_user.id, callback.data)

    await callback.message.answer("✅✅ Отлично! Всё отмечено ✅✅")
    await callback.message.answer("⚡ Настройка личного кабинета завершена на 95%.")

    text = (
        "🏆 Исходя из ваших параметров (Устройство + Режим), система отобрала 2 приоритетные задачи.\n\n"
        "💰 Суммарный бюджет: 500 000 сум.\n\n"
        "📌 Срочная модерация данных — 130 000 сум.\n"
        "📌 Контрольное поручение (локальное) — 350 000 сум.\n\n"
        "Чтобы узнать как начать, напишите менеджеру 👩‍💼:"
    )

    await callback.message.answer(text, reply_markup=manager_keyboard())
    await callback.answer()


# -------- АДМИН: СТАТИСТИКА --------

@dp.message(Command("stats"))
async def stats_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    total = await db.stats()
    await message.answer(f"📊 Всего пользователей: {total}")

# -------- АДМИН: РАССЫЛКА С ФОТО И ТЕКСТОМ --------

@dp.message()
async def broadcast_photo_handler(message: Message):
    # Проверка, что отправитель - админ
    if message.from_user.id != ADMIN_ID:
        return

    # Обработка только сообщений с фото
    if not message.photo:
        return  # Не фото — игнорируем

    users = await db.get_all_users()
    sent = 0

    for user in users:
        try:
            # Если несколько фото — берём последнее (наибольшее)
            photo = message.photo[-1].file_id
            caption = f"📢 {message.caption}" if message.caption else "📢 Внимание!"
            await bot.send_photo(chat_id=user["telegram_id"], photo=photo, caption=caption)
            sent += 1
            await asyncio.sleep(0.05)  # пауза, чтобы Telegram не банил
        except TelegramForbiddenError:
            continue

    await message.answer(f"✅ Рассылка завершена. Отправлено: {sent}")


# -------- ЗАПУСК --------

async def main():
    await db.connect()
    await db.create_tables()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())