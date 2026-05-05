import asyncio
import sys
import os
from sqlalchemy import text

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import engine, init_db

async def wipe_all_scans():
    print("Wiping all scan and device data from database...")
    
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = OFF;"))
        await conn.execute(text("DROP TABLE IF EXISTS reports;"))
        await conn.execute(text("DROP TABLE IF EXISTS anomaly_events;"))
        await conn.execute(text("DROP TABLE IF EXISTS devices;"))
        await conn.execute(text("DROP TABLE IF EXISTS scans;"))
        await conn.execute(text("PRAGMA foreign_keys = ON;"))
    
    await init_db()
    print("Database is now clean and empty. (ML model preserved)")

if __name__ == "__main__":
    asyncio.run(wipe_all_scans())
