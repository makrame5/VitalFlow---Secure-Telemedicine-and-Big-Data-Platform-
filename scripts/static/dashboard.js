// Dashboard JavaScript

let charts = {};
let pathologyData = []; // Stockage global des classifications

async function loadStats() {
    try {
        const response = await axios.get('/api/stats');
        if (response.data.status === 'success') {
            const stats = response.data.stats;
            document.getElementById('stat-patients').textContent = stats.patients;
            document.getElementById('stat-anomalies').textContent = stats.anomalies_1h;
            document.getElementById('stat-critical').textContent = stats.critical_risk;
            document.getElementById('stat-high').textContent = stats.high_risk;
        }
    } catch (error) {
        console.error('Erreur chargement stats:', error);
    }
}

// Chargement des pathologies
async function loadPathologyStats() {
    try {
        const response = await axios.get('/api/pathology/stats');
        if (response.data.status === 'success') {
            const stats = response.data.stats;
            const byPath = stats.by_pathology || {};
            
            document.getElementById('path-normal').textContent = byPath['Normal'] || 0;
            document.getElementById('path-cardiac').textContent = byPath['Cardiac Alert'] || 0;
            document.getElementById('path-respiratory').textContent = byPath['Respiratory'] || 0;
            document.getElementById('path-fever').textContent = byPath['Fever'] || 0;
            document.getElementById('path-sepsis').textContent = byPath['Sepsis Risk'] || 0;
            document.getElementById('path-hypotension').textContent = byPath['Hypotension'] || 0;
        }
    } catch (error) {
        console.error('Erreur chargement pathology stats:', error);
    }
}

async function loadPathologyClassifications() {
    try {
        const response = await axios.get('/api/pathology/current');
        if (response.data.status === 'success') {
            pathologyData = response.data.data || [];
            renderPathologyTable('all');
        }
    } catch (error) {
        console.error('Erreur chargement classifications:', error);
    }
}

