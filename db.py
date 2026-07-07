import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hypertrophy.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS programs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS workout_days (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            program_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            day_order   INTEGER DEFAULT 0,
            FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS exercises (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            workout_day_id   INTEGER NOT NULL,
            name             TEXT NOT NULL,
            muscle_group     TEXT DEFAULT '',
            sets_target      INTEGER DEFAULT 3,
            reps_min         INTEGER DEFAULT 8,
            reps_max         INTEGER DEFAULT 12,
            rest_sec         INTEGER DEFAULT 90,
            weight_increment REAL DEFAULT 2.5,
            exercise_order   INTEGER DEFAULT 0,
            weight_note      TEXT DEFAULT '',
            FOREIGN KEY (workout_day_id) REFERENCES workout_days(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            workout_day_id INTEGER NOT NULL,
            date           TEXT NOT NULL,
            completed      INTEGER DEFAULT 0,
            started_at     TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at   TEXT,
            FOREIGN KEY (workout_day_id) REFERENCES workout_days(id)
        );
        CREATE TABLE IF NOT EXISTS set_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  INTEGER NOT NULL,
            exercise_id INTEGER NOT NULL,
            set_number  INTEGER NOT NULL,
            weight_lbs  REAL NOT NULL DEFAULT 0,
            reps        INTEGER NOT NULL DEFAULT 0,
            completed   INTEGER DEFAULT 0,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (exercise_id) REFERENCES exercises(id)
        );
    """)
    conn.commit()
    # Migrate: add weight_note if DB predates this column
    try:
        conn.execute("ALTER TABLE exercises ADD COLUMN weight_note TEXT DEFAULT ''")
        conn.commit()
    except Exception:
        pass
    conn.close()
