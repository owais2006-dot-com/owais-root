// web/static/js/scanner.js
/**
 * WiFi Scanner for OWAIS-ROOT
 */

class WiFiScannerUI {
    constructor() {
        this.scanning = false;
        this.networks = [];
        this.filteredNetworks = [];
        this.currentScanId = null;
        this.scanStartTime = null;
        this.scanDuration = 10;
        this.init();
    }
    
    init() {
        this.loadAdapters();
        this.setupEventListeners();
        this.setupFilters();
        
        // Load saved networks from localStorage
        this.loadSavedNetworks();
    }
    
    setupEventListeners() {
        $('#scan-type').change(() => {
            this.updateScanType();
        });
        
        $('#attack-type').change(() => {
            this.updateAttackConfig();
        });
        
        $('#filter-signal').on('input', function() {
            $('#signal-value').text($(this).val());
        });
        
        // Auto-refresh networks every 60 seconds if not scanning
        setInterval(() => {
            if (!this.scanning && this.networks.length > 0) {
                this.updateNetworkDisplay();
            }
        }, 60000);
    }
    
    setupFilters() {
        $('#filter-ssid').on('input', () => this.applyFilters());
        $('#filter-security').change(() => this.applyFilters());
        $('#filter-wps').change(() => this.applyFilters());
        $('#filter-clients').change(() => this.applyFilters());
    }
    
    loadAdapters() {
        $.ajax({
            url: '/api/v1/adapters',
            method: 'GET',
            success: (data) => {
                if (data.success) {
                    this.updateAdapterSelect(data.adapters);
                }
            }
        });
    }
    
    updateAdapterSelect(adapters) {
        const select = $('#scanner-adapter');
        select.empty();
        
        // Filter for monitor capable adapters
        const monitorAdapters = adapters.filter(a => a.monitor_capable);
        
        if (monitorAdapters.length === 0) {
            select.append('<option value="">No monitor-capable adapters found</option>');
            return;
        }
        
        monitorAdapters.forEach(adapter => {
            select.append(`<option value="${adapter.interface}">${adapter.interface} (${adapter.driver})</option>`);
        });
    }
    
    updateScanType() {
        const scanType = $('#scan-type').val();
        
        if (scanType === 'passive') {
            $('#scan-duration').val(30); // Longer for passive
        } else if (scanType === 'live') {
            $('#scan-duration').val(60); // Even longer for live
        }
    }
    
    startScan() {
        if (this.scanning) {
            toastr.warning('Scan already in progress');
            return;
        }
        
        const adapter = $('#scanner-adapter').val();
        const scanType = $('#scan-type').val();
        const duration = parseInt($('#scan-duration').val());
        const channels = $('#scan-channels').val();
        const band = $('#scan-band').val();
        
        if (!adapter) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        this.scanning = true;
        this.scanStartTime = Date.now();
        this.scanDuration = duration;
        this.currentScanId = `scan_${Date.now()}`;
        
        // Update UI
        $('#start-scan-btn').prop('disabled', true);
        $('#stop-scan-btn').prop('disabled', false);
        $('#scan-status').text('Scanning...').removeClass('text-success').addClass('text-warning');
        
        // Reset counters
        $('#networks-count').text('0');
        $('#clients-count').text('0');
        $('#packets-count').text('0');
        
        // Prepare scan data
        const scanData = {
            adapter: adapter,
            duration: duration,
            passive: scanType === 'passive',
            method: scanType
        };
        
        if (channels && channels !== 'all') {
            scanData.channels = channels.join(',');
        }
        
        if (band && band !== 'all') {
            scanData.band = band;
        }
        
        // Start scan via API
        $.ajax({
            url: '/api/v1/scan',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify(scanData),
            success: (data) => {
                if (data.success) {
                    this.currentScanId = data.scan_id;
                    toastr.success(`Scan started: ${data.message}`);
                    
                    // Start progress monitoring
                    this.monitorScanProgress();
                    
                    // Listen for scan events
                    socketManager.on('scan_started', (scanData) => {
                        if (scanData.scan_id === this.currentScanId) {
                            $('#scan-status').text('Scanning networks...');
                        }
                    });
                    
                    socketManager.on('network_batch', (data) => {
                        if (data.scan_id === this.currentScanId) {
                            this.addNetworks(data.networks);
                        }
                    });
                    
                    socketManager.on('scan_completed', (data) => {
                        if (data.scan_id === this.currentScanId) {
                            this.scanComplete(data);
                        }
                    });
                    
                    socketManager.on('scan_error', (data) => {
                        if (data.scan_id === this.currentScanId) {
                            this.scanError(data.error);
                        }
                    });
                }
            },
            error: (xhr, status, error) => {
                toastr.error(`Failed to start scan: ${error}`);
                this.scanning = false;
                $('#start-scan-btn').prop('disabled', false);
                $('#stop-scan-btn').prop('disabled', true);
            }
        });
    }
    
