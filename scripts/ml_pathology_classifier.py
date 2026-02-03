#!/usr/bin/env python3
"""
ML Pathology Classifier
Classifie automatiquement les pathologies basées sur les signes vitaux
"""

import os
import time
import logging
from datetime import datetime, timedelta
from pymongo import MongoClient
import numpy as np
from collections import defaultdict

# Configuration
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
MONGO_DB = 'hospital'
COLLECTION_DATA = 'sensor_data'
COLLECTION_CLASSIFICATIONS = 'pathology_classifications'

# Seuils médicaux
THRESHOLDS = {
    'hr_low': 50,
    'hr_high': 120,
    'hr_critical_low': 40,
    'hr_critical_high': 140,
    'spo2_low': 92,
    'spo2_critical': 88,
    'temp_fever': 38.0,
    'temp_high_fever': 39.0,
    'sepsis_hr': 100,
    'sepsis_spo2': 94
}

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class PathologyClassifier:
    def __init__(self):
        self.client = MongoClient(MONGO_URI)
        self.db = self.client[MONGO_DB]
        self.data_collection = self.db[COLLECTION_DATA]
        self.classifications_collection = self.db[COLLECTION_CLASSIFICATIONS]
        
        # Créer index pour performances
        self.classifications_collection.create_index([
            ('patient_id', 1),
            ('timestamp', -1)
        ])
        logger.info("✅ PathologyClassifier initialisé")

    def get_patient_features(self, patient_id, lookback_minutes=60):
        """Calcule les features pour un patient sur les dernières N minutes"""
        try:
            cutoff_time = datetime.now() - timedelta(minutes=lookback_minutes)
            
            # Récupérer données récentes
            cursor = self.data_collection.find({
                'patient_id': patient_id,
                'timestamp': {'$gte': cutoff_time.isoformat()}
            }).sort('timestamp', -1).limit(100)
            
            records = list(cursor)
            if not records:
                return None
            
            # Extraire valeurs
            hrs = [r['heart_rate'] for r in records if r.get('heart_rate')]
            spo2s = [r['spo2'] for r in records if r.get('spo2')]
            temps = [r['temperature'] for r in records if r.get('temperature')]
            
            if not (hrs and spo2s and temps):
                return None
            
            # Calculer features
            features = {
                'patient_id': patient_id,
                'timestamp': datetime.now(),
                # Valeurs actuelles (dernière mesure)
                'hr_current': records[0].get('heart_rate'),
                'spo2_current': records[0].get('spo2'),
                'temp_current': records[0].get('temperature'),
                'device': records[0].get('device', 'unknown'),
                # Statistiques
                'hr_mean': np.mean(hrs),
                'hr_std': np.std(hrs),
                'hr_min': np.min(hrs),
                'hr_max': np.max(hrs),
                'spo2_mean': np.mean(spo2s),
                'spo2_std': np.std(spo2s),
                'spo2_min': np.min(spo2s),
                'temp_mean': np.mean(temps),
                'temp_std': np.std(temps),
                'temp_max': np.max(temps),
                # Tendances (si assez de données)
                'hr_trend': self._calculate_trend(hrs) if len(hrs) > 5 else 0,
                'spo2_trend': self._calculate_trend(spo2s) if len(spo2s) > 5 else 0,
                'temp_trend': self._calculate_trend(temps) if len(temps) > 5 else 0,
                'num_records': len(records)
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Erreur get_patient_features pour {patient_id}: {e}")
            return None

    def _calculate_trend(self, values):
        """Calcule tendance simple (-1: baisse, 0: stable, 1: hausse)"""
        if len(values) < 3:
            return 0
        recent = np.mean(values[:len(values)//3])
        older = np.mean(values[len(values)//3:])
        diff = recent - older
        if abs(diff) < 2:
            return 0
        return 1 if diff > 0 else -1

    def classify_pathology(self, features):
        """
        Règles médicales pour classifier la pathologie
        Priorité: Sepsis > Cardiac > Respiratory > Fever > Hypotension > Normal
        """
        if not features:
            return None
        
        hr = features['hr_current']
        spo2 = features['spo2_current']
        temp = features['temp_current']
        
        # Classification par priorité
        classification = {
            'patient_id': features['patient_id'],
            'timestamp': features['timestamp'],
            'pathology': 'Normal',
            'alert_level': 'LOW',
            'confidence': 0.0,
            'reasons': [],
            'vitals': {
                'heart_rate': hr,
                'spo2': spo2,
                'temperature': temp
            },
            'device': features['device']
        }
        
        reasons = []
        
        # 1. SEPSIS RISK (priorité maximale)
        if (temp and temp >= THRESHOLDS['temp_fever'] and 
            hr and hr > THRESHOLDS['sepsis_hr'] and 
            spo2 and spo2 < THRESHOLDS['sepsis_spo2']):
            classification['pathology'] = 'Sepsis Risk'
            classification['alert_level'] = 'CRITICAL'
            classification['confidence'] = 0.85
            reasons.append(f"Fièvre {temp:.1f}°C + Tachycardie {hr} + Hypoxie {spo2}%")
            
        # 2. CARDIAC ALERT
        elif hr and (hr < THRESHOLDS['hr_critical_low'] or hr > THRESHOLDS['hr_critical_high']):
            classification['pathology'] = 'Cardiac Alert'
            classification['alert_level'] = 'CRITICAL'
            classification['confidence'] = 0.90
            if hr < THRESHOLDS['hr_critical_low']:
                reasons.append(f"Bradycardie sévère: {hr} bpm")
            else:
                reasons.append(f"Tachycardie sévère: {hr} bpm")
                
        elif hr and (hr < THRESHOLDS['hr_low'] or hr > THRESHOLDS['hr_high']):
            classification['pathology'] = 'Cardiac Alert'
            classification['alert_level'] = 'HIGH'
            classification['confidence'] = 0.75
            if hr < THRESHOLDS['hr_low']:
                reasons.append(f"Bradycardie: {hr} bpm")
            else:
                reasons.append(f"Tachycardie: {hr} bpm")
        
        # 3. RESPIRATORY
        elif spo2 and spo2 < THRESHOLDS['spo2_critical']:
            classification['pathology'] = 'Respiratory'
            classification['alert_level'] = 'CRITICAL'
            classification['confidence'] = 0.88
            reasons.append(f"Hypoxie sévère: SpO2 {spo2}%")
            
        elif spo2 and spo2 < THRESHOLDS['spo2_low']:
            classification['pathology'] = 'Respiratory'
            classification['alert_level'] = 'HIGH'
            classification['confidence'] = 0.78
            reasons.append(f"Hypoxie: SpO2 {spo2}%")
        
        # 4. FEVER
        elif temp and temp >= THRESHOLDS['temp_high_fever']:
            classification['pathology'] = 'Fever'
            classification['alert_level'] = 'HIGH'
            classification['confidence'] = 0.82
            reasons.append(f"Hyperthermie: {temp:.1f}°C")
            
        elif temp and temp >= THRESHOLDS['temp_fever']:
            classification['pathology'] = 'Fever'
            classification['alert_level'] = 'MEDIUM'
            classification['confidence'] = 0.70
            reasons.append(f"Fièvre: {temp:.1f}°C")
        
        # 5. HYPOTENSION (simulé via HR très bas)
        elif hr and hr < 45:
            classification['pathology'] = 'Hypotension'
            classification['alert_level'] = 'HIGH'
            classification['confidence'] = 0.72
            reasons.append(f"Suspicion hypotension: HR {hr} bpm")
        
        # 6. NORMAL
        else:
            classification['alert_level'] = 'LOW'
            classification['confidence'] = 0.95
            reasons.append("Tous les signes vitaux normaux")
        
        classification['reasons'] = reasons
        
        # Ajouter stats supplémentaires
        classification['stats'] = {
            'hr_mean_1h': round(features['hr_mean'], 1),
            'spo2_mean_1h': round(features['spo2_mean'], 1),
            'temp_max_1h': round(features['temp_max'], 1),
            'hr_trend': features['hr_trend'],
            'records_analyzed': features['num_records']
        }
        
        return classification

    def classify_all_patients(self):
        """Classifie tous les patients actifs"""
        try:
            # Récupérer liste des patients actifs (dernières 30 min)
            cutoff = datetime.now() - timedelta(minutes=30)
            pipeline = [
                {'$match': {'timestamp': {'$gte': cutoff.isoformat()}}},
                {'$group': {'_id': '$patient_id'}},
                {'$sort': {'_id': 1}}
            ]
            
            patients = [p['_id'] for p in self.data_collection.aggregate(pipeline)]
            
            if not patients:
                logger.warning("Aucun patient actif trouvé")
                return 0
            
            classified_count = 0
            
            for patient_id in patients:
                # Calculer features
                features = self.get_patient_features(patient_id, lookback_minutes=60)
                if not features:
                    continue
                
                # Classifier
                classification = self.classify_pathology(features)
                if not classification:
                    continue
                
                # Sauvegarder dans MongoDB
                self.classifications_collection.insert_one(classification)
                
                classified_count += 1
                
                # Log si pathologie détectée
                if classification['pathology'] != 'Normal':
                    logger.warning(
                        f"⚠️  Patient {patient_id}: {classification['pathology']} "
                        f"({classification['alert_level']}) - {', '.join(classification['reasons'])}"
                    )
            
            logger.info(f"✅ {classified_count}/{len(patients)} patients classifiés")
            return classified_count
            
        except Exception as e:
            logger.error(f"Erreur classify_all_patients: {e}")
            return 0

    def cleanup_old_classifications(self, days=7):
        """Nettoyer les classifications anciennes"""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            result = self.classifications_collection.delete_many({
                'timestamp': {'$lt': cutoff}
            })
            if result.deleted_count > 0:
                logger.info(f"🗑️  {result.deleted_count} anciennes classifications supprimées")
        except Exception as e:
            logger.error(f"Erreur cleanup: {e}")

    def run_continuous(self, interval_seconds=30):
        """Exécution continue avec intervalle"""
        logger.info(f"🚀 Démarrage classification continue (intervalle: {interval_seconds}s)")
        
        iteration = 0
        while True:
            try:
                iteration += 1
                logger.info(f"--- Itération #{iteration} ---")
                
                # Classifier tous les patients
                count = self.classify_all_patients()
                
                # Cleanup périodique (toutes les 100 itérations)
                if iteration % 100 == 0:
                    self.cleanup_old_classifications(days=7)
                
                # Attendre
                time.sleep(interval_seconds)
                
            except KeyboardInterrupt:
                logger.info("⏹️  Arrêt demandé par l'utilisateur")
                break
            except Exception as e:
                logger.error(f"❌ Erreur dans la boucle principale: {e}")
                time.sleep(interval_seconds)
        
        self.client.close()
        logger.info("👋 PathologyClassifier arrêté")


def main():
    """Point d'entrée principal"""
    classifier = PathologyClassifier()
    
    # Mode continu
    classifier.run_continuous(interval_seconds=30)


if __name__ == '__main__':
    main()
