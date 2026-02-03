# 🤖 AI Pathology Classifier - Guide de Démarrage

## 📋 Vue d'ensemble

Le système de classification automatique de pathologies analyse en temps réel les signes vitaux des patients et détecte automatiquement :

- **Normal** ✅ - Tous les signes vitaux dans les normes
- **Cardiac Alert** ❤️ - Bradycardie/Tachycardie (HR < 50 ou > 120)
- **Respiratory** 🫁 - Hypoxie (SpO2 < 92%)
- **Fever** 🌡️ - Fièvre (Temp > 38°C)
- **Sepsis Risk** ⚠️ - Combinaison critique (Fièvre + Tachycardie + Hypoxie)
- **Hypotension** 📉 - Suspicion tension basse (HR < 45)

---

## 🚀 Installation & Lancement

### Prérequis

```bash
# Vérifier que MongoDB est actif
sudo systemctl status mongod

# Vérifier que Flask app tourne
# Si non, lancer dans un terminal :
cd "/home/hadoop/Desktop/Big Data/scripts"
python3 app.py
```

### Lancer le Classifier ML

**Terminal 1 - Flask Backend** (si pas déjà lancé) :
```bash
cd "/home/hadoop/Desktop/Big Data/scripts"
python3 app.py
# Devrait afficher : 🚀 FLASK WEB APP - http://localhost:5000
```

**Terminal 2 - ML Classifier** :
```bash
cd "/home/hadoop/Desktop/Big Data/scripts"
python3 ml_pathology_classifier.py
```

**Sortie attendue :**
```
✅ PathologyClassifier initialisé
🚀 Démarrage classification continue (intervalle: 30s)
--- Itération #1 ---
⚠️  Patient 1001: Cardiac Alert (HIGH) - Tachycardie: 125 bpm
✅ 5/5 patients classifiés
```

---

## 🌐 Interface Web

### Accéder au Dashboard

```
http://localhost:5000
```

### Nouvelles sections ajoutées :

#### 1. **AI-Detected Conditions** (Cartes statistiques)
- Compteurs par type de pathologie
- Cliquables pour filtrer le tableau ci-dessous

#### 2. **AI Diagnosis** (Colonne dans Current Vital Signs)
- Badge coloré par pathologie pour chaque patient
- Mis à jour toutes les 10 secondes

#### 3. **AI Pathology Insights** (Tableau détaillé)
- **Patient** : ID du patient
- **Condition** : Pathologie détectée
- **Alert Level** : LOW, MEDIUM, HIGH, CRITICAL
- **Confidence** : Score de confiance (0-100%)
- **Reasons** : Raisons médicales de la classification
- **Vitals** : HR, SpO2, Temp au moment de la détection
- **Timestamp** : Horodatage

**Fonctionnalités :**
- Filtre par type de pathologie
- Export CSV pour reporting
- Auto-refresh toutes les 10s

---

## 🔧 Configuration

### Modifier les seuils médicaux

Éditer `ml_pathology_classifier.py` :

```python
THRESHOLDS = {
    'hr_low': 50,          # Bradycardie
    'hr_high': 120,        # Tachycardie
    'hr_critical_low': 40,
    'hr_critical_high': 140,
    'spo2_low': 92,        # Hypoxie
    'spo2_critical': 88,
    'temp_fever': 38.0,    # Fièvre
    'temp_high_fever': 39.0,
    'sepsis_hr': 100,
    'sepsis_spo2': 94
}
```

### Modifier l'intervalle de classification

```python
# Ligne 283 dans ml_pathology_classifier.py
classifier.run_continuous(interval_seconds=30)  # Changer 30 à la valeur désirée
```

---

## 📊 API Endpoints

### 1. Classifications actuelles
```bash
curl http://localhost:5000/api/pathology/current
```

**Réponse :**
```json
{
  "status": "success",
  "count": 5,
  "data": [
    {
      "patient_id": "1001",
      "pathology": "Cardiac Alert",
      "alert_level": "HIGH",
      "confidence": 0.75,
      "reasons": ["Tachycardie: 125 bpm"],
      "vitals": {
        "heart_rate": 125,
        "spo2": 96,
        "temperature": 37.2
      },
      "timestamp": "2025-12-24T10:30:00"
    }
  ]
}
```

### 2. Historique patient
```bash
curl "http://localhost:5000/api/pathology/patient/1001?days=7"
```

### 3. Statistiques
```bash
curl http://localhost:5000/api/pathology/stats
```

**Réponse :**
```json
{
  "status": "success",
  "stats": {
    "total_patients": 5,
    "by_pathology": {
      "Normal": 3,
      "Cardiac Alert": 1,
      "Respiratory": 1
    },
    "by_alert_level": {
      "LOW": 3,
      "HIGH": 2
    }
  }
}
```