    monitorScanProgress() {
        const updateProgress = () => {
            if (!this.scanning) return;
            
            const elapsed = (Date.now() - this.scanStartTime) / 1000;
            const progress = Math.min((elapsed / this.scanDuration) * 100, 100);
            
            $('#scan-progress-bar').css('width', `${progress}%`);
            $('#scan-time').text(`${Math.floor(elapsed)}s / ${this.scanDuration}s`);
            
            if (elapsed >= this.scanDuration) {
                clearInterval(this.progressInterval);
                $('#scan-status').text('Processing results...');
            }
        };
        
        this.progressInterval = setInterval(updateProgress, 1000);
    }
    
    addNetworks(networks) {
        networks.forEach(network => {
            // Check if network already exists
            const existingIndex = this.networks.findIndex(n => n.bssid === network.bssid);
            
            if (existingIndex !== -1) {
                // Update existing network
                this.networks[existingIndex] = {
                    ...this.networks[existingIndex],
                    ...network,
                    last_seen: new Date().toISOString()
                };
            } else {
                // Add new network
                network.first_seen = new Date().toISOString();
                network.last_seen = network.first_seen;
                network.clients = network.clients || [];
                this.networks.push(network);
            }
        });
        
        // Update counts
        $('#networks-count').text(this.networks.length);
        
        // Update display
        this.updateNetworkDisplay();
        
        // Save to localStorage
        this.saveNetworks();
    }
    
