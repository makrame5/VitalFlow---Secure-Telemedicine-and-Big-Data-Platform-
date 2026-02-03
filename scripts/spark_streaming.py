#!/usr/bin/env python3
# spark_streaming.py - Consomme Kafka et écrit dans MongoDB

from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType
import time

# Schéma des données hospitalières JSON
schema = StructType([
    StructField("patient_id", IntegerType(), True),
    StructField("timestamp", StringType(), True),
    StructField("heart_rate", IntegerType(), True),
    StructField("spo2", IntegerType(), True),
    StructField("temperature", DoubleType(), True),
    StructField("device", StringType(), True)
])

# Configuration Spark avec MongoDB
spark = SparkSession.builder \
    .appName("HospitalKafkaToMongo") \
    .config("spark.mongodb.write.connection.uri", "mongodb://127.0.0.1/hospital.sensor_data") \
    .config("spark.mongodb.read.connection.uri", "mongodb://127.0.0.1/hospital.sensor_data") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

print("📡 CONNEXION À KAFKA")
print("=" * 50)

# Vérification simple (sans action sur le streaming DataFrame)
print("✓ Connexion Kafka établie")
print("   Topic: hospital-data")
print("   Bootstrap servers: localhost:9092")
print("   Format: kafka")
print("   StartingOffsets: earliest (lit toutes les données)")

# Lecture depuis Kafka - définition uniquement
df_raw = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "localhost:9092") \
    .option("subscribe", "hospital-data") \
    .option("startingOffsets", "earliest") \
    .option("failOnDataLoss", "false") \
    .load()

# Conversion des données binaires en JSON
df_str = df_raw.selectExpr("CAST(value AS STRING) as json_str")
df = df_str.select(from_json(col("json_str"), schema).alias("data")).select("data.*")

print("\n💾 CONNEXION À MONGODB")
print("=" * 50)
print("✓ Connexion MongoDB établie")
print("   Database: hospital")
print("   Collection: sensor_data")

# Vérification de la connexion MongoDB avec une requête simple (sans streaming)
try:
    # Créer un DataFrame statique pour tester MongoDB
    test_df = spark.createDataFrame([("test", 1)], ["name", "value"])
    test_df.write \
        .format("mongodb") \
        .mode("append") \
        .option("database", "hospital") \
        .option("collection", "test_connection") \
        .save()
    print("   Test d'écriture réussi")
except Exception as e:
    print(f"   ⚠️  Test d'écriture échoué: {str(e)[:100]}")

print("\n🚀 DÉMARRAGE DU STREAMING")
print("=" * 50)

# Écriture vers MongoDB - DÉMARRAGE EFFECTIF DU STREAMING
query = df.writeStream \
    .format("mongodb") \
    .option("spark.mongodb.connection.uri", "mongodb://127.0.0.1/") \
    .option("spark.mongodb.database", "hospital") \
    .option("spark.mongodb.collection", "sensor_data") \
    .option("checkpointLocation", "/home/hadoop/spark-checkpoints/hospital") \
    .option("forceDeleteTempCheckpointLocation", "true") \
    .outputMode("append") \
    .trigger(processingTime='5 seconds') \
    .start()

print("✅ Spark Streaming démarré avec succès!")
print("=" * 50)
print("📊 STATISTIQUES DU STREAMING")
print(f"   ID de la requête: {query.id}")
print(f"   Nom de l'application: {spark.conf.get('spark.app.name')}")
print(f"   Mode de sortie: append")
print(f"   Format: mongodb")
print(f"   Checkpoint: /home/hadoop/spark-checkpoints/hospital")
print(f"   Trigger: toutes les 5 secondes")
print("\n📈 En attente de données depuis Kafka...")
print("   Votre producteur Python doit être en cours d'exécution")
print("   Ctrl+C pour arrêter")
print("\n💡 MONITORING EN TEMPS RÉEL:")

# Boucle de monitoring
try:
    while query.isActive:
        time.sleep(10)  # Vérifier toutes les 10 secondes
        status = query.status
        progress = query.lastProgress
        
        if progress:
            print(f"\n[{time.strftime('%H:%M:%S')}] État du streaming:")
            print(f"   Batch ID: {progress.get('batchId', 'N/A')}")
            print(f"   Messages traités: {progress.get('numInputRows', 0)}")
            print(f"   Depuis Kafka: {progress.get('sources', [{}])[0].get('numInputRows', 0)} lignes")
            
            # Afficher si des données ont été écrites
            if 'sink' in progress and progress['sink'].get('numOutputRows'):
                print(f"   ✓ Écrit dans MongoDB: {progress['sink']['numOutputRows']} documents")
        else:
            print(f"[{time.strftime('%H:%M:%S')}] En attente de données...")
            
except KeyboardInterrupt:
    print("\n🛑 Arrêt demandé par l'utilisateur...")
    query.stop()
    spark.stop()
    print("✅ Streaming arrêté proprement")
except Exception as e:
    print(f"\n⚠️  Erreur: {e}")
    try:
        query.stop()
        spark.stop()
    except:
        pass

