# ==========================================
# handlers/user.py — для клиентов
# ==========================================

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime

from database.db import get_available_times, get_user_booking, create_booking
from keyboards.keyboards import (
    get_main_menu, get_subscribe_keyboard, get_confirm_booking,
    get_calendar, get_time_buttons,
    get_prices_menu, get_portfolio_menu, get_cancel_menu, get_back_main
)
from config import ADMIN_ID, CHANNEL_LINK, CHANNEL_ID
from scheduler import schedule_reminders

router = Router()


class BookingStates(StatesGroup):
    WAITING_NAME = State()
    WAITING_PHONE = State()
    WAITING_CONFIRM = State()


async def check_subscription(bot, user_id: int, channel_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception:
        return False


# ===== СТАРТ =====
@router.message(CommandStart())
async def cmd_start(message: Message):
    text = "🦋 <b>Добро пожаловать!</b>\n\nЯ бот мастера маникюра.\nВыберите действие:"
    await message.answer(text, reply_markup=get_main_menu(), parse_mode="HTML")


# ===== НАЗАД В МЕНЮ =====
@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    text = "🦋 <b>Главное меню</b>\n\nВыберите действие:"
    await callback.message.edit_text(text, reply_markup=get_main_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ПРАЙСЫ =====
@router.callback_query(F.data == "prices")
async def show_prices(callback: CallbackQuery):
    text = (
        "💰 <b>Прайс-лист</b>\n\n"
        "🦋 Френч — <b>1000₽</b>\n"
        "⬜ Квадрат — <b>500₽</b>"
    )
    await callback.message.edit_text(text, reply_markup=get_prices_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ПОРТФОЛИО =====
@router.callback_query(F.data == "portfolio")
async def show_portfolio(callback: CallbackQuery):
    text = "🖼 <b>Портфолио</b>\n\nНажмите кнопку чтобы посмотреть работы:"
    await callback.message.edit_text(text, reply_markup=get_portfolio_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ЗАПИСЬ =====
@router.callback_query(F.data == "book")
async def start_booking(callback: CallbackQuery, state: FSMContext, bot):
    is_subscribed = await check_subscription(bot, callback.from_user.id, CHANNEL_ID)

    if not is_subscribed:
        text = "📢 <b>Для записи необходимо подписаться на канал</b>\n\nПодпишитесь и нажмите 'Проверить подписку'"
        await callback.message.edit_text(text, reply_markup=get_subscribe_keyboard(CHANNEL_LINK), parse_mode="HTML")
        await callback.answer()
        return

    booking = get_user_booking(callback.from_user.id)
    if booking:
        text = (
            "⚠️ <b>У вас уже есть запись:</b>\n\n"
            f"📅 {booking['date']}\n"
            f"⏰ {booking['time']}\n\n"
            "Отмените текущую запись, чтобы создать новую."
        )
        await callback.message.edit_text(text, reply_markup=get_cancel_menu(), parse_mode="HTML")
        await callback.answer()
        return

    now = datetime.now()
    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_calendar(now.year, now.month), parse_mode="HTML")
    await callback.answer()


# ===== ПРОВЕРКА ПОДПИСКИ =====
@router.callback_query(F.data == "check_sub")
async def check_sub(callback: CallbackQuery, state: FSMContext, bot):
    is_subscribed = await check_subscription(bot, callback.from_user.id, CHANNEL_ID)

    if is_subscribed:
        await callback.answer("✅ Подписка подтверждена!", show_alert=True)
        now = datetime.now()
        text = "📅 <b>Выберите дату:</b>"
        await callback.message.edit_text(text, reply_markup=get_calendar(now.year, now.month), parse_mode="HTML")
    else:
        text = "❌ <b>Подписка не подтверждена</b>\n\nПодпишитесь на канал и нажмите 'Проверить подписку'"
        await callback.message.edit_text(text, reply_markup=get_subscribe_keyboard(CHANNEL_LINK), parse_mode="HTML")
        await callback.answer("Подпишитесь!", show_alert=True)


# ===== НАВИГАЦИЯ ПО КАЛЕНДАРЮ =====
@router.callback_query(F.data.startswith("next_"))
async def calendar_next(callback: CallbackQuery):
    parts = callback.data.split("_")
    year, month = int(parts[1]), int(parts[2])

    month += 1
    if month > 12:
        month = 1
        year += 1

    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_calendar(year, month), parse_mode="HTML")


@router.callback_query(F.data.startswith("prev_"))
async def calendar_prev(callback: CallbackQuery):
    parts = callback.data.split("_")
    year, month = int(parts[1]), int(parts[2])

    month -= 1
    if month < 1:
        month = 12
        year -= 1

    text = "📅 <b>Выберите дату:</b>"
    await callback.message.edit_text(text, reply_markup=get_calendar(year, month), parse_mode="HTML")


# ===== ВЫБОР ДАТЫ =====
@router.callback_query(F.data.startswith("date_"))
async def date_selected(callback: CallbackQuery, state: FSMContext):
    date = callback.data.replace("date_", "")
    times = get_available_times(date)

    if not times:
        text = f"😔 <b>На {date} нет свободного времени</b>\n\nВыберите другую дату."
        now = datetime.now()
        await callback.message.edit_text(text, reply_markup=get_calendar(now.year, now.month), parse_mode="HTML")
        await callback.answer()
        return

    await state.update_data(selected_date=date)
    await state.set_state(BookingStates.WAITING_NAME)

    text = f"📅 <b>Дата:</b> {date}\n\n⏰ <b>Выберите время:</b>"
    await callback.message.edit_text(text, reply_markup=get_time_buttons(times), parse_mode="HTML")
    await callback.answer()


# ===== ВЫБОР ВРЕМЕНИ =====
@router.callback_query(F.data.startswith("time_"))
async def time_selected(callback: CallbackQuery, state: FSMContext):
    time = callback.data.replace("time_", "")
    data = await state.get_data()
    date = data.get("selected_date")

    await state.update_data(selected_time=time)
    await state.set_state(BookingStates.WAITING_NAME)

    text = f"⏰ <b>Время:</b> {time}\n\n📝 <b>Введите ваше имя:</b>"
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


# ===== ВВОД ИМЕНИ =====
@router.message(BookingStates.WAITING_NAME)
async def get_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("❌ Имя слишком короткое. Введите имя:")
        return

    await state.update_data(name=name)
    await state.set_state(BookingStates.WAITING_PHONE)

    await message.answer("📝 <b>Введите номер телефона:</b>", parse_mode="HTML")


# ===== ВВОД ТЕЛЕФОНА =====
@router.message(BookingStates.WAITING_PHONE)
async def get_phone(message: Message, state: FSMContext):
    phone = message.text.strip()

    if len(phone) < 7:
        await message.answer("❌ Неверный номер. Введите номер телефона:")
        return

    await state.update_data(phone=phone)
    await state.set_state(BookingStates.WAITING_CONFIRM)

    data = await state.get_data()

    text = (
        "✅ <b>Проверьте данные:</b>\n\n"
        f"📅 Дата: {data['selected_date']}\n"
        f"⏰ Время: {data['selected_time']}\n"
        f"👤 Имя: {data['name']}\n"
        f"📱 Телефон: {phone}\n\n"
        "Всё верно?"
    )
    await message.answer(text, reply_markup=get_confirm_booking(), parse_mode="HTML")


# ===== ПОДТВЕРЖДЕНИЕ ЗАПИСИ =====
@router.callback_query(F.data == "confirm_yes", BookingStates.WAITING_CONFIRM)
async def confirm_yes(callback: CallbackQuery, state: FSMContext, bot):
    data = await state.get_data()

    booking_id = create_booking(
        user_id=callback.from_user.id,
        date=data['selected_date'],
        time=data['selected_time'],
        name=data['name'],
        phone=data['phone']
    )

    schedule_reminders(bot, booking_id, callback.from_user.id, data['selected_date'], data['selected_time'])

    # Отправляем админу
    admin_text = (
        "📋 <b>НОВАЯ ЗАПИСЬ!</b>\n\n"
        f"📅 Дата: {data['selected_date']}\n"
        f"⏰ Время: {data['selected_time']}\n"
        f"👤 Имя: {data['name']}\n"
        f"📱 Телефон: {data['phone']}"
    )
    await bot.send_message(chat_id=ADMIN_ID, text=admin_text, parse_mode="HTML")

    text = (
        "✅ <b>Вы записаны!</b>\n\n"
        f"📅 {data['selected_date']}\n"
        f"⏰ {data['selected_time']}\n"
        f"👤 {data['name']}\n\n"
        "Ждём вас! 💅"
    )
    await callback.message.edit_text(text, reply_markup=get_cancel_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Запись создана!", show_alert=True)


@router.callback_query(F.data == "confirm_no", BookingStates.WAITING_CONFIRM)
async def confirm_no(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ <b>Запись отменена</b>", reply_markup=get_main_menu(), parse_mode="HTML")
    await callback.answer()


# ===== ОТМЕНА ЗАПИСИ =====
@router.callback_query(F.data == "cancel")
async def cancel_booking(callback: CallbackQuery, bot, state: FSMContext):
    booking = get_user_booking(callback.from_user.id)

    if not booking:
        await callback.message.edit_text("❌ <b>У вас нет активной записи</b>", reply_markup=get_main_menu(),
                                         parse_mode="HTML")
        await callback.answer()
        return

    text = (
        "❌ <b>Отменить запись?</b>\n\n"
        f"📅 {booking['date']}\n"
        f"⏰ {booking['time']}"
    )
    from keyboards.keyboards import get_yes_no
    from config import ADMIN_ID
    await callback.message.edit_text(text, reply_markup=get_yes_no(), parse_mode="HTML")
    await state.update_data(cancel_booking_id=booking['id'])
    await callback.answer()


@router.callback_query(F.data == "yes")
async def confirm_cancel(callback: CallbackQuery, state: FSMContext, bot):
    data = await state.get_data()
    booking_id = data.get("cancel_booking_id")

    if booking_id:
        from database.db import cancel_booking as db_cancel
        user_id = db_cancel(booking_id)
        from scheduler import cancel_reminder
        cancel_reminder(booking_id)

        if user_id and user_id != callback.from_user.id:
            await bot.send_message(
                chat_id=user_id,
                text="😔 <b>Ваша запись отменена</b>",
                parse_mode="HTML"
            )

    await callback.message.edit_text("✅ <b>Запись отменена</b>", reply_markup=get_main_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer("Запись отменена!", show_alert=True)


@router.callback_query(F.data == "no")
async def cancel_cancel(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("👍 <b>Запись сохранена</b>", reply_markup=get_cancel_menu(), parse_mode="HTML")
    await state.clear()
    await callback.answer()
