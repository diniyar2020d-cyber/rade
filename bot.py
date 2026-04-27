import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

from config import TOKEN, ADMIN_ID, FIN_DEPT_ID, PROFITS_CHANNEL_ID, WORKERS_CHAT_ID
from database import *
from states import Questionnaire, ChangeFakeName, RequestRequisites, SendCheck, RequestQRCode
from keyboards import *

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
dp = Dispatcher()

admin_temp = {}

# Хранилище для отслеживания последних сообщений пользователей
user_last_message = {}

async def delete_previous_message(chat_id, user_id):
    """Удалить предыдущее сообщение пользователя"""
    if user_id in user_last_message:
        try:
            await bot.delete_message(chat_id, user_last_message[user_id])
        except:
            pass
        del user_last_message[user_id]

async def send_and_track(message, text, reply_markup=None, parse_mode=None):
    """Отправить сообщение и запомнить его ID"""
    chat_id = message.chat.id
    user_id = message.from_user.id
    
    await delete_previous_message(chat_id, user_id)
    sent = await message.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
    user_last_message[user_id] = sent.message_id
    return sent

async def send_photo_and_track(message, photo_url, caption, reply_markup=None):
    """Отправить фото и запомнить ID сообщения"""
    chat_id = message.chat.id
    user_id = message.from_user.id
    
    await delete_previous_message(chat_id, user_id)
    try:
        sent = await message.answer_photo(photo=photo_url, caption=caption, reply_markup=reply_markup)
        user_last_message[user_id] = sent.message_id
        return sent
    except:
        sent = await message.answer(caption, reply_markup=reply_markup)
        user_last_message[user_id] = sent.message_id
        return sent

# === Обработчик команды /start ===
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.full_name
    user = get_user(user_id)
    
    await state.clear()
    
    if user_id in user_last_message:
        del user_last_message[user_id]
    
    if user and user.get("is_blocked"):
        await message.answer("❌ Вы заблокированы!")
        return
    
    if user_id == ADMIN_ID:
        await message.answer(
            "👑 ПАНЕЛЬ АДМИНИСТРАТОРА TURBO TEAM 👑",
            reply_markup=get_admin_keyboard()
        )
        return
    
    if user_id == FIN_DEPT_ID:
        await message.answer(
            "💼 ПАНЕЛЬ ФИНАНСОВОГО ОТДЕЛА 💼",
            reply_markup=get_fin_keyboard()
        )
        return
    
    if not user or not user.get("is_approved"):
        await message.answer(
            "👋 Вас приветствует TURBO TEAM\n\nЗаполните анкету для работы",
            reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📝 Заполнить анкету👾")]], resize_keyboard=True)
        )
        return
    
    # Главное меню с фото
    await send_photo_and_track(
        message,
        "https://iimg.su/i/H6I9ZB",
        "✅ TURBO TEAM\n\nВаш успех - Ближе чем Вы думаете\nПродолжай работать стабильно и у тебя Все получится",
        get_main_keyboard()
    )

# === АНКЕТА ===
@dp.message(F.text == "📝 Заполнить анкету👾")
async def start_questionnaire(message: types.Message, state: FSMContext):
    await state.set_state(Questionnaire.waiting_for_experience)
    await send_and_track(message, "❓ Есть ли у Вас опыт? Если есть, какой средний чек в день?")

@dp.message(Questionnaire.waiting_for_experience)
async def process_experience(message: types.Message, state: FSMContext):
    await state.update_data(experience=message.text)
    await state.set_state(Questionnaire.waiting_for_referral)
    await send_and_track(message, "❓ Откуда вы узнали о нас?")

@dp.message(Questionnaire.waiting_for_referral)
async def process_referral(message: types.Message, state: FSMContext):
    data = await state.get_data()
    experience = data.get("experience")
    referral = message.text
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.full_name
    
    create_user(user_id, username)
    update_user(user_id, questions_answers={"experience": experience, "referral": referral})
    
    admin_text = f"📋 Новая анкета!\n\n👤 Пользователь: @{username} (ID: {user_id})\n❓ Вопрос 1: {experience}\n❓ Вопрос 2: {referral}"
    await bot.send_message(ADMIN_ID, admin_text, reply_markup=admin_approve_keyboard(user_id))
    
    await send_and_track(message, "✅ Ваша анкета передана модератору! Пожалуйста, дождитесь решения.")
    await state.clear()

