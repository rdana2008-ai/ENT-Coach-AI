import aiosqlite

DB_NAME = "ent_coach.db"


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def save_result(user_id, subject, topic, is_correct):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO results
            (user_id, subject, topic, is_correct)
            VALUES (?, ?, ?, ?)
        """, (user_id, subject, topic, int(is_correct)))

        await db.commit()


async def get_weak_topics(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT subject, topic, COUNT(*) AS errors
            FROM results
            WHERE user_id = ? AND is_correct = 0
            GROUP BY subject, topic
            ORDER BY errors DESC
            LIMIT 5
        """, (user_id,)) as cursor:
            return await cursor.fetchall()