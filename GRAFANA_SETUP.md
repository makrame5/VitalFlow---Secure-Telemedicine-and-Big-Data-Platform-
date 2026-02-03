# GUIDE DE CONFIGURATION GRAFANA

## 1. INSTALLATION DE GRAFANA
```bash
# Installer Grafana
sudo apt-get install grafana-server

# Démarrer Grafana
sudo systemctl start grafana-server

# Activer au démarrage
sudo systemctl enable grafana-server

# Accéder à Grafana : http://localhost:3000
# Login par défaut : admin / admin
```

---

## 2. AJOUTER UNE SOURCE DE DONNÉES

### Option A : TimescaleDB (Recommandé pour les séries temporelles)

**Étapes dans Grafana :**

1. **Connexion → Data Sources → Add data source**
2. **Sélectionner "PostgreSQL"**
3. **Remplir les paramètres :**
   ```
   Name:           TimescaleDB Hospital
   Host:           localhost:5432
   Database:       hospital_db
   User:           postgres
   Password:       [votre_password]
   SSL Mode:       disable
   ```
4. **Cliquer "Save & Test"** → Vous devez voir "Database Connection OK"

---

### Option B : MongoDB (Alternative)

**Étapes dans Grafana :**

1. **Connexion → Data Sources → Add data source**
2. **Sélectionner "MongoDB"**
3. **Remplir les paramètres :**
   ```
   Name:           MongoDB Hospital
   URL:            mongodb://localhost:27017
   Database:       hospital
   Authentication: Basic
   User:           [si configuré]
   Password:       [si configuré]
   ```
4. **Cliquer "Save & Test"**

---

## 3. CRÉER UN DASHBOARD POUR LES SIGNES VITAUX

### Étape 1 : Créer un nouveau Dashboard

1. **Menu → Dashboards → New Dashboard**
2. **Nommer le dashboard :** "Monitoring Hospitalier"
3. **Ajouter un panel** : Cliquer "Add Panel"

---

### Étape 2 : Ajouter les Panels

#### Panel 1 : Fréquence Cardiaque (Graph)

```sql
SELECT 
  time/1000 AS time,
  value,
  metric
FROM vital_signs_hr 
WHERE time >= $__from AND time <= $__to
ORDER BY time;
```

**Configuration du Panel :**
- **Data Source :** TimescaleDB Hospital
- **Query :** Coller la requête ci-dessus
- **Visualization :** Time series (graphique)
- **Title :** "Fréquence Cardiaque"
- **Unit :** bpm
- **Thresholds :** 
  - Normal : 60-100
  - Alerte : <60 ou >100

---

#### Panel 2 : SpO2 (Saturation en Oxygène)

```sql
SELECT 
  time/1000 AS time,
  value,
  metric
FROM vital_signs_spo2 
WHERE time >= $__from AND time <= $__to
ORDER BY time;
```

**Configuration du Panel :**
- **Data Source :** TimescaleDB Hospital
- **Title :** "SpO2 (%)"
- **Unit :** percent
- **Thresholds :**
  - Normal : 95-100%
  - Alerte : <95%

---

#### Panel 3 : Température

```sql
SELECT 
  time/1000 AS time,
  value,
  metric
FROM vital_signs_temperature 
WHERE time >= $__from AND time <= $__to
ORDER BY time;
```

**Configuration du Panel :**
- **Data Source :** TimescaleDB Hospital
- **Title :** "Température (°C)"
- **Unit :** Celsius
- **Thresholds :**
  - Normal : 36.5-37.5°C
  - Alerte : <36 ou >38.5°C

---

#### Panel 4 : Alertes Actives (Table)

```sql
SELECT 
  time/1000 AS time,
  patient_id,
  alert_level,
  alert_message
FROM alerts 
WHERE time >= $__from AND time <= $__to
  AND alert_level IN ('CRITIQUE', 'MODÉRÉE')
ORDER BY time DESC;
```

**Configuration du Panel :**
- **Data Source :** TimescaleDB Hospital
- **Visualization :** Table
- **Title :** "Alertes Actives"
- **Colonnes :** time, patient_id, alert_level, alert_message

---

## 4. CONFIGURER LES ALERTES GRAFANA

### Ajouter une Notification Channel

1. **Alerting → Notification Channels → New Channel**
2. **Type :** Email, Slack, PagerDuty, etc.
3. **Exemple Email :**
   ```
   Name:           Email Médecins
   Type:           Email
   Email address:  medecins@hopital.com
   ```

---

### Configurer une Règle d'Alerte sur un Panel

1. **Sélectionner un Panel (ex: FC)**
2. **Edit → Alert**
3. **Ajouter une condition :**
   ```
   If (avg() of query_A) > 130) for last 1 minute
   → Send to: Email Médecins
   ```

