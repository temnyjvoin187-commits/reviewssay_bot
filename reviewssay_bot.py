import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
#================== НАСТРОЙКИ ==================
#Сюда вставь свой ЛИЧНЫЙ ID (узнать можно у @userinfobot)
ADMIN_ID = int(os.environ.get("ADMIN_ID", 123456789)) # <--- ЗАМЕНИ 123456789 на свой ID!
BOT_TOKEN = os.environ.get("BOT_TOKEN", "ТОКЕН БОТА")
CHANNEL_ID = int(os.environ.get("CHANNEL_ID", -1001234567890))
MAX_REVIEW_LEN = 1000
#==============================================
logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
class ReviewForm(StatesGroup):
    waiting_review = State()
@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
"👋 Привет!\n\n"
"Здесь ты можешь оставить отзыв — он будет опубликован в нашем канале.\n\n"
"✍️ Просто напиши свой отзыв одним сообщением:"
)
    await state.set_state(ReviewForm.waiting_review)
@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отменено. Чтобы оставить отзыв заново — /start")
@dp.message(ReviewForm.waiting_review, F.text)
async def receive_review(message: Message, state: FSMContext):
    text = message.text.strip()
    if len(text) < 5:
        await message.answer("❌ Слишком короткий отзыв. Напиши хотя бы пару слов.")
        return
    if len(text) > MAX_REVIEW_LEN:
        await message.answer(f"❌ Отзыв слишком длинный (макс. {MAX_REVIEW_LEN} символов).")
        return

    user = message.from_user
    username = f"@{user.username}" if user.username else "без username"

    signature = f"\n\n👤 <b>От:</b> {username}\n🆔 <b>ID:</b> <code>{user.id}</code>"
    full_text = f"💬 <b>Отзыв</b>\n\n{text}{signature}"

    if len(full_text) > 4096:
        text = text[:4096 - len(signature) - 20]
        full_text = f"💬 <b>Отзыв</b>\n\n{text}{signature}"

# Создаем кнопки для модерации
# В callback_data передаем ID пользователя, чтобы потом отредактировать его сообщение
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="✅ Опубликовать", callback_data=f"approve_{user.id}"),
        InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{user.id}")
    ]
])

    try:
    # Отправляем текст отзыва ТЕБЕ (админу) на проверку
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=f"🔔 <b>Новый отзыв на модерацию:</b>\n\n{full_text}",
            parse_mode="HTML",
            reply_markup=keyboard
    )
    
    # Пользователю пишем, что отзыв отправлен на проверку
        await message.answer("🔹—|Спасибо за отзыв в скором времени ваш отзыв опубликуют в канал с отзывами.\n\n\" 
"Канал с отзывами — @otzsay \n\n\"
"Крипто чат — @chatmeridian \n\n\"
"Биржа товаров — @birzhasay")

    except Exception as e:
        logging.exception("Не удалось отправить отзыв админу")
        await message.answer("⚠️ Произошла ошибка при отправке отзыва. Попробуй позже.")
        return

    await state.clear()
#Обработчик нажатия на кнопку "Опубликовать"
@dp.callback_query(F.data.startswith("approve_"))
async def approve_review(callback: CallbackQuery):
# Отвечаем телеграму, чтобы кнопка не висела (убираем "часики")
    await callback.answer()
# Берем исходный текст сообщения и убираем из него шапку "Новый отзыв на модерацию"
    original_text = callback.message.text.replace("🔔 <b>Новый отзыв на модерацию:</b>\n\n", "")

    try:
    # Публикуем в канал
        await bot.send_message(
            chat_id=CHANNEL_ID,
            text=original_text,
            parse_mode="HTML"
    )
    # Меняем текст в личке админа и убираем кнопки
        await callback.message.edit_text(
        text=f"{callback.message.text}\n\n✅ <b>ОПУБЛИКОВАНО</b>",
            parse_mode="HTML"
    )
    except Exception as e:
        await callback.message.answer(f"Ошибка при публикации: {e}")
#Обработчик нажатия на кнопку "Отклонить"
@dp.callback_query(F.data.startswith("reject_"))
async def reject_review(callback: CallbackQuery):
    await callback.answer()
# Просто меняем текст и убираем кнопки
    await callback.message.edit_text(
    text=f"{callback.message.text}\n\n❌ <b>ОТКЛОНЕНО</b>",
    parse_mode="HTML"
)
@dp.message(F.text)
async def fallback(message: Message, state: FSMContext):
    await message.answer(
"Чтобы оставить отзыв, нажми /start и напиши его одним сообщением."
)
#================== ВЕБ-СЕРВЕР ДЛЯ RENDER ==================
async def handle(request):
    return web.Response(text="Bot is running!")
async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info(f"Веб-сервер запущен на порту {port}")
#================== ЗАПУСК ==================
async def main():
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)
if __name__ == "__main__":
    asyncio.run(main())
