# ==========================================
# handlers/admin.py — админ-панель
# ==========================================

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime

from database.db import (
    add_work_day, remove_time_slot, close_day, get_day_bookings,
    cancel_booking, get_all_bookings, get_all_slots
)
from keyboards.keyboards import (
    get_admin_menu, get_admin_calendar, get_admin_times,
    get_delete_slots, get_bookings_list,
    get_yes_no, get_schedule_dates
)
from scheduler import cancel_reminder

router = Router()


class AdminStates(StatesGroup):
    WAITING_DATE = State()
    WAITING_SLOT_TIME = State()
    WAITING_DEL_DATE = State()
    WAITING_CLOSE_DATE = State()
    WAITING_CANCEL_BOOKING = State()


# ===== АДМИН МЕНЮ =====
@router.message(F.text == "/admin")
async def admin_panel(message: Message):
    text = "⚙️ <b>Админ-панель</b>\n\nВыберите действие:"
    await message.answer(text, reply_markup=get_admin_menu(), parse_mode="HTML")


@router.callback_query(F.data == "admin_menu")
async def admin_menu(callback: CallbackQuery):
    text = "⚙️ <b>Админ-панель</b>\n\nВыберите действие:"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ДОБАВИТЬ СЛОТ =====
@router.callback_query(F.data == "admin_add_day")
async def admin_add_day(callback: CallbackQuery, state: FSMContext):
    now = datetime.now()
    await state.set_state(AdminStates.WAITING_DATE)
    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_calendar(now.year, now.month), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adate_"))
async def admin_date_selected(callback: CallbackQuery, state: FSMContext):
    date = callback.data.replace("adate_", "")
    await state.update_data(selected_date=date)
    await state.set_state(AdminStates.WAITING_SLOT_TIME)

    text = f"📅 <b>Дата:</b> {date}\n\n⏰ <b>Выберите время (8:00 - 21:00):</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_times(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("slot_"))
async def admin_slot_selected(callback: CallbackQuery, state: FSMContext):
    time = callback.data.replace("slot_", "")
    data = await state.get_data()
    date = data.get("selected_date")

    add_work_day(date, [time])

    text = f"✅ <b>Слот добавлен!</b>\n📅 {date}\n⏰ {time}"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Слот добавлен!", show_alert=True)


# ===== УДАЛИТЬ СЛОТ =====
@router.callback_query(F.data == "admin_del_slot")
async def admin_del_slot(callback: CallbackQuery, state: FSMContext):
    now = datetime.now()
    await state.set_state(AdminStates.WAITING_DEL_DATE)
    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_calendar(now.year, now.month), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("adel_date_"))
async def admin_del_date(callback: CallbackQuery, state: FSMContext):
    date = callback.data.replace("adel_date_", "")
    await state.update_data(selected_del_date=date)

    slots = get_all_slots(date)

    if not slots:
        text = f"📅 <b>На {date} нет слотов</b>"
        await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
        await state.clear()
        return

    text = f"📅 <b>Слоты на {date}:</b>\n🟢 — свободен | 🔴 — занят"
    await callback.message.edit_text(text, reply_markup=get_delete_slots(slots), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("del_"))
async def admin_delete_slot(callback: CallbackQuery, state: FSMContext):
    time = callback.data.replace("del_", "")
    data = await state.get_data()
    date = data.get("selected_del_date")

    remove_time_slot(date, time)

    text = f"✅ <b>Слот удалён:</b>\n📅 {date}\n⏰ {time}"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Слот удалён!", show_alert=True)


# ===== НАВИГАЦИЯ =====
@router.callback_query(F.data.startswith("anext_"))
async def admin_nav(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    year, month = int(parts[1]), int(parts[2])

    month += 1
    if month > 12:
        month = 1
        year += 1

    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_calendar(year, month), parse_mode="HTML")


@router.callback_query(F.data.startswith("aprev_"))
async def admin_nav_prev(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    year, month = int(parts[1]), int(parts[2])

    month -= 1
    if month < 1:
        month = 12
        year -= 1

    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_calendar(year, month), parse_mode="HTML")


# ===== ЗАКРЫТЬ ДЕНЬ =====
@router.callback_query(F.data == "admin_close_day")
async def admin_close_day_start(callback: CallbackQuery, state: FSMContext):
    now = datetime.now()
    await state.set_state(AdminStates.WAITING_CLOSE_DATE)
    text = "🚫 <b>Выберите дату для закрытия:</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_calendar(now.year, now.month), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("aclose_date_"))
