// Analytics JavaScript

async function loadAnomalies() {
    try {
        const response = await axios.get('/api/anomalies?hours=6&limit=100');
        if (response.data.status === 'success') {
            const tbody = document.getElementById('anomalies-tbody');
            tbody.innerHTML = '';

            response.data.data.forEach(item => {
                const row = document.createElement('tr');
                const scoreColor = item.anomaly_score > 0.7 ? '#ff4444' : 
                                 item.anomaly_score > 0.5 ? '#ffa500' : '#00ff88';
                
                row.innerHTML = `
                    <td>${item.patient_id}</td>
                    <td><strong>${item.metric}</strong></td>
                    <td>${item.value ? item.value.toFixed(2) : '-'}</td>
                    <td><span style="color: ${scoreColor}">${(item.anomaly_score * 100).toFixed(1)}%</span></td>
                    <td>${new Date(item.timestamp).toLocaleString('fr-FR')}</td>
                `;
                tbody.appendChild(row);
            });

            if (response.data.data.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5">Aucune anomalie détectée</td></tr>';
            }
        }
    } catch (error) {
        console.error('Erreur chargement anomalies:', error);
    }
}

async function loadRiskScores() {
    try {
        const response = await axios.get('/api/risk-scores');
        if (response.data.status === 'success') {
            const tbody = document.getElementById('risk-tbody');
            tbody.innerHTML = '';

            response.data.data.forEach(item => {
                const row = document.createElement('tr');
                let levelColor = '#00ff88';
                if (item.risk_level === 'CRITIQUE') levelColor = '#ff4444';
                else if (item.risk_level === 'ÉLEVÉ') levelColor = '#ffa500';
                else if (item.risk_level === 'MODÉRÉ') levelColor = '#ffeb3b';
                
                row.innerHTML = `
                    <td>${item.patient_id}</td>
                    <td><strong>${(item.risk_score).toFixed(1)}</strong></td>
                    <td><span style="color: ${levelColor}; font-weight: bold">${item.risk_level}</span></td>
                    <td>${item.alert_count}</td>
                    <td>${new Date(item.timestamp).toLocaleString('fr-FR')}</td>
                `;
                tbody.appendChild(row);
            });
        }
    } catch (error) {
        console.error('Erreur chargement scores:', error);
    }
}

async function loadForecasts() {
    try {
        const response = await axios.get('/api/forecasts?limit=100');
        if (response.data.status === 'success') {
            const tbody = document.getElementById('forecast-tbody');
            tbody.innerHTML = '';

            response.data.data.forEach(item => {
                const row = document.createElement('tr');
                const confColor = item.confidence > 0.7 ? '#00ff88' : 
                                item.confidence > 0.5 ? '#ffa500' : '#ff4444';
                
                row.innerHTML = `
                    <td>${item.patient_id}</td>
                    <td><strong>${item.metric}</strong></td>
                    <td>${item.forecast_value.toFixed(2)}</td>
                    <td><span style="color: ${confColor}">${(item.confidence * 100).toFixed(1)}%</span></td>
                    <td>${new Date(item.forecast_time).toLocaleString('fr-FR')}</td>
                `;
                tbody.appendChild(row);
            });

            if (response.data.data.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5">Aucune prédiction disponible</td></tr>';
            }
        }
    } catch (error) {
        console.error('Erreur chargement prédictions:', error);
    }
}

// Charger données au démarrage
document.addEventListener('DOMContentLoaded', () => {
    loadAnomalies();
    loadRiskScores();
    loadForecasts();

    // Rafraîchir toutes les 15 secondes
    setInterval(() => {
        loadAnomalies();
        loadRiskScores();
        loadForecasts();
    }, 15000);
});
