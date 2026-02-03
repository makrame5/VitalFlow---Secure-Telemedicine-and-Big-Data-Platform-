#!/usr/bin/env python3
"""Simulate real-time streaming of vital signs directly into MongoDB.

This bypasses Kafka/Spark for prototyping: it just inserts synthetic
sensor_data documents every few seconds so the Flask UI shows live data.
"""

import random
import time
from datetime import datetime

from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "hospital"
COLLECTION = "sensor_data"

# Patients to simulate
PATIENT_IDS = [1, 2, 3, 4, 5]
DEVICE_NAMES = ["Bedside-Monitor-A", "Bedside-Monitor-B", "Wearable-1", "Wearable-2"]

INTERVAL_SECONDS = 2  # time between batches of inserts


def generate_vitals(patient_id: int) -> dict:
    """Generate a realistic random vital sign set for one patient."""
    # Heart rate baseline and noise
    hr = int(random.normalvariate(80, 10))
    hr = max(50, min(140, hr))

    spo2 = int(random.normalvariate(97, 2))
    spo2 = max(88, min(100, spo2))

    temp = random.normalvariate(36.8, 0.3)
    temp = max(35.5, min(40.0, temp))

    now = datetime.utcnow().isoformat()

    return {
        "patient_id": patient_id,
        "timestamp": now,
        "heart_rate": hr,
        "spo2": spo2,
        "temperature": round(temp, 2),
        "device": random.choice(DEVICE_NAMES),
    }


def main() -> None:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]
    coll = db[COLLECTION]

    print("=" * 60)
    print("📡 SIMULATED REAL-TIME STREAM → MongoDB.hospital.sensor_data")
    print(f"Patients simulés: {PATIENT_IDS}")
    print(f"Insertion toutes les {INTERVAL_SECONDS}s")
    print("Ctrl+C pour arrêter")
    print("=" * 60)

    try:
        while True:
            docs = [generate_vitals(pid) for pid in PATIENT_IDS]
            result = coll.insert_many(docs)
            ts = docs[0]["timestamp"]
            print(f"[{ts}] +{len(result.inserted_ids)} mesures insérées")
            time.sleep(INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\n🛑 Simulation arrêtée par l'utilisateur")
    finally:
        client.close()


if __name__ == "__main__":
    main()
