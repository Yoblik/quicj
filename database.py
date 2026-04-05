import asyncpg
from config import DATABASE_URL

class Database:
    def __init__(self):
        self.pool = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(DATABASE_URL)

    async def create_tables(self):
        async with self.pool.acquire() as conn:
            await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                telegram_id BIGINT UNIQUE,
                device TEXT,
                mode TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            );
            """)

    async def add_user(self, telegram_id):
        async with self.pool.acquire() as conn:
            await conn.execute("""
            INSERT INTO users (telegram_id)
            VALUES ($1)
            ON CONFLICT (telegram_id) DO NOTHING
            """, telegram_id)

    async def update_device(self, telegram_id, device):
        async with self.pool.acquire() as conn:
            await conn.execute("""
            UPDATE users SET device=$1 WHERE telegram_id=$2
            """, device, telegram_id)

    async def update_mode(self, telegram_id, mode):
        async with self.pool.acquire() as conn:
            await conn.execute("""
            UPDATE users SET mode=$1 WHERE telegram_id=$2
            """, mode, telegram_id)

    async def get_all_users(self):
        async with self.pool.acquire() as conn:
            return await conn.fetch("SELECT telegram_id FROM users")

    async def stats(self):
        async with self.pool.acquire() as conn:
            total = await conn.fetchval("SELECT COUNT(*) FROM users")
            return total