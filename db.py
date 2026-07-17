import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hypertrophy.db")

TURSO_URL = os.environ.get("TURSO_DATABASE_URL")
TURSO_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")


class _Row:
    """Mimics sqlite3.Row (index + column-name access) for libsql query results."""
    __slots__ = ("_values", "_index")

    def __init__(self, columns, values):
        self._values = values
        self._index = {name: i for i, name in enumerate(columns)}

    def __getitem__(self, key):
        if isinstance(key, str):
            return self._values[self._index[key]]
        return self._values[key]

    def keys(self):
        return list(self._index.keys())

    def __repr__(self):
        return repr(dict(zip(self._index, self._values)))


class _CursorWrapper:
    def __init__(self, cursor):
        self._cursor = cursor

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def _wrap(self, row):
        columns = [d[0] for d in self._cursor.description]
        return _Row(columns, row)

    def fetchone(self):
        row = self._cursor.fetchone()
        return self._wrap(row) if row is not None else None

    def fetchall(self):
        return [self._wrap(r) for r in self._cursor.fetchall()]


class _ConnWrapper:
    """Wraps a libsql remote connection so it matches the sqlite3 API surface this app uses."""
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        return _CursorWrapper(self._conn.execute(sql, params))

    def executescript(self, sql):
        return self._conn.executescript(sql)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def get_db():
    if TURSO_URL:
        import libsql
        conn = _ConnWrapper(libsql.connect(database=TURSO_URL, auth_token=TURSO_TOKEN))
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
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
