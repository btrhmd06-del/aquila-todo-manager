# backend/db.py
import os
import sys
import sqlite3
from pathlib import Path


def is_frozen_exe() -> bool:
    # PyInstaller'da True olur
    return getattr(sys, "frozen", False) is True


def base_dir() -> Path:
    """
    - Normal çalıştırma: proje kökü (backend/..)
    - PyInstaller exe: exe'nin bulunduğu klasör
    """
    if is_frozen_exe():
        bd = Path(sys.executable).resolve().parent
        print(f" EXE modunda çalışıyor | base_dir={bd}", flush=True)
        return bd

    bd = Path(__file__).resolve().parent.parent
    print(f" Script modunda çalışıyor | base_dir={bd}", flush=True)
    return bd


def resolve_db_path() -> Path:
    """
    Öncelik sırası:
    1) ENV override -> AQUILA_DB_PATH
    2) exe ise -> exe klasörü /data/aquila.db
    3) normal ise -> proje kökü /data/aquila.db
    """
    env = (os.getenv("AQUILA_DB_PATH") or "").strip()
    if env:
        p = Path(env).expanduser().resolve()
        print(f" AQUILA_DB_PATH kullanılıyor -> {p}", flush=True)
        return p

    root = base_dir()
    p = (root / "data" / "aquila.db").resolve()
    print(f" Varsayılan DB path -> {p}", flush=True)
    return p


DB_PATH: Path = resolve_db_path()


def get_connection():
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f" DB bağlantı hatası: {e}", flush=True)
        raise


def create_tables():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        birth_date_ts INTEGER NOT NULL,   -- epoch (saniye)
        email TEXT NOT NULL,
        created_at_ts INTEGER NOT NULL    -- epoch (saniye)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        start_date TEXT NOT NULL,         -- YYYY-MM-DD
        end_date TEXT NOT NULL,           -- YYYY-MM-DD
        status TEXT NOT NULL DEFAULT 'pending',
        created_at_ts INTEGER NOT NULL,   -- epoch
        updated_at_ts INTEGER,            -- epoch
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)

    conn.commit()
    conn.close()
    print(f"✅ DB hazır: {DB_PATH}", flush=True)