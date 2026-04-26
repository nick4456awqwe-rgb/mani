# ==========================================
# keyboards/keyboards.py — все кнопки
# ==========================================

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime
from calendar import monthrange


# ===== ГЛАВНОЕ МЕНЮ =====
def get_main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Записаться", callback_data="book")],
        [InlineKeyboardButton(text="❌ Отменить запись", callback_data="cancel")],
        [InlineKeyboardButton(text="💰 Прайсы", callback_data="prices")],
        [InlineKeyboardButton(text="🖼 Портфолио", callback_data="portfolio")],
    ])


def get_prices_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


def get_portfolio_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼 Смотреть портфолио", url="https://ru.pinterest.com/crystalwithluv/_created/")],
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


def get_cancel_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


def get_back_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


# ===== ПОДПИСКА =====
def get_subscribe_keyboard(channel_link: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Подписаться", url=channel_link)],
        [InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_sub")],
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


# ===== ПОДТВЕРЖДЕНИЕ =====
def get_confirm_booking():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_yes")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="confirm_no")],
    ])


def get_yes_no():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да", callback_data="yes")],
        [InlineKeyboardButton(text="❌ Нет", callback_data="no")],
    ])


# ===== КАЛЕНДАРЬ ДЛЯ КЛИЕНТА =====
def get_calendar(year: int, month: int):
    keyboard = []
    month_names = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                   'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

    keyboard.append([
        InlineKeyboardButton(text="◀️", callback_data=f"prev_{year}_{month}"),
        InlineKeyboardButton(text=f"{month_names[month - 1]} {year}", callback_data=" "),
        InlineKeyboardButton(text="▶️", callback_data=f"next_{year}_{month}"),
    ])

    keyboard.append([
        InlineKeyboardButton(text=day, callback_data=" ")
        for day in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    ])

    first_day = datetime(year, month, 1)
    _, days_in_month = monthrange(year, month)
    offset = first_day.weekday()

    week = []
    for _ in range(offset):
        week.append(InlineKeyboardButton(text=" ", callback_data=" "))

    today = datetime.now().date()

    for day in range(1, days_in_month + 1):
        date_str = f"{year}-{month:02d}-{day:02d}"
        date_obj = datetime(year, month, day).date()

        if date_obj >= today:
            week.append(InlineKeyboardButton(text=str(day), callback_data=f"date_{date_str}"))
        else:
            week.append(InlineKeyboardButton(text=" ", callback_data=" "))

        if len(week) == 7:
            keyboard.append(week)
            week = []

    if week:
        while len(week) < 7:
            week.append(InlineKeyboardButton(text=" ", callback_data=" "))
        keyboard.append(week)

    keyboard.append([InlineKeyboardButton(text="🔙 Меню", callback_data="back_main")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== ВЫБОР ВРЕМЕНИ =====
def get_time_buttons(times: list):
    keyboard = []
    row = []

    for time in times:
        row.append(InlineKeyboardButton(text=time, callback_data=f"time_{time}"))
        if len(row) == 3:
            keyboard.append(row)
            row = []

    if row:
        while len(row) < 3:
            row.append(InlineKeyboardButton(text=" ", callback_data=" "))
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_dates")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== АДМИН МЕНЮ =====
def get_admin_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Добавить слот", callback_data="admin_add_day")],
        [InlineKeyboardButton(text="➖ Удалить слот", callback_data="admin_del_slot")],
        [InlineKeyboardButton(text="🚫 Закрыть день", callback_data="admin_close_day")],
        [InlineKeyboardButton(text="📋 Расписание", callback_data="admin_schedule")],
        [InlineKeyboardButton(text="📊 Все записи", callback_data="admin_bookings")],
        [InlineKeyboardButton(text="🦋 Меню", callback_data="back_main")],
    ])


# ===== КАЛЕНДАРЬ ДЛЯ АДМИНА =====
def get_admin_calendar(year: int, month: int):
    keyboard = []
    month_names = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                   'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

    keyboard.append([
        InlineKeyboardButton(text="◀️", callback_data=f"aprev_{year}_{month}"),
        InlineKeyboardButton(text=f"{month_names[month - 1]} {year}", callback_data=" "),
        InlineKeyboardButton(text="▶️", callback_data=f"anext_{year}_{month}"),
    ])

    keyboard.append([
        InlineKeyboardButton(text=day, callback_data=" ")
        for day in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    ])

    first_day = datetime(year, month, 1)
    _, days_in_month = monthrange(year, month)
    offset = first_day.weekday()

    week = []
    for _ in range(offset):
        week.append(InlineKeyboardButton(text=" ", callback_data=" "))

    for day in range(1, days_in_month + 1):
        date_str = f"{year}-{month:02d}-{day:02d}"
        week.append(InlineKeyboardButton(text=str(day), callback_data=f"adate_{date_str}"))

        if len(week) == 7:
            keyboard.append(week)
            week = []

    if week:
        while len(week) < 7:
            week.append(InlineKeyboardButton(text=" ", callback_data=" "))
        keyboard.append(week)

    keyboard.append([InlineKeyboardButton(text="🔙 В меню", callback_data="admin_menu")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== ВЫБОР ВРЕМЕНИ ДЛЯ АДМИНА (8-21) =====
def get_admin_times():
    keyboard = []
    row = []

    for hour in range(8, 22):
        time_str = f"{hour:02d}:00"
        row.append(InlineKeyboardButton(text=time_str, callback_data=f"slot_{time_str}"))
        if len(row) == 4:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== СЛОТЫ ДЛЯ УДАЛЕНИЯ =====
def get_delete_slots(slots: list):
    keyboard = []

    for time, available in slots:
        status = "🟢" if available else "🔴"
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status} {time}",
                callback_data=f"del_{time}"
            )
        ])

    keyboard.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_del_slot")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== СПИСОК ЗАПИСЕЙ =====
def get_bookings_list(bookings: list):
    keyboard = []

    for b in bookings:
        text = f"❌ {b['date']} {b['time']} - {b['name']}"
        keyboard.append([
            InlineKeyboardButton(text=text, callback_data=f"cbook_{b['id']}")
        ])

    keyboard.append([InlineKeyboardButton(text="🔙 В меню", callback_data="admin_menu")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ===== ДАТЫ ДЛЯ РАСПИСАНИЯ =====
def get_schedule_dates(dates: list):
    keyboard = []
    row = []

    for date in dates[:20]:
        row.append(InlineKeyboardButton(
            text=date[5:],
            callback_data=f"view_{date}"
        ))
        if len(row) == 4:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton(text="🔙 В меню", callback_data="admin_menu")])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)
