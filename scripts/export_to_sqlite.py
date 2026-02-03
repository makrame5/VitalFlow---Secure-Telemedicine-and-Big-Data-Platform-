#!/usr/bin/env python3
# export_to_sqlite_simple.py
import sqlite3
import os
import time
from datetime import datetime, timedelta
from pymongo import MongoClient
import json

print("=" * 60)
print("EXPORT MONGODB → SQLITE POUR GRAFANA")
print("=" * 60)

# 1. CONNEXIONS
print("1. Connexions aux bases...")
mongo = MongoClient(
    'mongodb://localhost:27017/',
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    socketTimeoutMS=10000
)

# Chemin de la base SQLite configurable par variable d'environnement
# Par défaut, écrit dans le dossier du projet
db_path = os.environ.get('HOSPITAL_SQLITE_PATH', '/home/hadoop/Desktop/Big Data/scripts/hospital_data.db')
sqlite = sqlite3.connect(db_path, check_same_thread=False)
cursor = sqlite.cursor()

# Activer un mode journal adapté aux lectures concurrentes (Grafana)
# Choix via env: HOSPITAL_SQLITE_JOURNAL in {WAL, MEMORY, DELETE, OFF}
try:
    jmode = os.environ.get('HOSPITAL_SQLITE_JOURNAL', 'WAL').upper()
    if jmode not in {'WAL', 'MEMORY', 'DELETE', 'OFF'}:
        jmode = 'WAL'
    cursor.execute(f'PRAGMA journal_mode={jmode};')
    cursor.execute('PRAGMA synchronous=NORMAL;')
except Exception:
    pass

# 2. CRÉER TABLES
print("2. Création des tables SQLite...")
cursor.execute('''
CREATE TABLE IF NOT EXISTS vital_signs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    timestamp DATETIME,
    heart_rate INTEGER,
    spo2 INTEGER,
    temperature REAL,
    device TEXT,
    hour TEXT,
    day TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    alert_type TEXT,
    value REAL,
    timestamp DATETIME,
    resolved INTEGER DEFAULT 0
)
''')

sqlite.commit()
print("✓ Tables prêtes")

# 3. EXPORT INITIAL
print("3. Export initial...")
db = mongo.hospital
# Optimiser la requête initiale
db.sensor_data.create_index('timestamp')

# Dernières 24 heures
last_24h = datetime.now() - timedelta(hours=24)

# Récupérer depuis MongoDB
docs = db.sensor_data.find(
    {"timestamp": {"$gte": last_24h.isoformat()}}
).batch_size(1000).limit(20000)

count = 0
processed = 0
for doc in docs:
    try:
        # Extraire date/heure pour Grafana
        ts = doc.get('timestamp', '')
        dt = datetime.fromisoformat(ts.replace('Z', '')) if ts else datetime.now()

        cursor.execute('''
            INSERT OR REPLACE INTO vital_signs 
            (patient_id, timestamp, heart_rate, spo2, temperature, device, hour, day)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            doc.get('patient_id'),
            dt,
            doc.get('heart_rate'),
            doc.get('spo2'),
            doc.get('temperature'),
            doc.get('device', 'Unknown'),
            dt.strftime('%Y-%m-%d %H:00'),
            dt.strftime('%Y-%m-%d')
        ))
        count += 1
    except Exception:
        pass

    processed += 1
    if processed % 1000 == 0:
        sqlite.commit()
        print(f"… {processed} documents traités")

sqlite.commit()
print(f"✓ {count} documents exportés")

# 4. DÉTECTER ALERTES
print("4. Détection des alertes...")
cursor.execute('''
    INSERT INTO alerts (patient_id, alert_type, value, timestamp)
    SELECT 
        patient_id,
        CASE 
            WHEN heart_rate > 120 THEN 'TAUX CARDIAQUE ÉLEVÉ'
            WHEN heart_rate < 50 THEN 'TAUX CARDIAQUE BAS'
            WHEN spo2 < 92 THEN 'SPO2 BAS'
            WHEN temperature > 38.5 THEN 'FIÈVRE'
            ELSE 'NORMAL'
        END as alert_type,
        CASE 
            WHEN heart_rate > 120 THEN heart_rate
            WHEN heart_rate < 50 THEN heart_rate
            WHEN spo2 < 92 THEN spo2
            WHEN temperature > 38.5 THEN temperature
            ELSE NULL
        END as value,
        timestamp
    FROM vital_signs
    WHERE (heart_rate > 120 OR heart_rate < 50 OR spo2 < 92 OR temperature > 38.5)
    AND timestamp >= datetime('now', '-1 hour')
''')

alerts_count = cursor.execute("SELECT COUNT(*) FROM alerts WHERE resolved = 0").fetchone()[0]
print(f"✓ {alerts_count} alertes détectées")

# 5. BOUCLE CONTINUE (SIMPLIFIÉE - UN SEUL THREAD)
print("\n" + "=" * 60)
print("📊 EXPORTEUR ACTIF")
print("=" * 60)
print("Base SQLite:", db_path)
print("Tables: vital_signs, alerts")
print("\nAppuyez sur Ctrl+C pour arrêter")
print("=" * 60)

try:
    last_check = datetime.now() - timedelta(minutes=5)
    
    while True:
        # Chercher NOUVELLES données depuis MongoDB
        new_docs = db.sensor_data.find({
            "timestamp": {"$gte": last_check.isoformat()}
        })
        
        new_count = 0
        for doc in new_docs:
            try:
                ts = doc.get('timestamp', '')
                dt = datetime.fromisoformat(ts.replace('Z', '')) if ts else datetime.now()
                
                cursor.execute('''
                    INSERT OR IGNORE INTO vital_signs 
                    (patient_id, timestamp, heart_rate, spo2, temperature, device, hour, day)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    doc.get('patient_id'),
                    dt,
                    doc.get('heart_rate'),
                    doc.get('spo2'),
                    doc.get('temperature'),
                    doc.get('device', 'Unknown'),
                    dt.strftime('%Y-%m-%d %H:00'),
                    dt.strftime('%Y-%m-%d')
                ))
                new_count += cursor.rowcount
            except:
                pass
        
        if new_count > 0:
            sqlite.commit()
            total = cursor.execute("SELECT COUNT(*) FROM vital_signs").fetchone()[0]
            print(f"[{datetime.now().strftime('%H:%M:%S')}] +{new_count} nouvelles données | Total: {total}")
        
        last_check = datetime.now()
        time.sleep(10)  # Attendre 10 secondes

except KeyboardInterrupt:
    print("\n🛑 Arrêt demandé...")

finally:
    sqlite.close()
    mongo.close()
    print("✅ Connexions fermées")