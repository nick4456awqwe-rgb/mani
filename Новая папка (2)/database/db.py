# ==========================================
# database/db.py — работа с SQLite
# ==========================================

import sqlite3
from datetime import datetime, timedelta
from contextlib import contextmanager
from config import DB_PATH


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS work_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS time_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                is_available INTEGER DEFAULT 1,
                UNIQUE(date, time)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                created_at TEXT NOT NULL,
                reminder_24h INTEGER DEFAULT 0,
                reminder_1h INTEGER DEFAULT 0
            )
        """)
        
        conn.commit()


def get_available_dates():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT date 
            FROM time_slots 
            WHERE is_available = 1 
            AND date >= date('now')
            ORDER BY date
        """)
        return [row['date'] for row in cursor.fetchall()]


def get_available_times(date: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT time FROM time_slots 
            WHERE date = ? AND is_available = 1 
            ORDER BY time
        """, (date,))
        return [row['time'] for row in cursor.fetchall()]


def get_all_slots(date: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT time, is_available FROM time_slots 
            WHERE date = ? ORDER BY time
        """, (date,))
        return [(row['time'], row['is_available']) for row in cursor.fetchall()]


def add_work_day(date: str, times: list):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO work_days (date) VALUES (?)
        """, (date,))
        
        for time in times:
            cursor.execute("""
                INSERT OR IGNORE INTO time_slots (date, time) VALUES (?, ?)
            """, (date, time))
        
        conn.commit()


def remove_time_slot(date: str, time: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM time_slots WHERE date = ? AND time = ?
        """, (date, time))
        conn.commit()


def close_day(date: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM bookings WHERE date = ?", (date,))
        cursor.execute("DELETE FROM time_slots WHERE date = ?", (date,))
        cursor.execute("DELETE FROM work_days WHERE date = ?", (date,))
        conn.commit()


def create_booking(user_id: int, date: str, time: str, name: str, phone: str) -> int:
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE time_slots SET is_available = 0 
            WHERE date = ? AND time = ?
        """, (date, time))
        
        cursor.execute("""
            INSERT INTO bookings (user_id, date, time, name, phone, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, date, time, name, phone, datetime.now().isoformat()))
        
        booking_id = cursor.lastrowid
        conn.commit()
        return booking_id


def cancel_booking(booking_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT date, time, user_id FROM bookings WHERE id = ?
        """, (booking_id,))
        booking = cursor.fetchone()
        
        if booking:
            cursor.execute("""
                UPDATE time_slots SET is_available = 1 
                WHERE date = ? AND time = ?
            """, (booking['date'], booking['time']))
            
            cursor.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
            
            conn.commit()
            return booking['user_id']
        return None


def get_user_booking(user_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM bookings WHERE user_id = ? 
            ORDER BY date, time LIMIT 1
        """, (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_bookings():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM bookings ORDER BY date, time
        """)
        return [dict(row) for row in cursor.fetchall()]


def get_day_bookings(date: str):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM bookings WHERE date = ? ORDER BY time
        """, (date,))
        return [dict(row) for row in cursor.fetchall()]
