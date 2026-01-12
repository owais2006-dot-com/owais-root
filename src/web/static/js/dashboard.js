// web/static/js/dashboard.js
/**
 * Dashboard-specific JavaScript for OWAIS-ROOT
 */

let systemChart = null;
let attackChart = null;
let systemData = {
    cpu: [],
    memory: [],
    disk: [],
    network: []
};

function initializeDashboard() {
    // Setup event listeners
    setupDashboardEvents();
    
    // Load initial data
    loadDashboardData();
    
    // Start periodic updates
    setInterval(() => loadDashboardData(), 5000);
}

function setupDashboardEvents() {
    // Quick scan button
    document.getElementById('quick-scan-btn')?.addEventListener('click', startQuickScan);
    
    // Check adapters button
    document.getElementById('check-adapters-btn')?.addEventListener('click', checkAdapters);
    
    // Refresh networks button
    document.getElementById('refresh-networks-btn')?.addEventListener('click', refreshNetworks);
    
    // View logs button
    document.getElementById('view-logs-btn')?.addEventListener('click', viewAllLogs);
}

function loadDashboardData() {
    // Load system status
    fetch('/api/v1/system/status')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateSystemStatus(data);
            }
        })
        .catch(error => console.error('Failed to load system status:', error));
    
    // Load recent networks
    fetch('/api/v1/networks')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateNetworksTable(data.networks || []);
            }
        })
        .catch(error => console.error('Failed to load networks:', error));
    
    // Load attack statistics
    fetch('/api/v1/attack/stats')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateAttackStatistics(data.stats || {});
            }
        })
        .catch(error => console.error('Failed to load attack stats:', error));
    
    // Load recent logs
    fetch('/api/v1/logs/recent')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateRecentLogs(data.logs || []);
            }
        })
        .catch(error => console.error('Failed to load logs:', error));
}

function updateSystemStatus(data) {
    // Update status indicators
    const statusElement = document.getElementById('system-status');
    if (statusElement) {
        statusElement.textContent = data.status || 'unknown';
        statusElement.className = `badge badge-${data.status === 'online' ? 'success' : 'danger'}`;
    }
    
    // Update adapter count
    const adapterElement = document.getElementById('adapter-count');
    if (adapterElement) {
        adapterElement.textContent = data.adapter_count || 0;
    }
    
    // Update version
    const versionElement = document.getElementById('framework-version');
    if (versionElement) {
        versionElement.textContent = data.version || '1.0.0';
    }
}

function updateNetworksTable(networks) {
    const tbody = document.getElementById('networks-list');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    
    if (!networks || networks.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="text-center">No networks found</td>
            </tr>
        `;
        return;
    }
    
    // Show only recent networks
    const recentNetworks = networks.slice(0, 5);
    
    recentNetworks.forEach(network => {
        const signalBars = getSignalBars(network.signal);
        const securityIcon = getSecurityIcon(network.encryption);
        const ssid = network.ssid || '<Hidden>';
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>
                <i class="fas fa-wifi"></i>
                ${ssid}
            </td>
            <td><code>${network.bssid || 'Unknown'}</code></td>
            <td>${network.channel || '?'}</td>
            <td>
                <div class="signal-bars">
                    ${signalBars}
                </div>
                ${network.signal || '?'} dBm
            </td>
            <td>
                <i class="${securityIcon}"></i>
                ${network.encryption || 'Open'}
            </td>
        `;
        tbody.appendChild(row);
    });
}

function getSignalBars(signal) {
    if (!signal) return '▁▂▃▅▇';
    
    let bars = '';
    if (signal >= -50) bars = '▁▂▃▅▇'; // Excellent
    else if (signal >= -60) bars = '▁▂▃▅'; // Good
    else if (signal >= -70) bars = '▁▂▃'; // Fair
    else if (signal >= -80) bars = '▁▂'; // Poor
    else bars = '▁'; // Very poor
    
    return `<span class="signal-${signal >= -50 ? 'excellent' : signal >= -60 ? 'good' : signal >= -70 ? 'fair' : signal >= -80 ? 'poor' : 'very-poor'}">${bars}</span>`;
}