function renderPathologyTable(filter = 'all') {
    const tbody = document.getElementById('pathology-tbody');
    
    if (!pathologyData.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">No pathology data available</td></tr>';
        updatePathologyCount(0, 0);
        return;
    }
    
    const filtered = filter === 'all' 
        ? pathologyData 
        : pathologyData.filter(p => p.pathology === filter);
    
    if (!filtered.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">No matches for this filter</td></tr>';
        updatePathologyCount(0, pathologyData.length);
        return;
    }
    
    tbody.innerHTML = '';
    filtered.forEach(item => {
        const pathClass = item.pathology.toLowerCase().replace(/\s+/g, '-');
        const alertClass = item.alert_level.toLowerCase();
        const confidence = Math.round((item.confidence || 0) * 100);
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><strong>${item.patient_id}</strong></td>
            <td><span class="pathology-badge ${pathClass}">${item.pathology}</span></td>
            <td><span class="alert-badge ${alertClass}">${item.alert_level}</span></td>
            <td>
                <div class="confidence-score">
                    <span>${confidence}%</span>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: ${confidence}%"></div>
                    </div>
                </div>
            </td>
            <td class="reasons-list">${(item.reasons || []).join('; ')}</td>
            <td>
                <div class="vitals-mini">
                    <span class="vital-chip">HR: ${item.vitals?.heart_rate || '-'}</span>
                    <span class="vital-chip">SpO2: ${item.vitals?.spo2 || '-'}%</span>
                    <span class="vital-chip">Temp: ${item.vitals?.temperature ? item.vitals.temperature.toFixed(1) : '-'}°C</span>
                </div>
            </td>
            <td>${item.timestamp ? new Date(item.timestamp).toLocaleString('en-US', { 
                month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' 
            }) : '-'}</td>
        `;
        tbody.appendChild(row);
    });    
    updatePathologyCount(filtered.length, pathologyData.length);
    
    // Afficher/masquer le badge de filtre
    if (filter !== 'all') {
        showActiveFilterBadge(filter);
    } else {
        hideActiveFilterBadge();
    }
}

function updatePathologyCount(visible, total) {
    const section = document.querySelector('#pathology-tbody').closest('.card').querySelector('.card-header');
    let countEl = section.querySelector('.pathology-count');
    
    if (!countEl) {
        countEl = document.createElement('span');
        countEl.className = 'pathology-count';
        section.querySelector('.card-title').appendChild(countEl);
    }
    
    if (visible === total) {
        countEl.textContent = ` (${total})`;
        countEl.style.color = 'var(--gray-600)';
    } else {
        countEl.textContent = ` (${visible}/${total})`;
        countEl.style.color = 'var(--primary)';
    }
}

function showActiveFilterBadge(condition) {
    const tbody = document.getElementById('pathology-tbody');
    const card = tbody.closest('.card');
    const cardBody = card.querySelector('.card-body');
    
    let badge = cardBody.querySelector('.active-filter-badge');
    
    if (!badge) {
        badge = document.createElement('div');
        badge.className = 'active-filter-badge';
        cardBody.insertBefore(badge, cardBody.querySelector('.table-wrapper'));
    }
    
    badge.innerHTML = `
        <span class="filter-text">
            <svg class="filter-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"></polygon>
            </svg>
            Filtered by: <strong>${condition}</strong>
        </span>
        <button onclick="clearPathologyFilter()" class="clear-filter-btn">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="18" y1="6" x2="6" y2="18"></line>
                <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
            Clear
        </button>
    `;
    badge.style.display = 'flex';
}

function hideActiveFilterBadge() {
    const badge = document.querySelector('.active-filter-badge');
    if (badge) {
        badge.style.display = 'none';
    }
}

function clearPathologyFilter() {
    renderPathologyTable('all');
    
    // Désactiver toutes les cartes
    document.querySelectorAll('.pathology-stat').forEach(card => {
        card.classList.remove('active');
    });
    
    // Réinitialiser le select si présent
    const filterSelect = document.getElementById('pathology-filter');
    if (filterSelect) {
        filterSelect.value = 'all';
    }}

function exportPathologyToCSV() {
    if (!pathologyData.length) {
        alert('No data to export');
        return;
    }
    
    const headers = ['Patient ID', 'Condition', 'Alert Level', 'Confidence', 'Reasons', 'HR', 'SpO2', 'Temp', 'Timestamp'];
    const rows = pathologyData.map(d => [
        d.patient_id,
        d.pathology,
        d.alert_level,
        Math.round((d.confidence || 0) * 100) + '%',
        (d.reasons || []).join('; '),
        d.vitals?.heart_rate || '',
        d.vitals?.spo2 || '',
        d.vitals?.temperature?.toFixed(1) || '',
        d.timestamp || ''
    ]);
    
    const csv = [headers, ...rows].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pathology_report_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
}

async function loadVitalSigns() {
    try {
        const [vitalsResponse, pathologyResponse] = await Promise.all([
            axios.get('/api/vital-signs/current'),
            axios.get('/api/pathology/current')
        ]);
        
        if (vitalsResponse.data.status === 'success') {
            const tbody = document.getElementById('vital-tbody');
            tbody.innerHTML = '';
            
            // Créer un map des pathologies par patient
            const pathologyMap = {};
            if (pathologyResponse.data.status === 'success') {
                pathologyResponse.data.data.forEach(p => {
                    pathologyMap[p.patient_id] = p;
                });
            }

            vitalsResponse.data.data.forEach(item => {
                const pathology = pathologyMap[item._id];
                const pathClass = pathology 
                    ? pathology.pathology.toLowerCase().replace(/\s+/g, '-')
                    : 'normal';
                const pathLabel = pathology ? pathology.pathology : 'Normal';
                
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td><strong>${item._id}</strong></td>
                    <td><strong>${item.heart_rate || '-'}</strong></td>
                    <td><strong>${item.spo2 || '-'}</strong></td>
                    <td><strong>${item.temperature ? item.temperature.toFixed(1) : '-'}</strong></td>
                    <td><span class="pathology-badge ${pathClass}">${pathLabel}</span></td>
                    <td>${item.device || '-'}</td>
                    <td>${new Date(item.timestamp).toLocaleString('en-US', { 
                        month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' 
                    })}</td>
                `;
                tbody.appendChild(row);
            });
        }
    } catch (error) {
        console.error('Erreur chargement vitaux:', error);
    }
}

