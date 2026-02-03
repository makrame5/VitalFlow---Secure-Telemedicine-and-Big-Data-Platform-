#!/usr/bin/env python3
"""
Flask Web App - Hospital Vital Signs Monitoring
Connexion directe à MongoDB (pas de SQLite)
Interface web interactive avec graphiques temps réel
"""

from flask import Flask, render_template, jsonify, request
from pymongo import MongoClient
from datetime import datetime, timedelta
import json
import sqlite3
from bson import ObjectId
import os

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Configuration MongoDB
MONGO_URI = 'mongodb://localhost:27017/'
DB_NAME = 'hospital'
MONGO_HISTORY_COLLECTION = 'sensor_data_history'

# Configuration SQLite pour ML (optionnel)
DB_SQLITE = os.environ.get('HOSPITAL_SQLITE_PATH', '/home/hadoop/Desktop/Big Data/hospital_data.db')

# Connexion MongoDB
try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    mongo_db = mongo_client[DB_NAME]
    print("✓ Connexion MongoDB OK")
except Exception as e:
    print(f"✗ Erreur MongoDB: {e}")

def get_sqlite_connection():
    """Connexion SQLite pour données ML"""
    return sqlite3.connect(DB_SQLITE)

@app.route('/')
def index():
    """Page d'accueil"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard principal"""
    return render_template('dashboard.html')

@app.route('/analytics')
def analytics():
    """Page analytics ML"""
    return render_template('analytics.html')

# ============= API VITAL SIGNS =============