# === Одобрение/отклонение анкеты ===
@dp.callback_query(lambda c: c.data.startswith("approve_"))
async def approve_user(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    if get_user(user_id):
        update_user(user_id, is_approved=True, is_blocked=False)
        await bot.send_message(user_id, "✅ Ваша заявка принята! Нажмите /start чтобы продолжить.")
        await callback.message.edit_text(f"✅ Пользователь {user_id} одобрен!")
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("reject_"))
async def reject_user(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    if get_user(user_id):
        update_user(user_id, is_blocked=True, is_approved=False)
        await bot.send_message(user_id, "❌ Ваша заявка не принята. Вы заблокированы!")
        await callback.message.edit_text(f"❌ Пользователь {user_id} отклонен!")
    await callback.answer()

# === ПРОФИЛЬ ===
@dp.message(F.text == "👤 Профиль")
async def show_profile(message: types.Message):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user or not user.get("is_approved"):
        await send_and_track(message, "❌ Доступ запрещен!")
        return
    
    top = get_top_users("all_time")
    place = next((i+1 for i, u in enumerate(top) if int(u["user_id"]) == user_id), 0)
    
    profile_text = (
        f"👤 Профиль: @{user.get('username', 'unknown')}[{user_id}]\n"
        f"🥷🏿 FAKE NAME: {user.get('fake_name', 'Не установлен')}\n"
        f"🏆 В топе: {place}\n\n"
        f"💰 Баланс: {user.get('balance', 0):.0f} RUB\n"
        f"❄️ На удержании: {user.get('frozen', 0):.0f} RUB\n\n"
        f"🎉 Профиты:\n"
        f"За день: {user.get('day_profits', 0):.0f} RUB\n"
        f"За месяц: {user.get('month_profits', 0):.0f} RUB\n"
        f"Всего: {user.get('total_profits', 0):.0f} RUB"
    )
    
    await send_photo_and_track(message, "https://iimg.su/i/84tqKo", profile_text, profile_menu_keyboard())

# === ВЫПЛАТА ===
@dp.message(F.text == "💲 Оформить выплату")
async def request_withdrawal(message: types.Message):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user or user.get("balance", 0) < 1000:
        await send_and_track(message, "❌ Минимальная сумма вывода - 1000 RUB.")
        return
    
    amount = user["balance"]
    if add_withdrawal_request(user_id, amount):
        username = user.get("username", "unknown")
        admin_text = f"💰 НОВЫЙ ЗАПРОС НА ВЫВОД!\n\nСумма: {amount:.0f} RUB\nПользователь: @{username} (ID: {user_id})"
        await bot.send_message(ADMIN_ID, admin_text, reply_markup=withdrawal_approve_keyboard(user_id, amount))
        await send_and_track(message, f"✅ Запрос на вывод {amount:.0f} RUB отправлен!")
    else:
        await send_and_track(message, "❌ Ошибка!")

@dp.callback_query(lambda c: c.data.startswith("pay_withdrawal_"))
async def process_withdrawal_button(callback: types.CallbackQuery):
    data = callback.data.split("_")
    user_id = int(data[2])
    amount = float(data[3])
    admin_temp[callback.from_user.id] = {"action": "send_check", "user_id": user_id, "amount": amount}
    await callback.message.answer("💬 Отправьте ссылку на чек:")
    await callback.answer()

# === Смена фейк нейма ===
@dp.message(F.text == "🥷🏿 Сменить фейк нейм")
async def change_fake_name_start(message: types.Message, state: FSMContext):
    await state.set_state(ChangeFakeName.waiting_for_new_name)
    await send_and_track(message, "📝 Пришлите новый тег (1-24 символа):", cancel_button())

@dp.message(ChangeFakeName.waiting_for_new_name)
async def process_new_fake_name(message: types.Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await send_photo_and_track(message, "https://iimg.su/i/H6I9ZB", "✅ TURBO TEAM\n\nВаш успех - Ближе чем Вы думаете", get_main_keyboard())
        return
    
    new_name = message.text.strip()
    if 1 <= len(new_name) <= 24:
        update_user(message.from_user.id, fake_name=new_name)
        await state.clear()
        await send_photo_and_track(message, "https://iimg.su/i/H6I9ZB", f"✅ Фейк нейм изменен на: {new_name}", get_main_keyboard())
    else:
        await send_and_track(message, "❌ Длина от 1 до 24 символов!")

# === История выводов ===
@dp.message(F.text == "💱 Выводы")
async def show_withdrawals(message: types.Message):
    user = get_user(message.from_user.id)
    if not user:
        return
    
    withdrawals = user.get("withdrawals_history", [])
    if not withdrawals:
        await send_and_track(message, "📭 Выводов пока нет.", back_button())
        return
    
    text = "📋 История выводов:\n\n"
    for w in reversed(withdrawals[-10:]):
        text += f"📅 {w.get('date_str', '?')} — {w['amount']:.0f} RUB\n"
    await send_and_track(message, text, back_button())

# === Настройки ===
@dp.message(F.text == "⚙️ Настройки")
async def settings(message: types.Message):
    user = get_user(message.from_user.id)
    status = "Включена" if user.get("anonymous") else "Выключена"
    await send_and_track(message, f"⚙️ Настройки\n\nАнонимность: {status}", settings_keyboard())

@dp.message(F.text == "Анонимность")
async def toggle_anonymous(message: types.Message):
    user = get_user(message.from_user.id)
    new_status = not user.get("anonymous", False)
    update_user(message.from_user.id, anonymous=new_status)
    await send_and_track(message, f"✅ Анонимность {'включена' if new_status else 'выключена'}!")
    await send_and_track(message, "⚙️ Настройки", settings_keyboard())

# === Реквизиты ===
@dp.message(F.text == "💳 Запросить реквизиты")
async def request_requisites(message: types.Message):
    await send_and_track(message, "💳 Прямые Переводы\n\nВыберите регион:", requisites_keyboard())

@dp.message(F.text == "🇷🇺 Российская Федерация")
async def requisites_russia(message: types.Message, state: FSMContext):
    await state.set_state(RequestRequisites.waiting_for_amount)
    await send_and_track(message, "💳 Введите сумму (не менее 2000₽):", cancel_button())

@dp.message(RequestRequisites.waiting_for_amount)
async def process_requisites_amount(message: types.Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await send_photo_and_track(message, "https://iimg.su/i/H6I9ZB", "✅ TURBO TEAM", get_main_keyboard())
        return
    
    try:
        amount = float(message.text.replace(",", ".").replace(" ", ""))
        if amount < 2000:
            await send_and_track(message, "❌ Сумма должна быть не менее 2000 RUB!")
            return
        
        user = get_user(message.from_user.id)
        fin_text = f"💰 ЗАПРОС РЕКВИЗИТОВ\n\n👤 @{user.get('username')} (ID: {message.from_user.id})\n💵 {amount:.0f} RUB"
        await bot.send_message(FIN_DEPT_ID, fin_text)
        await send_and_track(message, f"✅ Запрос на {amount:.0f} RUB отправлен!")
        await state.clear()
    except:
        await send_and_track(message, "❌ Введите число!")

# === Реквизиты до 15к ===
@dp.message(F.text == "💳 Реквизиты до 15к")
async def requisites_15k(message: types.Message):
    rekv = get_rekvizity_15k()
    text = f"💳 Реквизиты до 15.000₽ (80%)\n\n💳 {rekv}\n👨‍💻 Куар 2к–15к по запросу\n\n❌ На данный момент реквизиты выдаются по индивидуальному запросу. Нажмите кнопку «🆘 Помощь»."
    await send_photo_and_track(message, "https://iimg.su/i/q30HMG", text, requisites_15k_keyboard())

# === ЗАПРОС QR-CODE ===
@dp.message(F.text == "📱 Запросить QR-Code")
async def request_qr_code(message: types.Message, state: FSMContext):
    await state.set_state(RequestQRCode.waiting_for_amount)
    await send_and_track(message, "💳 Введите сумму для генерации QR-кода (не менее 1000₽):", cancel_button())

@dp.message(RequestQRCode.waiting_for_amount)
async def process_qr_amount(message: types.Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await send_photo_and_track(message, "https://iimg.su/i/H6I9ZB", "✅ TURBO TEAM", get_main_keyboard())
        return
    
    try:
        amount = float(message.text.replace(",", ".").replace(" ", ""))
        if amount < 1000:
            await send_and_track(message, "❌ Сумма должна быть не менее 1000 RUB!")
            return
        
        user = get_user(message.from_user.id)
        username = user.get("username", "unknown")
        
        # Показываем загрузку
        loading_msg = await send_and_track(message, "⏳ Подождите 1-5 минут, QR-Code готовится...")
        
        # Отправляем запрос фин отделу
        fin_text = f"📱 ЗАПРОС QR-CODE\n\n👤 Пользователь: @{username} (ID: {message.from_user.id})\n💵 Сумма: {amount:.0f} RUB\nТип: QR-Code"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📱 Отправить QR-Code", callback_data=f"send_qr_{message.from_user.id}_{amount:.0f}")]
        ])
        
        await bot.send_message(FIN_DEPT_ID, fin_text, reply_markup=keyboard)
        await state.clear()
        
    except:
        await send_and_track(message, "❌ Введите число!")

# === ОТПРАВКА QR-CODE ФИН ОТДЕЛОМ ===
@dp.callback_query(lambda c: c.data.startswith("send_qr_"))
async def send_qr_code(callback: types.CallbackQuery):
    if callback.from_user.id != FIN_DEPT_ID:
        await callback.answer("⛔ Только для финансового отдела!", show_alert=True)
        return
    
    data = callback.data.split("_")
    user_id = int(data[2])
    amount = float(data[3])
    
    admin_temp[callback.from_user.id] = {"action": "send_qr", "user_id": user_id, "amount": amount}
    await callback.message.answer("💬 Отправьте QR-код (фото или ссылку):")
    await callback.answer()

# === Правила ===
@dp.message(F.text == "📋 Правила залива")
async def rules(message: types.Message):
    await send_and_track(message, "📋 ПРАВИЛА ЗАЛИВА\n\n• Чеки принимаются до стопа\n• Выплаты в течение 24ч", back_button())

# === Отправить чек ===
@dp.message(F.text == "🧾 Отправить чек")
async def send_check_start(message: types.Message, state: FSMContext):
    await state.set_state(SendCheck.waiting_for_check_photo)
    await send_and_track(message, "🧾 Пришлите фото чека:", cancel_button())

@dp.message(SendCheck.waiting_for_check_photo, F.photo)
async def process_check_photo(message: types.Message, state: FSMContext):
    photo = message.photo[-1]
    await state.update_data(photo_id=photo.file_id)
    await state.set_state(SendCheck.waiting_for_check_details)
    await send_and_track(message, "💬 Сумма|Номер карты\nПример: 5000|1234567890123456")

@dp.message(SendCheck.waiting_for_check_details)
async def process_check_details(message: types.Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await send_photo_and_track(message, "https://iimg.su/i/H6I9ZB", "✅ TURBO TEAM", get_main_keyboard())
        return
    
    try:
        parts = message.text.split("|")
        if len(parts) != 2:
            await send_and_track(message, "❌ Формат: Сумма|Номер карты")
            return
        
        amount = float(parts[0].strip().replace(",", "."))
        card_number = parts[1].strip()
        data = await state.get_data()
        photo_id = data.get("photo_id")
        
        user = get_user(message.from_user.id)
        check_id = add_check(message.from_user.id, amount, card_number, photo_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ ВЫДАТЬ ПРОФИТ", callback_data=f"fin_approve_{check_id}")],
            [InlineKeyboardButton(text="❌ ОТКЛОНИТЬ", callback_data=f"fin_reject_{check_id}")]
        ])
        
        await bot.send_photo(
            FIN_DEPT_ID,
            photo=photo_id,
            caption=f"🧾 НОВЫЙ ЧЕК\n\nЮзер: @{user.get('username')}\nID: {message.from_user.id}\nID: {check_id}\nСумма: {amount:.0f} RUB\nКарта: {card_number}",
            reply_markup=keyboard
        )
        
        await send_and_track(message, "✅ Чек отправлен на проверку!")
        await state.clear()
    except Exception as e:
        await send_and_track(message, f"❌ Ошибка: {str(e)}")

# === ОБРАБОТКА ЧЕКОВ (ФИН ОТДЕЛ) ===
@dp.callback_query(lambda c: c.data.startswith("fin_approve_"))
async def fin_approve_check(callback: types.CallbackQuery):
    if callback.from_user.id != FIN_DEPT_ID:
        await callback.answer("⛔ Только для финансового отдела!", show_alert=True)
        return
    
    check_id = callback.data.split("_")[2]
    admin_temp[callback.from_user.id] = {"action": "fin_commission", "check_id": check_id, "msg_id": callback.message.message_id}
    await callback.message.answer(f"💬 Введите комиссию в % для чека {check_id}:")
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("fin_reject_"))
async def fin_reject_check(callback: types.CallbackQuery):
    if callback.from_user.id != FIN_DEPT_ID:
        await callback.answer("⛔ Только для финансового отдела!", show_alert=True)
        return
    
    check_id = callback.data.split("_")[2]
    check = get_check(check_id)
    if check:
        reject_check(check_id)
        await bot.send_message(check["user_id"], f"❌ Чек {check_id} отклонен!")
        await callback.message.edit_text(f"❌ Чек {check_id} отклонен")
    await callback.answer()

# === ОБРАБОТКА КНОПКИ СТАТУСА ПРОФИТА ===
@dp.callback_query(lambda c: c.data == "status_in_progress")
async def status_in_progress_handler(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Только для администратора!", show_alert=True)
        return
    
    try:
        new_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ ВЫПЛАЧЕНО", callback_data="status_paid")]
        ])
        await callback.message.edit_reply_markup(reply_markup=new_keyboard)
        await callback.answer("✅ Статус изменен на 'Выплачено'!")
    except Exception as e:
        await callback.answer(f"Ошибка: {str(e)}", show_alert=True)