    updateNetworkDisplay() {
        // Apply filters
        this.applyFilters();
        
        // Update table
        const tbody = $('#networks-list');
        tbody.empty();
        
        if (this.filteredNetworks.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="9" class="text-center">No networks found</td>
                </tr>
            `);
            return;
        }
        
        // Sort by signal strength
        this.filteredNetworks.sort((a, b) => (b.signal || -100) - (a.signal || -100));
        
        this.filteredNetworks.forEach((network, index) => {
            const signal = network.signal || -100;
            const signalClass = signal >= -50 ? 'success' : signal >= -70 ? 'warning' : 'danger';
            const security = network.encryption || 'Open';
            const wps = network.wps ? '<span class="badge badge-success">Yes</span>' : '<span class="badge badge-secondary">No</span>';
            const clients = network.clients ? network.clients.length : 0;
            
            tbody.append(`
                <tr data-bssid="${network.bssid}" data-index="${index}">
                    <td><strong>${network.ssid || '<Hidden>'}</strong></td>
                    <td><code>${network.bssid}</code></td>
                    <td>${network.channel || '?'}</td>
                    <td><span class="badge badge-${signalClass}">${signal} dBm</span></td>
                    <td><span class="badge badge-info">${security}</span></td>
                    <td>${network.cipher || 'N/A'}</td>
                    <td>${wps}</td>
                    <td><span class="badge badge-secondary">${clients}</span></td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="scannerUI.showNetworkDetails('${network.bssid}')">
                            <i class="fas fa-info"></i>
                        </button>
                        <button class="btn btn-sm btn-warning" onclick="scannerUI.captureHandshake('${network.bssid}')">
                            <i class="fas fa-handshake"></i>
                        </button>
                    </td>
                </tr>
            `);
        });
    }
    
    applyFilters() {
        const ssidFilter = $('#filter-ssid').val().toLowerCase();
        const securityFilter = $('#filter-security').val();
        const minSignal = parseInt($('#filter-signal').val());
        const wpsOnly = $('#filter-wps').is(':checked');
        const clientsOnly = $('#filter-clients').is(':checked');
        
        this.filteredNetworks = this.networks.filter(network => {
            // SSID filter
            if (ssidFilter && network.ssid) {
                if (!network.ssid.toLowerCase().includes(ssidFilter)) {
                    return false;
                }
            }
            
            // Security filter
            if (securityFilter !== 'all') {
                const encryption = (network.encryption || '').toLowerCase();
                if (!encryption.includes(securityFilter.toLowerCase())) {
                    return false;
                }
            }
            
            // Signal filter
            if (network.signal && network.signal < minSignal) {
                return false;
            }
            
            // WPS filter
            if (wpsOnly && !network.wps) {
                return false;
            }
            
            // Clients filter
            if (clientsOnly && (!network.clients || network.clients.length === 0)) {
                return false;
            }
            
            return true;
        });
        
        this.updateNetworkDisplay();
    }
    
    showNetworkDetails(bssid) {
        const network = this.networks.find(n => n.bssid === bssid);
        if (!network) return;
        
        const details = $('#network-details');
        details.html(`
            <div class="network-detail">
                <h5>${network.ssid || '<Hidden Network>'}</h5>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">BSSID:</span>
                        <span class="detail-value"><code>${network.bssid}</code></span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Channel:</span>
                        <span class="detail-value">${network.channel || 'Unknown'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Frequency:</span>
                        <span class="detail-value">${network.frequency || 'Unknown'} MHz</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Signal:</span>
                        <span class="detail-value">${network.signal || 'Unknown'} dBm</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Security:</span>
                        <span class="detail-value">${network.encryption || 'Open'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Cipher:</span>
                        <span class="detail-value">${network.cipher || 'N/A'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">WPS:</span>
                        <span class="detail-value">${network.wps ? 'Enabled' : 'Disabled'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">First Seen:</span>
                        <span class="detail-value">${new Date(network.first_seen).toLocaleTimeString()}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Last Seen:</span>
                        <span class="detail-value">${new Date(network.last_seen).toLocaleTimeString()}</span>
                    </div>
                </div>
                
                ${network.clients && network.clients.length > 0 ? `
                    <h6 class="mt-3">Connected Clients (${network.clients.length})</h6>
                    <div class="clients-list">
                        ${network.clients.map(client => `
                            <div class="client-item">
                                <code>${client.mac}</code>
                                <span class="badge badge-secondary">${client.signal || '?'} dBm</span>
                            </div>
                        `).join('')}
                    </div>
                ` : ''}
                
                <div class="mt-3">
                    <button class="btn btn-warning btn-sm" onclick="scannerUI.captureHandshake('${network.bssid}')">
                        <i class="fas fa-handshake"></i> Capture Handshake
                    </button>
                    <button class="btn btn-danger btn-sm" onclick="scannerUI.launchAttack('deauth', '${network.bssid}')">
                        <i class="fas fa-user-slash"></i> Deauth Attack
                    </button>
                </div>
            </div>
        `);
    }
    
    captureHandshake(bssid) {
        const network = this.networks.find(n => n.bssid === bssid);
        if (!network) return;
        
        // Redirect to handshake page with pre-filled data
        const params = new URLSearchParams({
            bssid: bssid,
            channel: network.channel || '6',
            ssid: network.ssid || ''
        });
        
        window.location.href = `/handshake?${params.toString()}`;
    }
    
    launchAttack(type, bssid) {
        const network = this.networks.find(n => n.bssid === bssid);
        if (!network) return;
        
        // Redirect to attacks page
        const params = new URLSearchParams({
            attack: type,
            bssid: bssid,
            channel: network.channel || '6'
        });
        
        window.location.href = `/attacks?${params.toString()}`;
    }
    
    scanComplete(data) {
        this.scanning = false;
        clearInterval(this.progressInterval);
        
        $('#start-scan-btn').prop('disabled', false);
        $('#stop-scan-btn').prop('disabled', true);
        $('#scan-status').text('Complete').removeClass('text-warning').addClass('text-success');
        $('#scan-progress-bar').css('width', '100%');
        
        toastr.success(`Scan complete: ${data.networks_found} networks found`);
        
        // Update final counts
        $('#networks-count').text(this.networks.length);
        
        // Save networks
        this.saveNetworks();
    }
    
    scanError(error) {
        this.scanning = false;
        clearInterval(this.progressInterval);
        
        $('#start-scan-btn').prop('disabled', false);
        $('#stop-scan-btn').prop('disabled', true);
        $('#scan-status').text('Error').removeClass('text-warning').addClass('text-danger');
        
        toastr.error(`Scan error: ${error}`);
    }
    
    stopScan() {
        if (!this.scanning) return;
        
        $.ajax({
            url: '/api/v1/scan/stop',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ scan_id: this.currentScanId }),
            success: (data) => {
                if (data.success) {
                    toastr.info('Scan stopped');
                    this.scanComplete({ networks_found: this.networks.length });
                }
            }
        });
    }
    
    saveNetworks() {
        try {
            const networksData = {
                timestamp: new Date().toISOString(),
                networks: this.networks
            };
            localStorage.setItem('owaisroot_networks', JSON.stringify(networksData));
        } catch (e) {
            console.error('Failed to save networks:', e);
        }
    }
    
    loadSavedNetworks() {
        try {
            const saved = localStorage.getItem('owaisroot_networks');
            if (saved) {
                const data = JSON.parse(saved);
                this.networks = data.networks || [];
                this.updateNetworkDisplay();
            }
        } catch (e) {
            console.error('Failed to load saved networks:', e);
        }
    }
    
    exportNetworks() {
        if (this.networks.length === 0) {
            toastr.warning('No networks to export');
            return;
        }
        
        const format = 'json'; // Could be made configurable
        const filename = `networks_${new Date().toISOString().slice(0, 10)}.${format}`;
        
        if (format === 'json') {
            const data = {
                export_date: new Date().toISOString(),
                networks_found: this.networks.length,
                networks: this.networks
            };
            
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            
            toastr.success(`Networks exported to ${filename}`);
        }
    }
    
    clearNetworks() {
        if (confirm('Clear all discovered networks?')) {
            this.networks = [];
            this.filteredNetworks = [];
            this.updateNetworkDisplay();
            localStorage.removeItem('owaisroot_networks');
            toastr.info('Networks cleared');
        }
    }
}

// Initialize when page loads
$(document).ready(function() {
    window.scannerUI = new WiFiScannerUI();
    
    // Connect socket
    connectSocket();
});

// Global functions for HTML onclick handlers
function startScan() {
    scannerUI.startScan();
}

function stopScan() {
    scannerUI.stopScan();
}

function applyFilters() {
    scannerUI.applyFilters();
}

function exportNetworks() {
    scannerUI.exportNetworks();
}

function clearNetworks() {
    scannerUI.clearNetworks();
}

function refreshNetworks() {
    scannerUI.loadAdapters();
    toastr.info('Refreshing adapter list...');
}