@app.route('/api/vital-signs/current', methods=['GET'])
def get_vital_signs_current():
    """Récupérer les vitaux actuels des patients"""
    try:
        collection = mongo_db.sensor_data
        
        # Dernières données par patient
        pipeline = [
            {'$sort': {'timestamp': -1}},
            {'$group': {
                '_id': '$patient_id',
                'timestamp': {'$first': '$timestamp'},
                'heart_rate': {'$first': '$heart_rate'},
                'spo2': {'$first': '$spo2'},
                'temperature': {'$first': '$temperature'},
                'device': {'$first': '$device'}
            }},
            {'$sort': {'_id': 1}},
            {'$limit': 50}
        ]
        
        data = list(collection.aggregate(pipeline))
        
        # Convertir ObjectId en string
        for item in data:
            item['_id'] = str(item['_id'])
        
        return jsonify({
            'status': 'success',
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/vital-signs/patient/<patient_id>', methods=['GET'])
def get_vital_signs_patient(patient_id):
    """Récupérer historique vitaux d'un patient"""
    try:
        hours = request.args.get('hours', 24, type=int)
        collection = mongo_db.sensor_data
        
        start_time = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        query = {
            'patient_id': int(patient_id),
            'timestamp': {'$gte': start_time}
        }
        
        data = list(collection.find(query).sort('timestamp', 1).limit(10000))
        
        for item in data:
            item['_id'] = str(item['_id'])
        
        # Calculer stats
        heart_rates = [d.get('heart_rate') for d in data if d.get('heart_rate')]
        spo2s = [d.get('spo2') for d in data if d.get('spo2')]
        temps = [d.get('temperature') for d in data if d.get('temperature')]
        
        stats = {
            'heart_rate': {
                'min': min(heart_rates) if heart_rates else 0,
                'max': max(heart_rates) if heart_rates else 0,
                'avg': sum(heart_rates) / len(heart_rates) if heart_rates else 0
            },
            'spo2': {
                'min': min(spo2s) if spo2s else 0,
                'max': max(spo2s) if spo2s else 0,
                'avg': sum(spo2s) / len(spo2s) if spo2s else 0
            },
            'temperature': {
                'min': min(temps) if temps else 0,
                'max': max(temps) if temps else 0,
                'avg': sum(temps) / len(temps) if temps else 0
            }
        }
        
        return jsonify({
            'status': 'success',
            'patient_id': patient_id,
            'hours': hours,
            'count': len(data),
            'stats': stats,
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/vital-signs/history', methods=['GET'])
def get_vital_signs_history():
    """Historique étendu d'un patient (Mongo historique + temps réel).

    Cette API est pensée pour lire dans une collection Mongo chargée
    depuis Hadoop (sensor_data_history). Si cette collection est vide,
    on se rabat sur sensor_data pour garder un comportement utile.
    """
    try:
        patient_id = request.args.get('patient_id', type=int)
        if patient_id is None:
            return jsonify({'status': 'error', 'message': 'patient_id param is required'}), 400

        days = request.args.get('days', 7, type=int)

        # Collections
        history_coll = mongo_db[MONGO_HISTORY_COLLECTION]
        realtime_coll = mongo_db.sensor_data

        # Fenêtre temporelle
        start_time = (datetime.utcnow() - timedelta(days=days)).isoformat()

        # 1) Historique (Hadoop -> Mongo)
        history_query = {
            'patient_id': patient_id,
            'timestamp': {'$gte': start_time}
        }
        history_docs = list(history_coll.find(history_query).sort('timestamp', 1))

        # Si aucune donnée historique n'est disponible, on utilise la collection temps réel
        if not history_docs:
            history_docs = list(realtime_coll.find(history_query).sort('timestamp', 1))

        # 2) Préparer réponse
        data = []
        for doc in history_docs:
            data.append({
                'timestamp': doc.get('timestamp'),
                'heart_rate': doc.get('heart_rate'),
                'spo2': doc.get('spo2'),
                'temperature': doc.get('temperature'),
                'device': doc.get('device', 'Unknown')
            })

        return jsonify({
            'status': 'success',
            'patient_id': patient_id,
            'days': days,
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/vital-signs/aggregated', methods=['GET'])
def get_vital_signs_aggregated():
    """Récupérer données agrégées (tendance globale)"""
    try:
        minutes = request.args.get('minutes', type=int)
        if minutes is None:
            hours = request.args.get('hours', 0.5, type=float)
            minutes = max(1, int(hours * 60))
        else:
            hours = minutes / 60.0

        collection = mongo_db.sensor_data

        # Filtrer avec un timestamp ISO (champ string) et agréger par minute
        start_iso = (datetime.utcnow() - timedelta(minutes=minutes)).isoformat()

        pipeline = [
            {'$match': {'timestamp': {'$gte': start_iso}}},
            {'$project': {
                'bucket': {'$substrBytes': ['$timestamp', 0, 16]},  # YYYY-MM-DDTHH:MM
                'heart_rate': 1,
                'spo2': 1,
                'temperature': 1
            }},
            {'$group': {
                '_id': '$bucket',
                'avg_hr': {'$avg': '$heart_rate'},
                'avg_spo2': {'$avg': '$spo2'},
                'avg_temp': {'$avg': '$temperature'},
                'count': {'$sum': 1}
            }},
            {'$sort': {'_id': 1}}
        ]
        
        data = list(collection.aggregate(pipeline))
        
        return jsonify({
            'status': 'success',
            'hours': hours,
            'minutes': minutes,
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ============= API ANOMALIES & ML =============

@app.route('/api/anomalies', methods=['GET'])
def get_anomalies():
    """Récupérer les anomalies détectées"""
    try:
        hours = request.args.get('hours', 6, type=int)
        limit = request.args.get('limit', 100, type=int)
        
        cursor = get_sqlite_connection().cursor()
        query = '''
        SELECT id, patient_id, metric, value, anomaly_score, timestamp 
        FROM anomalies 
        WHERE timestamp >= datetime('now', '-{} hours')
        ORDER BY timestamp DESC 
        LIMIT {}
        '''.format(hours, limit)
        
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        return jsonify({
            'status': 'success',
            'hours': hours,
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/risk-scores', methods=['GET'])
def get_risk_scores():
    """Récupérer les scores de risque"""
    try:
        cursor = get_sqlite_connection().cursor()
        query = '''
        SELECT patient_id, risk_score, risk_level, alert_count, timestamp 
        FROM patient_risk_score 
        ORDER BY risk_score DESC 
        LIMIT 50
        '''
        
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        return jsonify({
            'status': 'success',
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/forecasts', methods=['GET'])
def get_forecasts():
    """Récupérer les prédictions"""
    try:
        limit = request.args.get('limit', 100, type=int)
        
        cursor = get_sqlite_connection().cursor()
        query = '''
        SELECT patient_id, metric, forecast_value, forecast_time, confidence 
        FROM forecasts 
        ORDER BY created_at DESC 
        LIMIT {}
        '''.format(limit)
        
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        return jsonify({
            'status': 'success',
            'count': len(data),
            'data': data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ============= API STATS =============

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Récupérer statistiques globales"""
    try:
        collection = mongo_db.sensor_data
        
        # Nombre de patients
        patients_count = collection.distinct('patient_id')
        
        # Nombre d'enregistrements
        total_records = collection.count_documents({})
        
        # Stats anomalies / risque (optionnels, dégradent en 0 si tables absentes)
        anomalies = 0
        critical = 0
        high = 0

        try:
            conn = get_sqlite_connection()
            cursor = conn.cursor()

            anomalies = cursor.execute(
                "SELECT COUNT(*) FROM anomalies WHERE timestamp >= datetime('now', '-1 hour')"
            ).fetchone()[0]

            critical = cursor.execute(
                "SELECT COUNT(*) FROM patient_risk_score WHERE risk_level = 'CRITIQUE'"
            ).fetchone()[0]

            high = cursor.execute(
                "SELECT COUNT(*) FROM patient_risk_score WHERE risk_level = 'ÉLEVÉ'"
            ).fetchone()[0]
        except Exception:
            # ML non lancé ou tables absentes : on laisse les compteurs à 0
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
        
        return jsonify({
            'status': 'success',
            'stats': {
                'patients': len(patients_count),
                'total_records': total_records,
                'anomalies_1h': anomalies,
                'critical_risk': critical,
                'high_risk': high
            }
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ============================================================================
# PATHOLOGY CLASSIFICATION ENDPOINTS
# ============================================================================

@app.route('/api/pathology/current', methods=['GET'])
def get_current_pathologies():
    """Récupérer classifications actuelles pour tous patients"""
    try:
        collection = mongo_db.pathology_classifications
        
        # Dernière classification par patient (dernière heure)
        cutoff = datetime.now() - timedelta(hours=1)
        
        pipeline = [
            {'$match': {'timestamp': {'$gte': cutoff}}},
            {'$sort': {'timestamp': -1}},
            {'$group': {
                '_id': '$patient_id',
                'pathology': {'$first': '$pathology'},
                'alert_level': {'$first': '$alert_level'},
                'confidence': {'$first': '$confidence'},
                'reasons': {'$first': '$reasons'},
                'vitals': {'$first': '$vitals'},
                'timestamp': {'$first': '$timestamp'},
                'device': {'$first': '$device'}
            }},
            {'$sort': {'_id': 1}}
        ]
        
        data = list(collection.aggregate(pipeline))
        
        # Convertir ObjectId et dates
        for item in data:
            item['patient_id'] = item.pop('_id')
            if isinstance(item.get('timestamp'), datetime):
                item['timestamp'] = item['timestamp'].isoformat()
        
        return jsonify({
            'status': 'success',
            'count': len(data),
            'data': data
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/pathology/patient/<patient_id>', methods=['GET'])
def get_patient_pathology_history(patient_id):
    """Récupérer historique classifications pour un patient"""
    try:
        days = request.args.get('days', 7, type=int)
        collection = mongo_db.pathology_classifications
        
        cutoff = datetime.now() - timedelta(days=days)
        
        cursor = collection.find({
            'patient_id': patient_id,
            'timestamp': {'$gte': cutoff}
        }).sort('timestamp', -1).limit(100)
        
        data = []
        for doc in cursor:
            doc['_id'] = str(doc['_id'])
            if isinstance(doc.get('timestamp'), datetime):
                doc['timestamp'] = doc['timestamp'].isoformat()
            data.append(doc)
        
        return jsonify({
            'status': 'success',
            'patient_id': patient_id,
            'count': len(data),
            'data': data
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/pathology/stats', methods=['GET'])
def get_pathology_stats():
    """Statistiques des pathologies détectées (dernière heure)"""
    try:
        collection = mongo_db.pathology_classifications
        
        cutoff = datetime.now() - timedelta(hours=1)
        
        # Dernière classification par patient
        pipeline = [
            {'$match': {'timestamp': {'$gte': cutoff}}},
            {'$sort': {'timestamp': -1}},
            {'$group': {
                '_id': '$patient_id',
                'pathology': {'$first': '$pathology'},
                'alert_level': {'$first': '$alert_level'}
            }}
        ]
        
        results = list(collection.aggregate(pipeline))
        
        # Compter par type
        pathology_counts = {}
        alert_counts = {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0, 'CRITICAL': 0}
        
        for r in results:
            pathology = r['pathology']
            alert = r['alert_level']
            
            pathology_counts[pathology] = pathology_counts.get(pathology, 0) + 1
            alert_counts[alert] = alert_counts.get(alert, 0) + 1
        
        return jsonify({
            'status': 'success',
            'stats': {
                'total_patients': len(results),
                'by_pathology': pathology_counts,
                'by_alert_level': alert_counts
            }
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🚀 FLASK WEB APP - HOSPITAL VITAL SIGNS")
    print("=" * 70)
    print("Accès: http://localhost:5000")
    print("=" * 70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
