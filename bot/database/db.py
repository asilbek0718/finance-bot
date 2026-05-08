import os
import aiosqlite
from bot.config import DB_PATH

async def init_db():
    """Initialize the database and create tables if they do not exist."""
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
        
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id BIGINT NOT NULL,
                type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.commit()

async def add_transaction(user_id: int, type: str, amount: float, category: str, description: str = ""):
    """Add a new transaction."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT INTO transactions (user_id, type, amount, category, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, type, amount, category, description))
        await db.commit()

async def get_transactions(user_id: int, days: int):
    """Get transactions for a specific user for the last N days."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('''
            SELECT * FROM transactions
            WHERE user_id = ? AND created_at >= date('now', '-' || ? || ' days')
            ORDER BY created_at DESC
        ''', (user_id, days)) as cursor:
            return await cursor.fetchall()

async def get_balance(user_id: int) -> dict:
    """Return total income, total expense and net balance for a user."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('''
            SELECT
                COALESCE(SUM(CASE WHEN type = 'income'  THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense
            FROM transactions
            WHERE user_id = ?
        ''', (user_id,)) as cursor:
            row = await cursor.fetchone()
            income  = int(row[0])
            expense = int(row[1])
            return {
                "total_income":  income,
                "total_expense": expense,
                "balance":       income - expense,
            }

async def delete_all_transactions(user_id: int) -> int:
    """Delete ALL transactions for a given user. Returns number of deleted rows."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'DELETE FROM transactions WHERE user_id = ?', (user_id,)
        )
        await db.commit()
        return cursor.rowcount

async def get_last_7_days_transactions(user_id: int):
    """Get transactions for the last 7 days for a user."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('''
            SELECT * FROM transactions
            WHERE user_id = ? AND created_at >= datetime('now', '-7 days')
            ORDER BY created_at DESC
        ''', (user_id,)) as cursor:
            return await cursor.fetchall()

async def delete_transaction(transaction_id: int, user_id: int) -> bool:
    """Delete a specific transaction belonging to a user."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('''
            DELETE FROM transactions
            WHERE id = ? AND user_id = ?
        ''', (transaction_id, user_id))
        await db.commit()
        return cursor.rowcount > 0
