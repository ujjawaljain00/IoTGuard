import asyncio
import sys
import os
from sqlalchemy import text

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import engine, init_db
from seed_devices import seed_lab
from analyze_seed import analyze_latest_scan

async def full_cleanup(keep_model: bool = True):
    print(f"Starting system cleanup (keep_model={keep_model})...")
    
    # 1. Drop and recreate all tables
    async with engine.begin() as conn:
        print("  Wiping scan and device tables...")
        await conn.execute(text("PRAGMA foreign_keys = OFF;"))
        await conn.execute(text("DROP TABLE IF EXISTS reports;"))
        await conn.execute(text("DROP TABLE IF EXISTS anomaly_events;"))
        await conn.execute(text("DROP TABLE IF EXISTS devices;"))
        await conn.execute(text("DROP TABLE IF EXISTS scans;"))
        await conn.execute(text("PRAGMA foreign_keys = ON;"))
    
    # 2. Re-initialize
    await init_db()
    print("  Database schema re-initialized.")
    
    # 3. Re-seed
    await seed_lab(100)
    
    # 4. Re-analyze (using existing model)
    await analyze_latest_scan()
    
    print("\nScan data cleared. System repopulated with 100 fresh devices.")

if __name__ == "__main__":
    asyncio.run(full_cleanup())
