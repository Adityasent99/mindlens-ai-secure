import os
import aiosqlite

DB_PATH = os.getenv("DB_PATH", "./mindlens_secure.db")

async def init_db() -> None:
    """Create table if not exists."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS journal_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mood INTEGER NOT NULL,
                journal TEXT NOT NULL,
                emotion TEXT,
                stress_trigger TEXT,
                severity INTEGER,
                burnout_risk TEXT,
                confidence_score INTEGER,
                recommendation TEXT,
                pattern_detected TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await db.commit()

async def save_entry(
    mood: int,
    journal: str,
    emotion: str,
    stress_trigger: str,
    severity: int,
    burnout_risk: str,
    confidence_score: int,
    recommendation: str,
    pattern_detected: str
) -> int:
    """Insert a row, return the new row id."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """
            INSERT INTO journal_entries (
                mood, journal, emotion, stress_trigger, severity, burnout_risk, confidence_score, recommendation, pattern_detected
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (mood, journal, emotion, stress_trigger, severity, burnout_risk, confidence_score, recommendation, pattern_detected)
        ) as cursor:
            await db.commit()
            return cursor.lastrowid

async def get_recent_entries(limit: int = 5) -> list[dict]:
    """Return last `limit` entries ordered by created_at DESC as list of dicts."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM journal_entries ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_history(limit: int = 10) -> list[dict]:
    """Return last `limit` entries with fields: id, mood, emotion, burnout_risk, confidence_score, created_at."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, mood, emotion, burnout_risk, confidence_score, created_at FROM journal_entries ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
