import sqlite3
from pathlib import Path

def get_conn(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)

def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()

    cur.execute('''
    CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        symbol TEXT,
        action TEXT,
        qty INTEGER,
        price REAL,
        value REAL,
        reason TEXT
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS equity_curve (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        equity REAL,
        cash REAL
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        symbol TEXT,
        action TEXT,
        price REAL,
        reason TEXT
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS rankings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        symbol TEXT,
        score INTEGER,
        price REAL,
        action TEXT,
        reason TEXT
    )
    ''')

    conn.commit()
    conn.close()