---

## 🧪 Tester le Système

### Option 1 : Utiliser le simulateur

```bash
# Terminal 3
cd "/home/hadoop/Desktop/Big Data/scripts"
python3 simulate_stream.py
```

Le simulateur génère des données avec variations aléatoires qui peuvent déclencher des alertes.

### Option 2 : Injecter données de test

```python
from pymongo import MongoClient
from datetime import datetime

client = MongoClient('mongodb://localhost:27017/')
db = client.hospital

# Patient avec tachycardie
db.sensor_data.insert_one({
    'patient_id': '9999',
    'heart_rate': 135,  # Anormal
    'spo2': 96,
    'temperature': 37.2,
    'device': 'test_device',
    'timestamp': datetime.now().isoformat()
})
```

Attendre 30s, puis vérifier le dashboard : Patient 9999 devrait apparaître en **Cardiac Alert**.

---

## 📈 Logs & Monitoring

### Voir les logs du classifier

```bash
# Dans le terminal où tourne ml_pathology_classifier.py
# Les logs s'affichent en temps réel :
[2025-12-24 10:30:15] INFO: --- Itération #1 ---
[2025-12-24 10:30:15] WARNING: ⚠️  Patient 1002: Respiratory (HIGH) - Hypoxie: SpO2 89%
[2025-12-24 10:30:15] INFO: ✅ 5/5 patients classifiés
```

### Vérifier MongoDB

```bash
mongosh
use hospital
db.pathology_classifications.find().limit(5).pretty()
```

---

## 🛠️ Troubleshooting

### Problème : "No pathology data available"

**Cause :** Le classifier n'a pas encore tourné ou MongoDB est vide.

**Solution :**
1. Vérifier que `ml_pathology_classifier.py` tourne
2. Vérifier qu'il y a des données dans `sensor_data` :
```bash
mongosh
use hospital
db.sensor_data.countDocuments()  # Devrait être > 0
```
3. Attendre 30s (un cycle de classification)

### Problème : "Erreur connexion MongoDB"

```bash
sudo systemctl start mongod
sudo systemctl enable mongod
```

### Problème : Classifications toujours "Normal"

**Cause :** Les données simulées sont dans les normes.

**Solution :** Modifier `simulate_stream.py` pour générer plus de valeurs anormales :

```python
# Ligne ~35
heart_rate = random.randint(40, 140)  # Plus de variation
spo2 = random.randint(85, 100)        # Inclut valeurs basses
temp = round(random.uniform(35.5, 39.5), 1)  # Inclut fièvre
```

---

## 🎯 Workflow Complet

```
[Kafka/Simulator] → [MongoDB sensor_data]
                           ↓
              [ML Classifier toutes les 30s]
                           ↓
         [MongoDB pathology_classifications]
                           ↓
                    [Flask API]
                           ↓
                  [Dashboard UI 10s refresh]
```

---

## 📝 Export de Rapports

### Export depuis l'UI

1. Aller sur http://localhost:5000
2. Section **AI Pathology Insights**
3. Cliquer **Export** → CSV téléchargé

### Export via script

```python
from pymongo import MongoClient
import csv

client = MongoClient('mongodb://localhost:27017/')
db = client.hospital

with open('pathology_report.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Patient', 'Pathology', 'Alert', 'Confidence', 'Timestamp'])
    
    for doc in db.pathology_classifications.find().sort('timestamp', -1).limit(100):
        writer.writerow([
            doc['patient_id'],
            doc['pathology'],
            doc['alert_level'],
            f"{doc['confidence']*100:.0f}%",
            doc['timestamp']
        ])
```

---

## 🔄 Arrêter le Système

```bash
# Arrêter le classifier
Ctrl+C dans le terminal du classifier

# Arrêter Flask (si besoin)
Ctrl+C dans le terminal Flask

# MongoDB reste actif (normal)
```

---

## 🎓 Prochaines Améliorations

- [ ] **Modèle ML entraîné** : Remplacer règles par XGBoost/RandomForest
- [ ] **Alertes email/SMS** : Notification automatique pour pathologies critiques
- [ ] **Historique de prédictions** : Graphiques d'évolution des classifications
- [ ] **Intégration Spark Streaming** : Classification en temps réel dans le pipeline
- [ ] **Multi-tenant** : Support de plusieurs hôpitaux

---

## 📞 Support

En cas de problème :
1. Vérifier les logs dans les terminaux
2. Vérifier MongoDB : `sudo systemctl status mongod`
3. Vérifier les collections : `mongosh` → `use hospital` → `show collections`

**Bon monitoring ! 🏥💚**