async function loadAggregatedData() {
    try {
        const response = await axios.get('/api/vital-signs/aggregated?minutes=30');
        if (response.data.status === 'success') {
            const data = response.data.data;

            const labels = data.map(d => d._id);
            const hrData = data.map(d => d.avg_hr);
            const spo2Data = data.map(d => d.avg_spo2);
            const tempData = data.map(d => d.avg_temp);

            // Chart HR
            createLineChart('chart-hr', labels, hrData, 'Heart Rate (BPM)', '#ff6b6b');

            // Chart SpO2
            createLineChart('chart-spo2', labels, spo2Data, 'SpO2 (%)', '#4ecdc4');

            // Chart Temp
            createLineChart('chart-temp', labels, tempData, 'Temperature (°C)', '#ffd93d');
        }
    } catch (error) {
        console.error('Erreur chargement données agrégées:', error);
    }
}

// ----- Patient history (Hadoop-backed via Mongo history collection) -----

async function populateHistoryPatientSelect() {
    try {
        const response = await axios.get('/api/vital-signs/current');
        if (response.data.status !== 'success') return;

        const select = document.getElementById('history-patient-select');
        select.innerHTML = '';

        response.data.data.forEach(item => {
            const opt = document.createElement('option');
            opt.value = item._id;
            opt.textContent = item._id;
            select.appendChild(opt);
        });
    } catch (err) {
        console.error('Erreur remplissage patients historique:', err);
    }
}

// Patient History State
let historyData = [];
let filteredHistoryData = [];
let currentPage = 1;
const recordsPerPage = 20;
let currentSort = { column: 'timestamp', direction: 'desc' };

async function loadPatientHistory() {
    const select = document.getElementById('history-patient-select');
    const daysSelect = document.getElementById('history-days-select');
    if (!select || !daysSelect || !select.value) return;

    try {
        const url = `/api/vital-signs/history?patient_id=${select.value}&days=${daysSelect.value}`;
        const response = await axios.get(url);
        if (response.data.status !== 'success') return;

        historyData = response.data.data || [];
        filteredHistoryData = [...historyData];
        currentPage = 1;
        applyHistorySort();
        renderHistoryTable();
    } catch (err) {
        console.error('Erreur chargement historique patient:', err);
    }
}

function getVitalStatus(hr, spo2, temp) {
    // Critical ranges
    if ((hr && (hr < 50 || hr > 120)) || 
        (spo2 && spo2 < 90) || 
        (temp && (temp < 35 || temp > 38.5))) {
        return 'critical';
    }
    // Warning ranges
    if ((hr && (hr < 60 || hr > 100)) || 
        (spo2 && spo2 < 95) || 
        (temp && (temp < 36 || temp > 37.5))) {
        return 'warning';
    }
    return 'normal';
}

function getValueClass(value, type) {
    if (!value) return '';
    if (type === 'hr') {
        if (value < 50 || value > 120) return 'value-critical';
        if (value < 60 || value > 100) return 'value-warning';
    } else if (type === 'spo2') {
        if (value < 90) return 'value-critical';
        if (value < 95) return 'value-warning';
    } else if (type === 'temp') {
        if (value < 35 || value > 38.5) return 'value-critical';
        if (value < 36 || value > 37.5) return 'value-warning';
    }
    return 'value-normal';
}