function getSecurityIcon(encryption) {
    if (!encryption) return 'fas fa-unlock text-success';
    
    if (encryption.includes('WPA3')) return 'fas fa-shield-alt text-success';
    if (encryption.includes('WPA2')) return 'fas fa-shield-alt text-warning';
    if (encryption.includes('WPA')) return 'fas fa-shield-alt text-warning';
    if (encryption.includes('WEP')) return 'fas fa-lock text-danger';
    
    return 'fas fa-unlock text-success';
}

function updateAttackStatistics(stats) {
    // Update counters
    const successfulElement = document.getElementById('successful-attacks');
    const failedElement = document.getElementById('failed-attacks');
    const activeElement = document.getElementById('active-attacks');
    const totalElement = document.getElementById('total-attacks');
    
    if (successfulElement) successfulElement.textContent = stats.successful || 0;
    if (failedElement) failedElement.textContent = stats.failed || 0;
    if (activeElement) activeElement.textContent = stats.active || 0;
    if (totalElement) totalElement.textContent = stats.total || 0;
}

function updateRecentLogs(logs) {
    const container = document.getElementById('recent-logs');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (!logs || logs.length === 0) {
        container.innerHTML = `
            <div class="log-item">
                <span class="log-time">[--:--:--]</span>
                <span class="log-level info">[INFO]</span>
                <span class="log-message">No logs available</span>
            </div>
        `;
        return;
    }
    
    // Show only recent logs
    const recentLogs = logs.slice(0, 10);
    
    recentLogs.forEach(log => {
        const time = log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : '--:--:--';
        const levelClass = getLogLevelClass(log.level);
        
        const logItem = document.createElement('div');
        logItem.className = 'log-item';
        logItem.innerHTML = `
            <span class="log-time">[${time}]</span>
            <span class="log-level ${levelClass}">[${log.level || 'INFO'}]</span>
            <span class="log-message">${log.message || ''}</span>
        `;
        container.appendChild(logItem);
    });
}

function getLogLevelClass(level) {
    switch((level || '').toUpperCase()) {
        case 'ERROR': return 'error';
        case 'WARNING': return 'warning';
        case 'INFO': return 'info';
        case 'DEBUG': return 'debug';
        default: return 'info';
    }
}

// Button functions
function startQuickScan() {
    fetch('/api/v1/scan', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            adapter: 'wlan0',
            duration: 10
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            toastr.info('Quick scan started');
            // Reload networks after scan
            setTimeout(() => refreshNetworks(), 2000);
        } else {
            toastr.error('Failed to start scan');
        }
    })
    .catch(error => {
        console.error('Scan error:', error);
        toastr.error('Failed to start scan: ' + error.message);
    });
}

function checkAdapters() {
    fetch('/api/v1/adapters')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                toastr.success(`Found ${data.count || 0} adapters`);
            } else {
                toastr.error('Failed to check adapters');
            }
        })
        .catch(error => {
            console.error('Adapter check error:', error);
            toastr.error('Failed to check adapters');
        });
}

function refreshNetworks() {
    fetch('/api/v1/networks')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateNetworksTable(data.networks || []);
                toastr.success(`Refreshed ${data.count || 0} networks`);
            } else {
                toastr.error('Failed to refresh networks');
            }
        })
        .catch(error => {
            console.error('Network refresh error:', error);
            toastr.error('Failed to refresh networks');
        });
}

function viewAllLogs() {
    window.location.href = '/logs';
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

// Export functions
window.startQuickScan = startQuickScan;
window.checkAdapters = checkAdapters;
window.refreshNetworks = refreshNetworks;
window.viewAllLogs = viewAllLogs;