@dp.callback_query(lambda c: c.data == "status_paid")
async def status_paid_handler(callback: types.CallbackQuery):
    await callback.answer("💰 Уже выплачено!", show_alert=True)

# === ИНФОРМАЦИЯ ===
@dp.message(F.text == "ℹ️ Информация")
async def team_info(message: types.Message):
    stats = get_team_stats()
    text = f"""👨‍💻 TURBO Team - твой вечный и надежный партнер в скам индустрии.

╭ Полная выплата блокировок
├ Количество воркеров: {stats['workers']}
╰ Проект основан 26.04.2026

╭ Касса за сутки: {stats['cash_day']:.0f} RUB
├ Касса за месяц: {stats['cash_month']:.0f} RUB
╰ Касса за все время: {stats['cash_all']:.0f} RUB
Выплаты - https://t.me/+aYQKprbUbmAzMDAx"""
    await send_and_track(message, text, get_main_keyboard())

# === Поддержка ===
@dp.message(F.text == "🆘 Обратиться в поддержку")
async def support(message: types.Message):
    await send_and_track(message, "🆘 Поддержка\n\n@userveer", support_keyboard())

@dp.message(F.text == "🆘 Чат поддержки")
async def support_chat(message: types.Message):
    await send_and_track(message, "🔗 @userveer")