async def admin_close_date(callback: CallbackQuery, state: FSMContext, bot):
    date = callback.data.replace("aclose_date_", "")

    bookings = get_day_bookings(date)
    for booking in bookings:
        cancel_booking(booking['id'])
        cancel_reminder(booking['id'])
        await bot.send_message(
            chat_id=booking['user_id'],
            text=f"😔 <b>Запись на {date} отменена</b>\n\nВаш слот был закрыт.",
            parse_mode="HTML"
        )

    close_day(date)

    text = f"🚫 <b>День {date} закрыт</b>\n\nВсе записи отменены."
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("День закрыт!", show_alert=True)


# ===== РАСПИСАНИЕ =====
@router.callback_query(F.data == "admin_schedule")
async def admin_schedule(callback: CallbackQuery, state: FSMContext):
    from database.db import get_available_dates
    dates = get_available_dates()

    if not dates:
        text = "📋 <b>Нет доступных дат</b>"
        await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
        return

    text = "📋 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_schedule_dates(dates[:20]), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("view_"))
async def admin_view_date(callback: CallbackQuery):
    date = callback.data.replace("view_", "")
    slots = get_all_slots(date)
    bookings = get_day_bookings(date)

    text = f"📋 <b>Расписание на {date}:</b>\n\n"

    for time, available in slots:
        if available:
            text += f"🟢 {time} — свободен\n"
        else:
            for b in bookings:
                if b['time'] == time:
                    text += f"🔴 {time} — {b['name']} ({b['phone']})\n"
                    break

    if not slots:
        text += "Нет слотов"

    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ВСЕ ЗАПИСИ =====
@router.callback_query(F.data == "admin_bookings")
async def admin_bookings(callback: CallbackQuery):
    bookings = get_all_bookings()

    if not bookings:
        text = "📋 <b>Нет записей</b>"
        await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
        return

    text = "📋 <b>Все записи:</b>\n\nНажмите на запись чтобы отменить:"
    await callback.message.edit_text(text, reply_markup=get_bookings_list(bookings), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("cbook_"))
async def admin_cancel_booking(callback: CallbackQuery, state: FSMContext):
    booking_id = int(callback.data.replace("cbook_", ""))
    await state.update_data(cancel_booking_id=booking_id)
    await state.set_state(AdminStates.WAITING_CANCEL_BOOKING)

    text = "⚠️ <b>Отменить запись?</b>\n\nНажмите 'Да' для подтверждения"
    await callback.message.edit_text(text, reply_markup=get_yes_no(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "yes", AdminStates.WAITING_CANCEL_BOOKING)
async def confirm_cancel(callback: CallbackQuery, state: FSMContext, bot):
    data = await state.get_data()
    booking_id = data.get("cancel_booking_id")

    user_id = cancel_booking(booking_id)
    cancel_reminder(booking_id)

    if user_id:
        await bot.send_message(
            chat_id=user_id,
            text="😔 <b>Ваша запись отменена</b>",
            parse_mode="HTML"
        )

    text = "✅ <b>Запись отменена</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Запись отменена!", show_alert=True)


@router.callback_query(F.data == "no", AdminStates.WAITING_CANCEL_BOOKING)
async def cancel_cancel(callback: CallbackQuery, state: FSMContext):
    text = "❌ <b>Отмена отменена</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer()

    text = "⚠️ <b>Отменить запись?</b>\n\nНажмите 'Да' для подтверждения"
    await callback.message.edit_text(text, reply_markup=get_yes_no_keyboard(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "yes", AdminStates.WAITING_CANCEL_BOOKING)
async def confirm_cancel(callback: CallbackQuery, state: FSMContext, bot):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён")
        return

    data = await state.get_data()
    booking_id = data.get("cancel_booking_id")

    from database.db import cancel_booking as db_cancel_booking
    user_id = db_cancel_booking(booking_id)
    cancel_reminder(booking_id)

    if user_id:
        await bot.send_message(
            chat_id=user_id,
            text="😔 <b>Ваша запись отменлена</b>\n\nАдминистратор отменил вашу запись.",
            parse_mode="HTML"
        )

    text = "✅ <b>Запись отменена</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Запись отменена!", show_alert=True)


@router.callback_query(F.data == "no", AdminStates.WAITING_CANCEL_BOOKING)
async def cancel_cancel(callback: CallbackQuery, state: FSMContext):
    text = "❌ <b>Отмена отменена</b>"
    await callback.message.edit_text(text, reply_markup=get_admin_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer()
