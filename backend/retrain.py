import asyncio
import sys
import os
from sqlalchemy import select

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import AsyncSessionLocal
from models import Device
from services import ml_engine

async def retrain_model():
    print("Retraining ML model on current population...")
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Device))
        devices = result.scalars().all()
        
        if not devices:
            print("No devices found for training.")
            return
            
        result = await ml_engine.train(devices)
        print(f"Model trained on {result['samples']} samples and saved to {result['model_path']}")

if __name__ == "__main__":
    asyncio.run(retrain_model())
