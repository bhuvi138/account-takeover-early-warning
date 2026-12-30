import os, sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "atew.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, locked INTEGER DEFAULT 0,
        typing_avg REAL DEFAULT 0, typing_count INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS login_history (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
        ip TEXT, device TEXT, typing_speed REAL, success INTEGER, suspicious INTEGER DEFAULT 0,
        reason TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS failed_attempts (email TEXT, ip TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    """)
    if "recovery_hash" not in [c["name"] for c in conn.execute("PRAGMA table_info(users)")]:
        conn.execute("ALTER TABLE users ADD COLUMN recovery_hash TEXT")
    conn.close()
