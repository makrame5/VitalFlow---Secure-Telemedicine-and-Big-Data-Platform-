#!/usr/bin/env python3
"""
ML Module: Anomaly Detection + Forecasting pour Hospital Vital Signs
- Détecte anomalies en temps réel
- Prédicteur simple pour les 2 prochaines heures
- Stocke résultats dans SQLite
"""

import sqlite3
import pandas as pd
import numpy as np
import warnings
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
import json
import os
import time

warnings.filterwarnings('ignore')

# Configuration
DB_PATH = os.environ.get('HOSPITAL_SQLITE_PATH', '/home/hadoop/Desktop/Big Data/hospital_data.db')
BATCH_SIZE = 1000
CHECK_INTERVAL = 60  # Vérifier toutes les 60 secondes

print("=" * 70)
print("🤖 ML MODULE - ANOMALY DETECTION & FORECASTING")
print("=" * 70)

def init_ml_tables(cursor):
    """Créer tables pour résultats ML"""
    try:
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS anomalies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            metric TEXT,
            value REAL,
            anomaly_score REAL,
            is_anomaly INTEGER,
            timestamp DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS forecasts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            metric TEXT,
            forecast_value REAL,
            forecast_time DATETIME,
            confidence REAL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_risk_score (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            risk_score REAL,
            risk_level TEXT,
            alert_count INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        print("✓ Tables ML créées")
    except Exception as e:
        print(f"Erreur création tables: {e}")

def get_recent_data(cursor, patient_id=None, hours=2):
    """Récupérer données récentes pour analyse"""
    query = '''
    SELECT patient_id, timestamp, heart_rate, spo2, temperature 
    FROM vital_signs 
    WHERE timestamp >= datetime('now', '-{} hours')
    '''.format(hours)
    
    if patient_id:
        query += f' AND patient_id = {patient_id}'
    
    query += ' ORDER BY timestamp DESC'
    
    df = pd.read_sql_query(query, sqlite3.connect(DB_PATH))
    return df

def detect_anomalies(df):
    """Détécter anomalies avec Isolation Forest"""
    if len(df) < 10:
        return df
    
    try:
        # Préparer les features
        features = ['heart_rate', 'spo2', 'temperature']
        X = df[features].fillna(df[features].mean())
        
        # Normaliser
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Isolation Forest
        iso_forest = IsolationForest(contamination=0.05, random_state=42)
        anomaly_scores = iso_forest.fit_predict(X_scaled)
        anomaly_probs = iso_forest.score_samples(X_scaled)
        
        df['is_anomaly'] = (anomaly_scores == -1).astype(int)
        df['anomaly_score'] = 1 - (anomaly_probs - anomaly_probs.min()) / (anomaly_probs.max() - anomaly_probs.min())
        
        return df
    except Exception as e:
        print(f"Erreur anomaly detection: {e}")
        return df

def forecast_metric(df, metric, hours_ahead=2):
    """Prédire valeur future d'une métrique"""
    try:
        # Filtrer données valides
        df_clean = df[['timestamp', metric]].dropna()
        
        if len(df_clean) < 5:
            return None
        
        # Convertir timestamp en nombre
        df_clean['time_numeric'] = (pd.to_datetime(df_clean['timestamp']) - 
                                     pd.to_datetime(df_clean['timestamp'].min())).dt.total_seconds()
        
        X = df_clean[['time_numeric']].values
        y = df_clean[metric].values
        
        # Modèle simple
        model = LinearRegression()
        model.fit(X, y)
        
        # Prédire à T+2h
        last_time = X[-1][0]
        future_time = last_time + (hours_ahead * 3600)
        future_value = model.predict([[future_time]])[0]
        
        # Confiance basée sur R²
        confidence = model.score(X, y)
        
        return {
            'value': future_value,
            'confidence': max(0, min(1, confidence)),
            'timestamp': datetime.now() + timedelta(hours=hours_ahead)
        }
    except Exception as e:
        print(f"Erreur forecast {metric}: {e}")
        return None

def calculate_risk_score(cursor, patient_id):
    """Calculer score de risque du patient"""
    try:
        # Récupérer dernières données
        query = '''
        SELECT heart_rate, spo2, temperature 
        FROM vital_signs 
        WHERE patient_id = ? 
        ORDER BY timestamp DESC 
        LIMIT 10
        '''
        df = pd.read_sql_query(query, sqlite3.connect(DB_PATH), params=(patient_id,))
        
        if df.empty:
            return None
        
        # Récupérer alertes actives
        alert_query = '''
        SELECT COUNT(*) as count FROM alerts 
        WHERE patient_id = ? AND resolved = 0
        '''
        alerts_cursor = sqlite3.connect(DB_PATH).cursor()
        alert_count = alerts_cursor.execute(alert_query, (patient_id,)).fetchone()[0]
        
        # Score risque (0-100)
        score = 0
        risk_factors = 0
        
        # HR anormal
        hr_mean = df['heart_rate'].mean()
        if hr_mean > 120 or hr_mean < 50:
            score += 20
            risk_factors += 1
        
        # SpO2 bas
        spo2_mean = df['spo2'].mean()
        if spo2_mean < 94:
            score += 25
            risk_factors += 1
        
        # Température anormale
        temp_mean = df['temperature'].mean()
        if temp_mean > 38.5 or temp_mean < 36:
            score += 20
            risk_factors += 1
        
        # Alertes actives
        if alert_count > 0:
            score += min(20, alert_count * 5)
            risk_factors += 1
        
        # Déterminer niveau risque
        if score >= 60:
            risk_level = "CRITIQUE"
        elif score >= 40:
            risk_level = "ÉLEVÉ"
        elif score >= 20:
            risk_level = "MODÉRÉ"
        else:
            risk_level = "BAS"
        
        return {
            'score': min(100, score),
            'level': risk_level,
            'alert_count': alert_count,
            'factors': risk_factors
        }
    except Exception as e:
        print(f"Erreur risk score: {e}")
        return None

def save_anomalies(cursor, df):
    """Sauvegarder anomalies détectées"""
    if 'is_anomaly' not in df.columns:
        return 0
    
    anomaly_rows = df[df['is_anomaly'] == 1]
    count = 0
    
    for idx, row in anomaly_rows.iterrows():
        for metric in ['heart_rate', 'spo2', 'temperature']:
            if pd.notna(row[metric]):
                cursor.execute('''
                INSERT INTO anomalies 
                (patient_id, metric, value, anomaly_score, is_anomaly, timestamp)
                VALUES (?, ?, ?, ?, 1, ?)
                ''', (
                    int(row['patient_id']),
                    metric,
                    float(row[metric]),
                    float(row.get('anomaly_score', 0.5)),
                    row['timestamp']
                ))
                count += 1
    
    return count

def save_forecasts(cursor, patient_id, metric, forecast):
    """Sauvegarder prédictions"""
    if not forecast:
        return 0
    
    cursor.execute('''
    INSERT INTO forecasts 
    (patient_id, metric, forecast_value, forecast_time, confidence)
    VALUES (?, ?, ?, ?, ?)
    ''', (
        patient_id,
        metric,
        float(forecast['value']),
        forecast['timestamp'],
        float(forecast['confidence'])
    ))
    
    return 1

def main():
    """Boucle principale"""
    sqlite = sqlite3.connect(DB_PATH, check_same_thread=False)
    cursor = sqlite.cursor()
    
    init_ml_tables(cursor)
    sqlite.commit()
    
    print("\n" + "=" * 70)
    print("📊 ANALYSE EN COURS...")
    print("=" * 70)
    
    try:
        iteration = 0
        while True:
            iteration += 1
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Itération {iteration}")
            
            # 1. ANOMALY DETECTION
            print("  → Détection d'anomalies...")
            df = get_recent_data(cursor, hours=4)
            
            if not df.empty:
                df = detect_anomalies(df)
                anomaly_count = save_anomalies(cursor, df)
                
                if anomaly_count > 0:
                    print(f"    ⚠️  {anomaly_count} anomalies détectées")
            
            # 2. FORECASTING
            print("  → Prédictions (2h à l'avance)...")
            forecast_count = 0
            
            patient_ids = cursor.execute(
                "SELECT DISTINCT patient_id FROM vital_signs ORDER BY patient_id LIMIT 10"
            ).fetchall()
            
            for (pid,) in patient_ids:
                df_patient = get_recent_data(cursor, patient_id=pid, hours=2)
                
                if not df_patient.empty:
                    for metric in ['heart_rate', 'spo2', 'temperature']:
                        forecast = forecast_metric(df_patient, metric)
                        if forecast:
                            save_forecasts(cursor, pid, metric, forecast)
                            forecast_count += 1
            
            if forecast_count > 0:
                print(f"    📈 {forecast_count} prédictions générées")
            
            # 3. RISK SCORING
            print("  → Calcul des scores de risque...")
            risk_count = 0
            
            for (pid,) in patient_ids:
                risk = calculate_risk_score(cursor, pid)
                if risk:
                    cursor.execute('''
                    INSERT INTO patient_risk_score 
                    (patient_id, risk_score, risk_level, alert_count)
                    VALUES (?, ?, ?, ?)
                    ''', (pid, risk['score'], risk['level'], risk['alert_count']))
                    risk_count += 1
            
            if risk_count > 0:
                print(f"    ⚡ {risk_count} scores de risque calculés")
            
            sqlite.commit()
            
            # Stats
            anomaly_total = cursor.execute("SELECT COUNT(*) FROM anomalies").fetchone()[0]
            forecast_total = cursor.execute("SELECT COUNT(*) FROM forecasts").fetchone()[0]
            
            print(f"  📦 Total: {anomaly_total} anomalies, {forecast_total} prédictions")
            print(f"  ⏳ Prochain scan dans {CHECK_INTERVAL}s...")
            
            time.sleep(CHECK_INTERVAL)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Arrêt demandé...")
    
    finally:
        sqlite.close()
        print("✅ Module ML arrêté")

if __name__ == '__main__':
    main()
