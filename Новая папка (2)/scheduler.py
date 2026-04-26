# ==========================================
# scheduler.py — напоминания за 24ч и 1ч
# ==========================================

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.triggers.date import DateTrigger
from datetime import datetime, timedelta
from aiogram import Bot

scheduler = AsyncIOScheduler(
    jobstores={
        "default": SQLAlchemyJobStore(url="sqlite:///scheduler_jobs.db")
    }
)


def start_scheduler():
    if not scheduler.running:
        scheduler.start()


async def send_reminder_24h(bot: Bot, user_id: int, date: str, time: str):
    """Напоминание за 24 часа."""
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                f"💅 <b>Напоминание о записи!</b>\n\n"
                f"Вы записаны на маникюр <b>завтра в {time}</b>.\n"
                f"Ждём вас! ✨"
            ),
            parse_mode="HTML"
        )
        print(f"[24h] Отправлено напоминание пользователю {user_id}")
    except Exception as e:
        print(f"[24h Error] {e}")


async def send_reminder_1h(bot: Bot, user_id: int, date: str, time: str):
    """Напоминание за 1 час."""
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                f"⏰ <b>Напоминание через час!</b>\n\n"
                f"Вы записаны на маникюр <b>через час — {time}</b>.\n"
                f"Ждём вас! 💅"
            ),
            parse_mode="HTML"
        )
        print(f"[1h] Отправлено напоминание пользователю {user_id}")
    except Exception as e:
        print(f"[1h Error] {e}")


def schedule_reminders(bot: Bot, booking_id: int, user_id: int, date: str, time: str):
    """
    Планирует напоминания за 24ч и 1ч.
    Вызывается при создании записи.
    """
    try:
        appointment_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    except:
        try:
            appointment_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H")
            time += ":00"
        except:
            print(f"[Scheduler] Не удалось распознать время: {time}")
            return
    
    now = datetime.now()
    
    # Напоминание за 24 часа
    remind_24h = appointment_dt - timedelta(hours=24)
    if remind_24h > now:
        job_id_24h = f"reminder_24h_{booking_id}"
        scheduler.add_job(
            send_reminder_24h,
            trigger=DateTrigger(run_date=remind_24h),
            args=[bot, user_id, date, time],
            id=job_id_24h,
            replace_existing=True,
            misfire_grace_time=3600,
        )
        print(f"[Scheduler] Запланировано напоминание 24ч: {remind_24h}")
    
    # Напоминание за 1 час
    remind_1h = appointment_dt - timedelta(hours=1)
    if remind_1h > now:
        job_id_1h = f"reminder_1h_{booking_id}"
        scheduler.add_job(
            send_reminder_1h,
            trigger=DateTrigger(run_date=remind_1h),
            args=[bot, user_id, date, time],
            id=job_id_1h,
            replace_existing=True,
            misfire_grace_time=3600,
        )
        print(f"[Scheduler] Запланировано напоминание 1ч: {remind_1h}")


def cancel_reminder(booking_id: int):
    """Удаляет напоминания при отмене записи."""
    job_id_24h = f"reminder_24h_{booking_id}"
    job_id_1h = f"reminder_1h_{booking_id}"
    
    for job_id in [job_id_24h, job_id_1h]:
        try:
            scheduler.remove_job(job_id)
            print(f"[Scheduler] Удалено напоминание: {job_id}")
        except:
            pass