4. **Exemple complet :**
   - **Name :** FC Élevée
   - **Condition :** If (avg(heart_rate)) > 130
   - **Duration :** 1 minute
   - **Notification :** Email Médecins
   - **Message :** "⚠️ Fréquence cardiaque élevée détectée (> 130 bpm)"

---

## 5. STRUCTURER LE DASHBOARD

### Recommandation de Layout

```
┌─────────────────────────────────────────────────┐
│  MONITORING HOSPITALIER - TABLEAU DE BORD       │
├──────────────────┬──────────────────┬───────────┤
│   Fréquence      │    SpO2          │Température│
│   Cardiaque      │   (%)            │  (°C)     │
│   [Graph]        │   [Graph]        │ [Graph]   │
├──────────────────────────────────────────────────┤
│              ALERTES ACTIVES                     │
│              [Table]                             │
├──────────────────────────────────────────────────┤
│  Statistiques par Patient (dernières 24h)       │
│              [Table]                             │
└──────────────────────────────────────────────────┘
```

---

## 6. VARIABLES DE FILTRAGE (Optional)

### Ajouter une variable pour filtrer par Patient

1. **Dashboard Settings → Variables → Add Variable**
2. **Configuration :**
   ```
   Name:           patient_id
   Type:           Query
   Data Source:    TimescaleDB Hospital
   Query:          SELECT DISTINCT patient_id FROM patient_vitals
   Refresh:        On Dashboard Load
   ```

3. **Utiliser dans les requêtes :**
   ```sql
   SELECT time/1000 AS time, value
   FROM vital_signs_hr 
   WHERE time >= $__from AND time <= $__to
   AND patient_id = $patient_id
   ORDER BY time;
   ```

---

## 7. IMPORTER LE DASHBOARD DEPUIS JSON

### Créer un fichier de configuration (dashboard.json)

```json
{
  "dashboard": {
    "title": "Monitoring Hospitalier",
    "panels": [
      {
        "title": "Fréquence Cardiaque",
        "targets": [
          {
            "rawSql": "SELECT time/1000 AS time, value FROM vital_signs_hr WHERE time >= $__from AND time <= $__to ORDER BY time;",
            "refId": "A"
          }
        ],
        "type": "timeseries"
      }
    ],
    "refresh": "30s",
    "time": {
      "from": "now-24h",
      "to": "now"
    }
  }
}
```

**Importer :**
1. **Dashboards → Import**
2. **Coller le JSON ou charger le fichier**
3. **Sélectionner la Data Source**
4. **Importer**

---

## 8. CONFIGURATION RECOMMANDÉE POUR LE TEMPS RÉEL

### Settings du Dashboard

1. **Dashboard Settings → General**
   - **Refresh rate :** 5 secondes (temps réel)
   - **Time range :** Last 1 hour
   - **Auto-refresh :** ON

2. **Panel Settings**
   - **Repeat options :** By patient_id (si variable)
   - **Data source options :** Scoped to panels

---

## 9. SÉCURITÉ ET ACCÈS

### Créer des Utilisateurs pour les Médecins

1. **Administration → Users → Invite User**
2. **Configuration :**
   ```
   Email:       docteur@hopital.com
   Role:        Viewer (lecture seule)
   ```

3. **Configurer les permissions par dashboard :**
   - **Dashboard → Share → Add Permission**
   - **Type :** User/Team
   - **Permission :** View

---

## 10. TROUBLESHOOTING

### Erreur : "No data" dans les panels

```
✓ Vérifier que la data source est correcte
✓ Tester la connexion (Save & Test)
✓ Vérifier que les tables existent dans la DB
✓ Vérifier le format des données (timestamps en ms)
```

### Alertes non envoyées

```
✓ Vérifier que le Notification Channel est configuré
✓ Tester l'alerte : Alert Tab → Test Rule
✓ Vérifier les logs : Alerting → Alert Rules
```

---

## 11. EXEMPLE COMPLET DE SETUP

```bash
# 1. Installer TimescaleDB
sudo apt-get install postgresql postgresql-contrib
sudo apt-get install timescaledb-postgresql-12

# 2. Créer la base de données
psql -U postgres
CREATE DATABASE hospital_db;
CREATE EXTENSION IF NOT EXISTS timescaledb;

# 3. Créer les tables
CREATE TABLE vital_signs_hr (
  time BIGINT NOT NULL,
  patient_id INT,
  value FLOAT,
  metric TEXT,
  PRIMARY KEY (time, patient_id)
);

SELECT create_hypertable('vital_signs_hr', 'time', if_not_exists => TRUE);

# 4. Installer Grafana
sudo apt-get install grafana-server

# 5. Démarrer les services
sudo systemctl start postgresql
sudo systemctl start grafana-server

# 6. Accéder à Grafana
# http://localhost:3000
# admin / admin
```

---

**✅ Vous êtes prêt !** Le dashboard est maintenant configuré et prêt à afficher les données en temps réel.
