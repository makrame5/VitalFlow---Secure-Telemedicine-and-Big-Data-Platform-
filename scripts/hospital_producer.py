#!/usr/bin/env python3
"""
SIMULATEUR DE DONNÉES HOSPITALIÈRES
Auteur : HI
Date : [Date]
Description : Simule des capteurs médicaux (coeur, SpO2, température)
              et envoie les données vers Kafka
"""

import json          # Pour formater les données en JSON
import time          # Pour attendre entre les mesures
import random        # Pour générer des valeurs aléatoires (simulation)
from datetime import datetime  # Pour les horodatages précis
from kafka import KafkaProducer  # Pour envoyer à Kafka
# Configuration du producteur Kafka
producer = KafkaProducer(
    bootstrap_servers='localhost:9092',  # Adresse de Kafka
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),  # Convertit en JSON
    key_serializer=lambda k: str(k).encode('utf-8')  # Sérialise la clé
)
# Liste de patients simulés (dans un vrai hôpital)
patients = [
    {"id": 1001, "name": "Jean Dupont", "age": 65, "condition": "Post-opératoire"},
    {"id": 1002, "name": "Marie Curie", "age": 42, "condition": "Pneumonie"},
    {"id": 1003, "name": "Paul Martin", "age": 78, "condition": "Insuffisance cardiaque"},
    {"id": 1004, "name": "Sophie Bernard", "age": 35, "condition": "COVID-19"},
    {"id": 1005, "name": "Luc Tremblay", "age": 52, "condition": "Diabète"}
]

# Services hospitaliers
wards = ["Réanimation", "Urgences", "Cardiologie", "Pneumologie"]

def generate_vital_signs(patient_id, condition):
    """
    Génère des signes vitaux réalistes selon l'état du patient
    """
    base_data = {
        "patient_id": patient_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",  # Format ISO standard
        "device": f"IoMT_{random.choice(wards)}",
        "ward": random.choice(wards)
    }
    
    # Valeurs normales de base
    heart_rate = random.randint(60, 100)
    spo2 = random.randint(95, 100)
    temperature = round(random.uniform(36.5, 37.5), 1)
    
    # Ajuster selon la condition du patient
    if condition == "Post-opératoire":
        heart_rate = random.randint(70, 110)  # Un peu élevé après opération
        temperature = round(random.uniform(36.8, 38.2), 1)  # Fièvre possible
    
    elif condition == "Pneumonie":
        spo2 = random.randint(88, 95)  # Oxygénation réduite
        heart_rate = random.randint(80, 115)
    
    elif condition == "Insuffisance cardiaque":
        heart_rate = random.randint(90, 130)  # Tachycardie fréquente
        spo2 = random.randint(90, 97)
    
    elif condition == "COVID-19":
        spo2 = random.randint(85, 95)  # Hypoxie caractéristique
        temperature = round(random.uniform(37.5, 39.0), 1)
    
    # Ajouter les signes vitaux
    base_data.update({
        "heart_rate": heart_rate,
        "spo2": spo2,
        "temperature": temperature,
        "condition": condition
    })
    
    return base_data

def main():
    """
    Fonction principale - Simule le monitoring continu
    """
    print("=" * 60)
    print("SIMULATEUR DE MONITORING HOSPITALIER")
    print("=" * 60)
    print("Pathologies simulées :")
    print("- Post-opératoire : FC légèrement élevée")
    print("- Pneumonie : SpO2 réduit")
    print("- Insuffisance cardiaque : Tachycardie")
    print("- COVID-19 : Hypoxie + Fièvre")
    print("=" * 60)
    print("\nEnvoi des données vers Kafka (localhost:9092)")
    print("Topic: hospital-data")
    print("Format: JSON avec horodatage ISO")
    print("\nAppuyez sur Ctrl+C pour arrêter")
    print("=" * 60)
    
    message_count = 0
    
    try:
        while True:
            # Sélectionner un patient aléatoire
            patient = random.choice(patients)
            
            # Générer ses signes vitaux
            vital_signs = generate_vital_signs(patient["id"], patient["condition"])
            
            # 10% de chance d'événement critique (pour démo)
            if random.random() < 0.1:
                vital_signs["heart_rate"] = random.randint(130, 160)  # Tachycardie sévère
                vital_signs["spo2"] = random.randint(80, 89)  # Hypoxie sévère
                vital_signs["alert"] = "CRITIQUE"
                print(f"⚠️  [ALERTE] Patient {patient['id']} - {patient['name']}")
                print(f"   FC: {vital_signs['heart_rate']} bpm | SpO2: {vital_signs['spo2']}%")
            
            # Envoyer à Kafka avec une clé basée sur l'ID du patient
            key = f"patient_{patient['id']}"
            producer.send('hospital-data', key=key, value=vital_signs)
            
            # Afficher dans le terminal (pour la démo)
            message_count += 1
            time_str = datetime.now().strftime("%H:%M:%S")
            print(f"[{time_str}] Message #{message_count:03d}")
            print(f"   Patient: {patient['id']} ({patient['name']}, {patient['age']} ans)")
            print(f"   Diagnostic: {patient['condition']}")
            print(f"   Service: {vital_signs['ward']}")
            print(f"   Signes: FC={vital_signs['heart_rate']}bpm, "
                  f"SpO2={vital_signs['spo2']}%, "
                  f"Temp={vital_signs['temperature']}°C")
            print(f"   Device: {vital_signs['device']}")
            print(f"   Clé Kafka: {key}")
            
            if 'alert' in vital_signs:
                print("   ⚠️  ÉVÉNEMENT CRITIQUE DÉTECTÉ")
            
            print("-" * 40)
            
            # Attendre 3 secondes entre les mesures
            # En réel : 1 seconde, mais ici pour voir mieux
            time.sleep(3)
            
    except KeyboardInterrupt:
        print("\n" + "=" * 60)
        print("ARRÊT DU SIMULATEUR")
        print(f"Total de messages envoyés : {message_count}")
        print("Données disponibles dans Kafka topic: hospital-data")
        print("=" * 60)
        try:
            producer.flush()  # Envoyer les messages en attente
            producer.close(timeout=2)  # Fermer avec timeout de 2 secondes
            print("✓ Producteur fermé proprement")
        except Exception as e:
            print(f"⚠️  Fermeture forcée du producteur: {e}")
        finally:
            print("Fin du programme")

# Point d'entrée du programme
if __name__ == "__main__":
    main()