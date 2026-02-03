#!/bin/bash

# Script de démarrage complet du système de monitoring hospitalier avec ML

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  🏥 HOSPITAL MONITORING SYSTEM - ML Pathology Classifier      ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Couleurs
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

SCRIPT_DIR="/home/hadoop/Desktop/Big Data/scripts"

# Fonction pour vérifier si un processus tourne
check_process() {
    if pgrep -f "$1" > /dev/null; then
        echo -e "${GREEN}✓${NC} $2 est actif"
        return 0
    else
        echo -e "${RED}✗${NC} $2 n'est pas actif"
        return 1
    fi
}

# Vérifier MongoDB
echo -e "${BLUE}[1/4]${NC} Vérification MongoDB..."
if sudo systemctl is-active --quiet mongodb; then
    echo -e "${GREEN}✓${NC} MongoDB actif"
else
    echo -e "${YELLOW}⚠${NC} MongoDB non actif, démarrage..."
    sudo systemctl start mongodb
    sleep 2
    if sudo systemctl is-active --quiet mongodb; then
        echo -e "${GREEN}✓${NC} MongoDB démarré avec succès"
    else
        echo -e "${RED}✗${NC} Impossible de démarrer MongoDB"
        exit 1
    fi
fi

# Vérifier si Flask tourne déjà
echo ""
echo -e "${BLUE}[2/4]${NC} Vérification Flask App..."
if check_process "app.py" "Flask App"; then
    echo -e "${YELLOW}⚠${NC} Flask app déjà lancée (OK)"
else
    echo -e "${YELLOW}→${NC} Démarrage Flask app dans un nouveau terminal..."
    gnome-terminal --title="Flask Backend" -- bash -c "cd '$SCRIPT_DIR' && python3 app.py; exec bash" 2>/dev/null || \
    xterm -hold -e "cd '$SCRIPT_DIR' && python3 app.py" 2>/dev/null || \
    konsole --hold -e bash -c "cd '$SCRIPT_DIR' && python3 app.py" 2>/dev/null &
    
    echo -e "${YELLOW}→${NC} Attente démarrage Flask (5s)..."
    sleep 5
    
    if check_process "app.py" "Flask App"; then
        echo -e "${GREEN}✓${NC} Flask app démarrée avec succès"
    else
        echo -e "${YELLOW}⚠${NC} Flask ne semble pas démarrée automatiquement"
        echo -e "${YELLOW}  ${NC} Lancez manuellement dans un terminal:"
        echo -e "${YELLOW}  ${NC} cd '$SCRIPT_DIR' && python3 app.py"
    fi
fi

# Vérifier si Simulator tourne
echo ""
echo -e "${BLUE}[3/4]${NC} Vérification Data Simulator..."
if check_process "simulate_stream.py" "Data Simulator"; then
    echo -e "${YELLOW}⚠${NC} Simulator déjà lancé (OK)"
else
    echo -e "${YELLOW}→${NC} Démarrage Data Simulator..."
    gnome-terminal --title="Data Simulator" -- bash -c "cd '$SCRIPT_DIR' && python3 simulate_stream.py; exec bash" 2>/dev/null || \
    xterm -hold -e "cd '$SCRIPT_DIR' && python3 simulate_stream.py" 2>/dev/null || \
    konsole --hold -e bash -c "cd '$SCRIPT_DIR' && python3 simulate_stream.py" 2>/dev/null &
    
    sleep 2
    echo -e "${GREEN}✓${NC} Simulator lancé"
fi

# Démarrer ML Classifier
echo ""
echo -e "${BLUE}[4/4]${NC} Démarrage ML Pathology Classifier..."
if check_process "ml_pathology_classifier.py" "ML Classifier"; then
    echo -e "${YELLOW}⚠${NC} ML Classifier déjà lancé"
    read -p "Voulez-vous le relancer? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pkill -f "ml_pathology_classifier.py"
        sleep 1
    else
        echo -e "${GREEN}✓${NC} Utilisation de l'instance existante"
        exit 0
    fi
fi

echo -e "${YELLOW}→${NC} Lancement ML Classifier dans un nouveau terminal..."
gnome-terminal --title="ML Pathology Classifier" -- bash -c "cd '$SCRIPT_DIR' && python3 ml_pathology_classifier.py; exec bash" 2>/dev/null || \
xterm -hold -e "cd '$SCRIPT_DIR' && python3 ml_pathology_classifier.py" 2>/dev/null || \
konsole --hold -e bash -c "cd '$SCRIPT_DIR' && python3 ml_pathology_classifier.py" 2>/dev/null &

sleep 2

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    🎉 SYSTÈME DÉMARRÉ                          ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}✓${NC} MongoDB:     Running"
echo -e "${GREEN}✓${NC} Flask API:   http://localhost:5000"
echo -e "${GREEN}✓${NC} Simulator:   Génération de données en cours"
echo -e "${GREEN}✓${NC} ML Classifier: Classification automatique (30s)"
echo ""
echo -e "${BLUE}📊 Dashboard Web:${NC}"
echo -e "   ${YELLOW}→${NC} http://localhost:5000"
echo ""
echo -e "${BLUE}🤖 Sections ML disponibles:${NC}"
echo -e "   • AI-Detected Conditions (cartes stats)"
echo -e "   • AI Diagnosis (colonne dans Current Vital Signs)"
echo -e "   • AI Pathology Insights (tableau détaillé)"
echo ""
echo -e "${BLUE}⏱️  Timing:${NC}"
echo -e "   • Refresh dashboard: 10 secondes"
echo -e "   • Classification ML: 30 secondes"
echo -e "   • Génération données: 2 secondes"
echo ""
echo -e "${YELLOW}💡 Pour arrêter:${NC}"
echo -e "   • Ctrl+C dans chaque terminal"
echo -e "   • Ou: pkill -f 'app.py|simulate_stream.py|ml_pathology_classifier.py'"
echo ""
echo -e "${GREEN}Bon monitoring ! 🏥💚${NC}"
echo ""