function renderHistoryTable() {
    const tbody = document.getElementById('history-tbody');
    const countEl = document.getElementById('history-count');
    
    if (!filteredHistoryData.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-cell">No history data for this range.</td></tr>';
        countEl.textContent = '0 records';
        updatePagination(0);
        return;
    }

    // Calculate pagination
    const totalPages = Math.ceil(filteredHistoryData.length / recordsPerPage);
    const startIdx = (currentPage - 1) * recordsPerPage;
    const endIdx = Math.min(startIdx + recordsPerPage, filteredHistoryData.length);
    const pageData = filteredHistoryData.slice(startIdx, endIdx);

    tbody.innerHTML = '';
    pageData.forEach(d => {
        const status = getVitalStatus(d.heart_rate, d.spo2, d.temperature);
        const statusLabel = status.charAt(0).toUpperCase() + status.slice(1);
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${d.timestamp ? new Date(d.timestamp).toLocaleString('en-US', { 
                month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' 
            }) : '-'}</td>
            <td class="${getValueClass(d.heart_rate, 'hr')}">${d.heart_rate ?? '-'}</td>
            <td class="${getValueClass(d.spo2, 'spo2')}">${d.spo2 ?? '-'}</td>
            <td class="${getValueClass(d.temperature, 'temp')}">${d.temperature != null ? d.temperature.toFixed(1) : '-'}</td>
            <td>${d.device || '-'}</td>
            <td data-status="${status}"><span class="status-badge status-${status}">${statusLabel}</span></td>
        `;
        tbody.appendChild(row);
    });

    countEl.textContent = `${filteredHistoryData.length} record${filteredHistoryData.length !== 1 ? 's' : ''}`;
    updatePagination(totalPages);
}

function updatePagination(totalPages) {
    const prevBtn = document.getElementById('prev-page-btn');
    const nextBtn = document.getElementById('next-page-btn');
    const pageNumbers = document.getElementById('page-numbers');
    const paginationInfo = document.getElementById('pagination-info');

    prevBtn.disabled = currentPage === 1;
    nextBtn.disabled = currentPage === totalPages || totalPages === 0;

    pageNumbers.innerHTML = '';
    if (totalPages > 0) {
        // Show max 7 page numbers
        let startPage = Math.max(1, currentPage - 3);
        let endPage = Math.min(totalPages, startPage + 6);
        if (endPage - startPage < 6) {
            startPage = Math.max(1, endPage - 6);
        }

        for (let i = startPage; i <= endPage; i++) {
            const pageBtn = document.createElement('div');
            pageBtn.className = `page-number ${i === currentPage ? 'active' : ''}`;
            pageBtn.textContent = i;
            pageBtn.onclick = () => {
                currentPage = i;
                renderHistoryTable();
            };
            pageNumbers.appendChild(pageBtn);
        }

        paginationInfo.textContent = `Page ${currentPage} of ${totalPages}`;
    } else {
        paginationInfo.textContent = 'Page 1';
    }
}

function applyHistorySort() {
    filteredHistoryData.sort((a, b) => {
        let aVal = a[currentSort.column];
        let bVal = b[currentSort.column];

        // Handle timestamps
        if (currentSort.column === 'timestamp') {
            aVal = new Date(aVal).getTime();
            bVal = new Date(bVal).getTime();
        }
        // Handle status sorting
        else if (currentSort.column === 'status') {
            const statusOrder = { 'critical': 0, 'warning': 1, 'normal': 2 };
            aVal = statusOrder[getVitalStatus(a.heart_rate, a.spo2, a.temperature)];
            bVal = statusOrder[getVitalStatus(b.heart_rate, b.spo2, b.temperature)];
        }

        // Handle null/undefined
        if (aVal == null) return 1;
        if (bVal == null) return -1;

        const compare = aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
        return currentSort.direction === 'asc' ? compare : -compare;
    });
}

function filterHistoryData(searchTerm) {
    if (!searchTerm) {
        filteredHistoryData = [...historyData];
    } else {
        const term = searchTerm.toLowerCase();
        filteredHistoryData = historyData.filter(d => {
            return (
                (d.device && d.device.toLowerCase().includes(term)) ||
                (d.timestamp && d.timestamp.includes(term)) ||
                (d.heart_rate && d.heart_rate.toString().includes(term)) ||
                (d.spo2 && d.spo2.toString().includes(term)) ||
                (d.temperature && d.temperature.toString().includes(term))
            );
        });
    }
    currentPage = 1;
    renderHistoryTable();
}

function exportHistoryToCSV() {
    if (!filteredHistoryData.length) {
        alert('No data to export');
        return;
    }

    const headers = ['Timestamp', 'Heart Rate (bpm)', 'SpO2 (%)', 'Temperature (°C)', 'Device', 'Status'];
    const rows = filteredHistoryData.map(d => {
        const status = getVitalStatus(d.heart_rate, d.spo2, d.temperature);
        return [
            d.timestamp || '',
            d.heart_rate ?? '',
            d.spo2 ?? '',
            d.temperature != null ? d.temperature.toFixed(1) : '',
            d.device || '',
            status
        ];
    });

    const csv = [headers, ...rows].map(row => row.map(cell => `"${cell}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const patientId = document.getElementById('history-patient-select').value;
    a.download = `patient_${patientId}_history_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
}

function createLineChart(canvasId, labels, data, label, borderColor) {
    const ctx = document.getElementById(canvasId).getContext('2d');

    if (charts[canvasId]) {
        charts[canvasId].destroy();
    }

    charts[canvasId] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: label,
                data: data,
                borderColor: borderColor,
                backgroundColor: borderColor + '20',
                borderWidth: 2,
                fill: true,
                tension: 0.3,
                pointRadius: 3,
                pointBackgroundColor: borderColor
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    labels: { font: { size: 12 } }
                }
            },
            scales: {
                y: {
                    beginAtZero: false,
                    grid: { drawBorder: false }
                }
            }
        }
    });
}

// Charger données au démarrage
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadVitalSigns();
    loadAggregatedData();
    loadPathologyStats();
    loadPathologyClassifications();

    populateHistoryPatientSelect().then(loadPatientHistory);

    // Event listeners for history controls
    document.getElementById('history-patient-select').addEventListener('change', loadPatientHistory);
    document.getElementById('history-days-select').addEventListener('change', loadPatientHistory);
    
    // Search filter
    document.getElementById('history-search').addEventListener('input', (e) => {
        filterHistoryData(e.target.value);
    });
    
    // Export button
    document.getElementById('export-history-btn').addEventListener('click', exportHistoryToCSV);
    
    // Pathology filter
    document.getElementById('pathology-filter').addEventListener('change', (e) => {
        renderPathologyTable(e.target.value);
    });
    
    // Pathology export
    document.getElementById('export-pathology-btn').addEventListener('click', exportPathologyToCSV);
    
    // Pathology stat cards click to filter
    document.querySelectorAll('.pathology-stat').forEach(stat => {
        stat.addEventListener('click', () => {
            const type = stat.dataset.type;
            
            // Si déjà actif, désactiver (toggle)
            if (stat.classList.contains('active')) {
                clearPathologyFilter();
                return;
            }
            
            // Mettre à jour le select
            const filterSelect = document.getElementById('pathology-filter');
            if (filterSelect) {
                filterSelect.value = type;
            }
            
            // Filtrer le tableau
            renderPathologyTable(type);
            
            // Visual feedback
            document.querySelectorAll('.pathology-stat').forEach(s => s.classList.remove('active'));
            stat.classList.add('active');
        });
    });
    
    // Pagination buttons
    document.getElementById('prev-page-btn').addEventListener('click', () => {
        if (currentPage > 1) {
            currentPage--;
            renderHistoryTable();
        }
    });
    
    document.getElementById('next-page-btn').addEventListener('click', () => {
        const totalPages = Math.ceil(filteredHistoryData.length / recordsPerPage);
        if (currentPage < totalPages) {
            currentPage++;
            renderHistoryTable();
        }
    });
    
    // Sortable columns
    document.querySelectorAll('.sortable').forEach(th => {
        th.addEventListener('click', () => {
            const column = th.dataset.column;
            if (currentSort.column === column) {
                currentSort.direction = currentSort.direction === 'asc' ? 'desc' : 'asc';
            } else {
                currentSort.column = column;
                currentSort.direction = 'desc';
            }
            
            // Update UI
            document.querySelectorAll('.sortable').forEach(h => {
                h.classList.remove('sorted-asc', 'sorted-desc');
            });
            th.classList.add(`sorted-${currentSort.direction}`);
            
            applyHistorySort();
            renderHistoryTable();
        });
    });

    // Rafraîchir toutes les 10 secondes
    setInterval(() => {
        loadStats();
        loadVitalSigns();
        loadAggregatedData();
        loadPathologyStats();
        loadPathologyClassifications();
        loadPatientHistory();
    }, 10000);
});