# === Назад ===
@dp.message(F.text == "🔙 Назад в меню")
async def back_to_menu(message: types.Message, state: FSMContext):
    await state.clear()
    await cmd_start(message, state)

@dp.message(F.text == "❌ Отмена")
async def cancel_action(message: types.Message, state: FSMContext):
    await state.clear()
    await cmd_start(message, state)

# === АДМИН ФУНКЦИИ ===
@dp.message(F.text == "👥 Пользователи")
async def admin_stats(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    total, today = get_stats()
    await send_and_track(message, f"📊 Статистика\n👥 Всего: {total}\n📅 Сегодня: {today}")

@dp.message(F.text == "💰 Выдать профит")
async def admin_give_profit(message: types.Message):
    if message.from_user.id not in [ADMIN_ID, FIN_DEPT_ID]: return
    admin_temp[message.from_user.id] = {"action": "give_profit"}
    await send_and_track(message, "📝 ID Сумма Комиссия%\nПример: 123456789 5000 10")

@dp.message(F.text == "💬 Обратиться к воркеру")
async def admin_message_start(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    admin_temp[message.from_user.id] = {"action": "send_message"}
    await send_and_track(message, "📝 ID Текст\nПример: 123456789 Привет")

@dp.message(F.text == "🚫 Заблокировать")
async def admin_ban(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    admin_temp[message.from_user.id] = {"action": "ban"}
    await send_and_track(message, "📝 Введите ID:")

@dp.message(F.text == "👤 Посмотреть профиль")
async def admin_view_profile(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    admin_temp[message.from_user.id] = {"action": "view"}
    await send_and_track(message, "📝 Введите ID:")

@dp.message(F.text == "📊 Изменить баланс")
async def admin_change_balance(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    admin_temp[message.from_user.id] = {"action": "balance"}
    await send_and_track(message, "📝 ID Сумма\nПример: 123456789 1000")

@dp.message(F.text == "📢 Реклама")
async def admin_advertise(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    admin_temp[message.from_user.id] = {"action": "ad"}
    await send_and_track(message, "📝 Введите текст рекламы:")

@dp.message(F.text == "🔄 Замена реков")
async def change_rekv(message: types.Message):
    if message.from_user.id not in [ADMIN_ID, FIN_DEPT_ID]: return
    admin_temp[message.from_user.id] = {"action": "rekv"}
    await send_and_track(message, "📝 Новый текст реквизитов:")

@dp.message(F.text == "🗑 Удалить профит")
async def fin_delete(message: types.Message):
    if message.from_user.id != FIN_DEPT_ID: return
    admin_temp[message.from_user.id] = {"action": "del_profit"}
    await send_and_track(message, "📝 Введите ID пользователя:")

# === ОБРАБОТКА ВСЕХ ДЕЙСТВИЙ ===
@dp.message()
async def handle_all_actions(message: types.Message):
    uid = message.from_user.id
    if uid not in admin_temp: return
    
    action = admin_temp[uid].get("action")
    
    if action == "send_check":
        target = admin_temp[uid]["user_id"]
        amount = admin_temp[uid]["amount"]
        if complete_withdrawal(target, amount, message.text):
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Забрать чек", url=message.text)]])
            await bot.send_message(target, f"💰 Выплата: {amount:.0f} RUB", reply_markup=kb)
            await send_and_track(message, f"✅ Выплата отправлена!")
        del admin_temp[uid]
    
    elif action == "send_qr":
        target_user = admin_temp[uid]["user_id"]
        amount = admin_temp[uid]["amount"]
        qr_data = message.text
        
        # Отправляем QR-код пользователю
        if message.photo:
            await bot.send_photo(target_user, photo=message.photo[-1].file_id, caption=f"📱 Ваш QR-код на сумму {amount:.0f} RUB")
        else:
            await bot.send_message(target_user, f"📱 Ваш QR-код на сумму {amount:.0f} RUB:\n{qr_data}")
        
        await send_and_track(message, f"✅ QR-код отправлен пользователю {target_user}!")
        del admin_temp[uid]
    
    elif action == "fin_commission":
        try:
            commission = float(message.text.replace(",", "."))
            check_id = admin_temp[uid]["check_id"]
            
            check = get_check(check_id)
            if check and approve_check(check_id, commission):
                await bot.send_message(check["user_id"], f"✅ Чек {check_id} одобрен! Профит начислен.\nСумма: {check['amount']:.0f} RUB")
                await send_and_track(message, f"✅ Чек {check_id} одобрен!")
            else:
                await send_and_track(message, "❌ Ошибка!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Введите число!")
    
    elif action == "give_profit":
        try:
            parts = message.text.split()
            target = int(parts[0])
            amount = float(parts[1])
            commission = float(parts[2])
            
            profit = add_profit(target, amount, commission)
            if profit:
                user = get_user(target)
                name = "Анонимен" if user.get("anonymous") else user.get("fake_name", f"Worker {target}")
                
                await bot.send_message(target, f"💎 ПОПОЛНЕНИЕ!\n\nСумма: {int(amount)} RUB\nДоля: {int(profit['worker_share'])} RUB\n\nСпасибо за работу!")
                
                channel_text = "🚨 УСПЕШНОЕ ПОПОЛНЕНИЕ 🚨\n"
                channel_text += f"      ╚Воркер: {name}\n\n"
                channel_text += "⚙️ Сервис: Прямик💳\n"
                channel_text += f"        ╚Сумма: {int(amount)} RUB\n"
                channel_text += f"           ╚Доля воркера: {int(profit['worker_share'])} RUB\n"
                channel_text += "              ╚Статус: ⬇️"
                
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔄 В обработке", callback_data="status_in_progress")]
                ])
                
                await bot.send_message(PROFITS_CHANNEL_ID, channel_text, reply_markup=kb)
                await bot.send_message(WORKERS_CHAT_ID, channel_text, reply_markup=kb)
                
                await send_and_track(message, f"✅ Профит выдан! Сумма: {int(amount)} RUB")
            else:
                await send_and_track(message, "❌ Пользователь не найден!")
            del admin_temp[uid]
        except Exception as e:
            await send_and_track(message, f"❌ Ошибка: {str(e)}")
    
    elif action == "send_message":
        try:
            parts = message.text.split(maxsplit=1)
            target = int(parts[0])
            text = parts[1]
            await bot.send_message(target, f"📩 Сообщение от администрации:\n\n{text}")
            await send_and_track(message, "✅ Отправлено!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Ошибка! Формат: ID Текст")
    
    elif action == "ban":
        try:
            target = int(message.text)
            update_user(target, is_blocked=True)
            await bot.send_message(target, "🚫 Вы заблокированы!")
            await send_and_track(message, f"✅ Пользователь {target} заблокирован!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Введите ID!")
    
    elif action == "view":
        try:
            target = int(message.text)
            user = get_user(target)
            if user:
                await send_and_track(message, f"👤 ПРОФИЛЬ {target}\n💰 Баланс: {user.get('balance', 0):.0f} RUB\n📊 Всего: {user.get('total_profits', 0):.0f} RUB")
            else:
                await send_and_track(message, "❌ Не найден!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Введите ID!")
    
    elif action == "balance":
        try:
            parts = message.text.split()
            target = int(parts[0])
            new_balance = float(parts[1])
            update_user(target, balance=new_balance)
            await send_and_track(message, f"✅ Баланс изменен на {new_balance:.0f} RUB!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Формат: ID Сумма")
    
    elif action == "ad":
        users = get_all_users()
        sent = 0
        for uid2, u in users.items():
            if u.get("is_approved") and not u.get("is_blocked"):
                try:
                    await bot.send_message(int(uid2), f"📢 РЕКЛАМА\n\n{message.text}")
                    sent += 1
                    await asyncio.sleep(0.05)
                except:
                    pass
        await send_and_track(message, f"✅ Реклама отправлена {sent} пользователям!")
        del admin_temp[uid]
    
    elif action == "rekv":
        set_rekvizity_15k(message.text)
        await send_and_track(message, f"✅ Реквизиты обновлены!")
        del admin_temp[uid]
    
    elif action == "del_profit":
        try:
            target = int(message.text)
            user = get_user(target)
            if user and user.get("profits_history"):
                last = user["profits_history"].pop()
                user["balance"] -= last["worker_share"]
                user["total_profits"] -= last["worker_share"]
                save_data(load_data())
                await send_and_track(message, f"✅ Последний профит удален!")
            else:
                await send_and_track(message, "❌ Нет профитов!")
            del admin_temp[uid]
        except:
            await send_and_track(message, "❌ Введите ID!")

# === КОМАНДЫ ДЛЯ ЧАТА ===
@dp.message(Command("card"))
async def chat_card(message: types.Message):
    if message.chat.id == WORKERS_CHAT_ID:
        await message.answer(f"💳 {get_rekvizity_15k()}")

@dp.message(Command("top"))
async def chat_top(message: types.Message):
    if message.chat.id == WORKERS_CHAT_ID:
        top = get_top_users("all_time")
        text = "🏆 ТОП ВОРКЕРОВ\n\n"
        for i, u in enumerate(top[:10], 1):
            text += f"{i}. {u['fake_name']} — {u['profit']:.0f}₽\n"
        await message.answer(text)

@dp.message(Command("topd"))
async def chat_top_day(message: types.Message):
    if message.chat.id == WORKERS_CHAT_ID:
        top = get_top_users("day")
        text = "🏆 ТОП ЗА 24 ЧАСА\n\n"
        for i, u in enumerate(top[:10], 1):
            text += f"{i}. {u['fake_name']} — {u['profit']:.0f}₽\n"
        await message.answer(text)

@dp.message(Command("topm"))
async def chat_top_month(message: types.Message):
    if message.chat.id == WORKERS_CHAT_ID:
        top = get_top_users("month")
        text = "🏆 ТОП ЗА МЕСЯЦ\n\n"
        for i, u in enumerate(top[:10], 1):
            text += f"{i}. {u['fake_name']} — {u['profit']:.0f}₽\n"
        await message.answer(text)

# === ЗАПУСК ===
async def main():
    print("🤖 Бот TURBO TEAM запущен!")
    print(f"👑 Админ ID: {ADMIN_ID}")
    print(f"💼 Фин отдел ID: {FIN_DEPT_ID}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())