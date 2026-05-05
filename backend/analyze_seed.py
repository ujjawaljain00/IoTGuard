import asyncio
import sys
import os
from sqlalchemy import select

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import AsyncSessionLocal
from models import Device, AnomalyEvent
from services import ml_engine

async def analyze_latest_scan():
    print("Analyzing latest scan for anomalies (ML only)...")
    
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Device).order_by(Device.discovered_at.desc()))
        devices = result.scalars().all()
        
        count = 0
        anomalies = 0
        for device in devices:
            if len(device.anomaly_events) > 0:
                continue
                
            anomaly_score, is_anomalous = await ml_engine.predict(device)
            
            if is_anomalous:
                event = AnomalyEvent(
                    device_id=device.id,
                    anomaly_score=anomaly_score,
                    description=f"Isolation Forest flagged {device.device_type} at {device.ip_address} (score={anomaly_score:.4f})"
                )
                db.add(event)
                anomalies += 1
            
            count += 1
            if count % 10 == 0:
                print(f"  Processed {count} devices...")
        
        await db.commit()
        print(f"Analysis complete. Processed {count} devices. Found {anomalies} new anomalies.")

if __name__ == "__main__":
    asyncio.run(analyze_latest_scan())
