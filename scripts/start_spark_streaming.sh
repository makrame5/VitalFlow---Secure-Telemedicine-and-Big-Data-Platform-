#!/bin/bash
echo "================================================"
echo "   DÉMARRAGE SPARK STREAMING - HÔPITAL DIGITAL"
echo "================================================"
echo

# Vérifier que Kafka est démarré
echo "1. Vérification Kafka..."
jps | grep Kafka > /dev/null
if [ $? -eq 0 ]; then
    echo "   ✓ Kafka démarré"
else
    echo "   ✗ Kafka non démarré"
    echo "   Lancez: cd ~/kafka && bin/kafka-server-start.sh config/server.properties"
    exit 1
fi

# Vérifier que MongoDB est démarré
echo "2. Vérification MongoDB..."
sudo systemctl is-active --quiet mongodb
if [ $? -eq 0 ]; then
    echo "   ✓ MongoDB démarré"
else
    echo "   ✗ MongoDB non démarré"
    echo "   Lancez: sudo systemctl start mongodb"
    exit 1
fi

# Lancer Spark Streaming avec les connecteurs
echo "3. Démarrage Spark Streaming..."
echo "   Connecteurs requis:"
echo "   - spark-sql-kafka"
echo "   - mongo-spark-connector"
echo

# Changer vers le répertoire du script
SCRIPT_DIR="/home/hadoop/Desktop/Big Data/scripts"
cd "$SCRIPT_DIR" || { echo "   ✗ Impossible d'accéder au répertoire $SCRIPT_DIR"; exit 1; }

# Vérifier que le fichier existe
if [ ! -f "spark_streaming.py" ]; then
    echo "   ✗ Fichier spark_streaming.py introuvable"
    exit 1
fi

echo "   ✓ Lancement en cours..."
echo

spark-submit \
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1,org.mongodb.spark:mongo-spark-connector_2.12:10.3.0 \
  spark_streaming.py