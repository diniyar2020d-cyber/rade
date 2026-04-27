from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_main_keyboard():
    buttons = [
        [KeyboardButton(text="👤 Профиль")],
        [KeyboardButton(text="⚙️ Настройки")],
        [KeyboardButton(text="💳 Запросить реквизиты")],
        [KeyboardButton(text="🆘 Обратиться в поддержку")],
        [KeyboardButton(text="💳 Реквизиты до 15к")],
        [KeyboardButton(text="📋 Правила залива")],
        [KeyboardButton(text="🧾 Отправить чек")],
        [KeyboardButton(text="📱 Запросить QR-Code")],
        [KeyboardButton(text="ℹ️ Информация")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def profile_menu_keyboard():
    buttons = [
        [KeyboardButton(text="💲 Оформить выплату")],
        [KeyboardButton(text="🥷🏿 Сменить фейк нейм")],
        [KeyboardButton(text="💱 Выводы")],
        [KeyboardButton(text="🔙 Назад в меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def settings_keyboard():
    buttons = [
        [KeyboardButton(text="Анонимность")],
        [KeyboardButton(text="🔙 Назад в меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_admin_keyboard():
    buttons = [
        [KeyboardButton(text="👥 Пользователи")],
        [KeyboardButton(text="💰 Выдать профит")],
        [KeyboardButton(text="💬 Обратиться к воркеру")],
        [KeyboardButton(text="🚫 Заблокировать")],
        [KeyboardButton(text="👤 Посмотреть профиль")],
        [KeyboardButton(text="📊 Изменить баланс")],
        [KeyboardButton(text="📢 Реклама")],
        [KeyboardButton(text="🔄 Замена реков")],
        [KeyboardButton(text="ℹ️ Информация")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_fin_keyboard():
    buttons = [
        [KeyboardButton(text="💰 Выдать профит")],
        [KeyboardButton(text="🗑 Удалить профит")],
        [KeyboardButton(text="🔄 Замена реков")],
        [KeyboardButton(text="ℹ️ Информация")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def admin_approve_keyboard(user_id):
    buttons = [
        [InlineKeyboardButton(text="✅ Принять", callback_data=f"approve_{user_id}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{user_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def withdrawal_approve_keyboard(user_id, amount):
    buttons = [[InlineKeyboardButton(text="💸 Отправить выплату", callback_data=f"pay_withdrawal_{user_id}_{amount}")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def check_keyboard(check_id, user_id):
    buttons = [
        [InlineKeyboardButton(text="✅ ВЫДАТЬ ПРОФИТ", callback_data=f"fin_approve_{check_id}")],
        [InlineKeyboardButton(text="❌ ОТКЛОНИТЬ", callback_data=f"fin_reject_{check_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def back_button():
    buttons = [[KeyboardButton(text="🔙 Назад в меню")]]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def cancel_button():
    buttons = [[KeyboardButton(text="❌ Отмена")]]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def requisites_keyboard():
    buttons = [
        [KeyboardButton(text="🇷🇺 Российская Федерация")],
        [KeyboardButton(text="🔙 Назад в меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def requisites_15k_keyboard():
    buttons = [[KeyboardButton(text="🔙 Назад в меню")]]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def support_keyboard():
    buttons = [[KeyboardButton(text="🆘 Чат поддержки")]]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)