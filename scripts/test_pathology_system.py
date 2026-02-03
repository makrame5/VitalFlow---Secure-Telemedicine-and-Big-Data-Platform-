#!/usr/bin/env python3
"""
Test rapide du système de classification
"""

from pymongo import MongoClient
from datetime import datetime
import sys

def test_pathology_system():
    print("🧪 Test du système de classification de pathologies\n")
    print("=" * 60)
    
    # Connexion MongoDB
    try:
        client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=3000)
        db = client.hospital
        client.server_info()
        print("✅ Connexion MongoDB OK")
    except Exception as e:
        print(f"❌ Erreur MongoDB: {e}")
        return False
    
    # Vérifier collections
    collections = db.list_collection_names()
    print(f"📦 Collections disponibles: {collections}")
    
    # Vérifier données sensor
    sensor_count = db.sensor_data.count_documents({})
    print(f"📊 Données sensor_data: {sensor_count} documents")
    
    if sensor_count == 0:
        print("\n⚠️  ATTENTION: Aucune donnée dans sensor_data!")
        print("   → Lancez simulate_stream.py pour générer des données")
        print("   → Ou attendez que Kafka/Spark injecte des données")
        return False
    
    # Afficher exemples de données
    print("\n📋 Exemple de données patients:")
    for doc in db.sensor_data.find().limit(3):
        print(f"   Patient {doc.get('patient_id')}: HR={doc.get('heart_rate')}, "
              f"SpO2={doc.get('spo2')}%, Temp={doc.get('temperature')}°C")
    
    # Vérifier classifications
    class_count = db.pathology_classifications.count_documents({})
    print(f"\n🤖 Classifications ML: {class_count} documents")
    
    if class_count == 0:
        print("   ℹ️  Aucune classification encore")
        print("   → Lancez ml_pathology_classifier.py")
    else:
        print("\n🎯 Dernières classifications:")
        pipeline = [
            {'$sort': {'timestamp': -1}},
            {'$limit': 5}
        ]
        for doc in db.pathology_classifications.aggregate(pipeline):
            print(f"   Patient {doc.get('patient_id')}: {doc.get('pathology')} "
                  f"({doc.get('alert_level')}) - Confiance: {int(doc.get('confidence', 0)*100)}%")
    
    # Tester endpoints Flask (optionnel)
    print("\n🌐 Test endpoints Flask:")
    try:
        import requests
        response = requests.get('http://localhost:5000/api/pathology/stats', timeout=2)
        if response.status_code == 200:
            stats = response.json()
            if stats.get('status') == 'success':
                print("   ✅ API Flask répond correctement")
                print(f"   📊 Stats: {stats.get('stats')}")
            else:
                print("   ⚠️  API répond mais avec erreur")
        else:
            print(f"   ❌ API erreur {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("   ⚠️  Flask app non accessible (pas lancé?)")
        print("   → Lancez: python3 app.py")
    except ImportError:
        print("   ℹ️  Module requests non disponible (test API skippé)")
    
    print("\n" + "=" * 60)
    print("✨ Test terminé!\n")
    
    # Recommandations
    if sensor_count > 0 and class_count == 0:
        print("📌 PROCHAINE ÉTAPE:")
        print("   python3 ml_pathology_classifier.py")
        print("   (Attendre 30s puis vérifier http://localhost:5000)")
    elif class_count > 0:
        print("🎉 SYSTÈME OPÉRATIONNEL!")
        print("   → Dashboard: http://localhost:5000")
        print("   → Voir section 'AI-Detected Conditions'")
    
    return True

if __name__ == '__main__':
    success = test_pathology_system()
    sys.exit(0 if success else 1)
