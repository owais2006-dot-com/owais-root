// web/static/js/handshake.js
/**
 * Handshake Capture for OWAIS-ROOT
 */

class HandshakeCaptureUI {
    constructor() {
        this.capturing = false;
        this.currentCapture = null;
        this.handshakes = [];
        this.clients = [];
        this.init();
    }
    
    init() {
        this.loadAdapters();
        this.loadNetworks();
        this.loadHandshakes();
        this.setupEventListeners();
        
        // Check URL parameters for pre-filled data
        this.checkUrlParams();
    }
    
    setupEventListeners() {
        $('#capture-method').change(() => {
            this.updateCaptureMethod();
        });
        
        $('#target-network').change(() => {
            this.updateNetworkInfo();
        });
        
        // Auto-refresh handshakes every 30 seconds
        setInterval(() => this.loadHandshakes(), 30000);
    }
    
    checkUrlParams() {
        const params = new URLSearchParams(window.location.search);
        const bssid = params.get('bssid');
        const channel = params.get('channel');
        const ssid = params.get('ssid');
        
        if (bssid) {
            setTimeout(() => {
                $('#target-network').val(bssid).trigger('change');
                if (channel) $('#capture-channel').val(channel);
                if (ssid) $('#target-ssid').val(ssid);
            }, 1000);
        }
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
        const select = $('#handshake-adapter');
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
    
    loadNetworks() {
        // Load saved networks from localStorage
        try {
            const saved = localStorage.getItem('owaisroot_networks');
            if (saved) {
                const data = JSON.parse(saved);
                this.updateNetworkSelect(data.networks);
            }
        } catch (e) {
            console.error('Failed to load networks:', e);
        }
        
        // Also try to get from API
        $.ajax({
            url: '/api/v1/networks',
            method: 'GET',
            success: (data) => {
                if (data.success && data.networks.length > 0) {
                    this.updateNetworkSelect(data.networks);
                }
            }
        });
    }
    
    updateNetworkSelect(networks) {
        const select = $('#target-network');
        const currentValue = select.val();
        
        // Filter for WPA/WPA2 networks
        const wpaNetworks = networks.filter(n => 
            n.encryption && (n.encryption.includes('WPA') || n.encryption.includes('WPA2'))
        );
        
        select.empty();
        select.append('<option value="">Select a network...</option>');
        
        wpaNetworks.forEach(network => {
            const ssid = network.ssid || '<Hidden>';
            const option = `<option value="${network.bssid}">${ssid} (${network.bssid})</option>`;
            select.append(option);
        });
        
        // Restore previous selection if still valid
        if (currentValue) {
            select.val(currentValue);
        }
    }
    
    updateNetworkInfo() {
        const bssid = $('#target-network').val();
        if (!bssid) {
            $('#network-info').html('<p class="text-center text-muted">Select a network to view details</p>');
            return;
        }
        
        // Try to get network details from localStorage
        try {
            const saved = localStorage.getItem('owaisroot_networks');
            if (saved) {
                const data = JSON.parse(saved);
                const network = data.networks.find(n => n.bssid === bssid);
                if (network) {
                    this.displayNetworkInfo(network);
                    return;
                }
            }
        } catch (e) {
            console.error('Failed to load network details:', e);
        }
        
        // Fallback to API
        $.ajax({
            url: `/api/v1/networks/${bssid}`,
            method: 'GET',
            success: (data) => {
                if (data.success && data.details.length > 0) {
                    this.displayNetworkInfo(data.details[0]);
                }
            }
        });
    }
    
    displayNetworkInfo(network) {
        const signal = network.signal || -100;
        const signalClass = signal >= -50 ? 'success' : signal >= -70 ? 'warning' : 'danger';
        const security = network.encryption || 'Unknown';
        
        $('#network-info').html(`
            <div class="network-summary">
                <h6>${network.ssid || '<Hidden Network>'}</h6>
                <div class="summary-details">
                    <div><strong>BSSID:</strong> <code>${network.bssid}</code></div>
                    <div><strong>Channel:</strong> ${network.channel || 'Auto'}</div>
                    <div><strong>Signal:</strong> <span class="badge badge-${signalClass}">${signal} dBm</span></div>
                    <div><strong>Security:</strong> ${security}</div>
                    <div><strong>WPS:</strong> ${network.wps ? 'Enabled' : 'Disabled'}</div>
                </div>
            </div>
        `);
        
        // Auto-fill channel if available
        if (network.channel) {
            $('#capture-channel').val(network.channel);
        }
    }
    
    updateCaptureMethod() {
        const method = $('#capture-method').val();
        const deauthCount = $('#deauth-count');
        
        if (method === 'passive') {
            deauthCount.val(0).prop('disabled', true);
            toastr.info('Passive capture selected - no deauth packets will be sent');
        } else if (method === 'pmkid') {
            deauthCount.val(0).prop('disabled', true);
            toastr.info('PMKID capture selected - specialized attack for WPA3/WPA2');
        } else {
            deauthCount.prop('disabled', false);
        }
    }
    
    scanClients() {
        const bssid = $('#target-network').val();
        const adapter = $('#handshake-adapter').val();
        const channel = $('#capture-channel').val();
        
        if (!bssid || !adapter) {
            toastr.warning('Please select a network and adapter first');
            return;
        }
        
        if (!channel) {
            toastr.warning('Please specify a channel');
            return;
        }
        
        $('#clients-list').html(`
            <tr>
                <td colspan="4" class="text-center">
                    <div class="spinner"></div>
                    <p>Scanning for clients...</p>
                </td>
            </tr>
        `);
        
        $.ajax({
            url: '/api/v1/scan/clients',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({
                adapter: adapter,
                bssid: bssid,
                channel: channel,
                duration: 30
            }),
            success: (data) => {
                if (data.success) {
                    this.clients = data.clients || [];
                    this.updateClientsList();
                    toastr.success(`Found ${this.clients.length} client(s)`);
                }
            },
            error: (xhr, status, error) => {
                toastr.error('Failed to scan for clients');
                $('#clients-list').html(`
                    <tr>
                        <td colspan="4" class="text-center">Scan failed</td>
                    </tr>
                `);
            }
        });
    }
    
    updateClientsList() {
        const tbody = $('#clients-list');
        tbody.empty();
        
        if (this.clients.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="4" class="text-center">No clients detected</td>
                </tr>
            `);
            return;
        }
        
        this.clients.forEach(client => {
            const signal = client.signal || -100;
            const signalClass = signal >= -50 ? 'success' : signal >= -70 ? 'warning' : 'danger';
            
            tbody.append(`
                <tr>
                    <td><code>${client.mac}</code></td>
                    <td><span class="badge badge-${signalClass}">${signal} dBm</span></td>
                    <td>${client.packets || 0}</td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="handshakeUI.selectClient('${client.mac}')">
                            <i class="fas fa-check"></i> Select
                        </button>
                    </td>
                </tr>
            `);
        });
    }
    
    selectClient(mac) {
        $('#target-client').val(mac);
        toastr.info(`Selected client: ${mac}`);
    }
    
    startCapture() {
        if (this.capturing) {
            toastr.warning('Capture already in progress');
            return;
        }
        
        const bssid = $('#target-network').val();
        const adapter = $('#handshake-adapter').val();
        const channel = $('#capture-channel').val();
        const clientMac = $('#target-client').val();
        const deauthCount = $('#deauth-count').val();
        const method = $('#capture-method').val();
        const outputFile = $('#handshake-output').val();
        const timeout = $('#capture-timeout').val();
        
        if (!bssid) {
            toastr.warning('Please select a target network');
            return;
        }
        
        if (!adapter) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        if (!channel) {
            toastr.warning('Please specify a channel');
            return;
        }
        
        this.capturing = true;
        this.captureStartTime = Date.now();
        this.captureTimeout = timeout;
        
        // Update UI
        $('#start-capture-btn').prop('disabled', true);
        $('#stop-capture-btn').prop('disabled', false);
        $('#capture-status').text('Starting capture...').removeClass('text-success').addClass('text-warning');
        $('#handshake-status').text('Searching...');
        
        // Reset progress
        $('#capture-progress').css('width', '0%');
        $('#capture-duration').text('00:00');
        $('#capture-packets').text('0');
        
        // Prepare capture data
        const captureData = {
            adapter: adapter,
            bssid: bssid,
            channel: channel,
            client_mac: clientMac || null,
            deauth_packets: parseInt(deauthCount),
            method: method,
            output_file: outputFile,
            timeout: parseInt(timeout)
        };
        
        // Start capture via API
        $.ajax({
            url: '/api/v1/handshake/capture',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify(captureData),
            success: (data) => {
                if (data.success) {
                    this.currentCapture = data.capture_id;
                    toastr.success(`Capture started: ${data.message}`);
                    
                    // Start progress monitoring
                    this.monitorCaptureProgress();
                    
                    // Listen for capture events
                    socketManager.on('handshake_started', (captureData) => {
                        if (captureData.capture_id === this.currentCapture) {
                            $('#capture-status').text('Capture in progress');
                        }
                    });
                    
                    socketManager.on('handshake_progress', (data) => {
                        if (data.capture_id === this.currentCapture) {
                            $('#capture-progress').css('width', `${data.progress}%`);
                            $('#handshake-status').text(data.status || 'Searching...');
                        }
                    });
                    
                    socketManager.on('handshake_captured', (data) => {
                        if (data.capture_id === this.currentCapture) {
                            $('#handshake-status').html('<span class="text-success">Captured!</span>');
                            toastr.success('Handshake captured successfully!');
                        }
                    });
                    
                    socketManager.on('handshake_complete', (data) => {
                        if (data.capture_id === this.currentCapture) {
                            this.captureComplete(data);
                        }
                    });
                    
                    socketManager.on('handshake_error', (data) => {
                        if (data.capture_id === this.currentCapture) {
                            this.captureError(data.error);
                        }
                    });
                }
            },
            error: (xhr, status, error) => {
                toastr.error(`Failed to start capture: ${error}`);
                this.capturing = false;
                $('#start-capture-btn').prop('disabled', false);
                $('#stop-capture-btn').prop('disabled', true);
            }
        });
    }
    
    monitorCaptureProgress() {
        const updateProgress = () => {
            if (!this.capturing) return;
            
            const elapsed = Math.floor((Date.now() - this.captureStartTime) / 1000);
            const progress = Math.min((elapsed / this.captureTimeout) * 100, 100);
            
            $('#capture-progress').css('width', `${progress}%`);
            
            // Format duration
            const minutes = Math.floor(elapsed / 60);
            const seconds = elapsed % 60;
            $('#capture-duration').text(`${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`);
            
            if (elapsed >= this.captureTimeout) {
                clearInterval(this.captureInterval);
                $('#capture-status').text('Timeout reached');
            }
        };
        
        this.captureInterval = setInterval(updateProgress, 1000);
    }
    
    captureComplete(data) {
        this.capturing = false;
        clearInterval(this.captureInterval);
        
        $('#start-capture-btn').prop('disabled', false);
        $('#stop-capture-btn').prop('disabled', true);
        
        if (data.success) {
            $('#capture-status').html('<span class="text-success">Success!</span>');
            $('#handshake-status').html('<span class="text-success">Valid handshake</span>');
            $('#capture-progress').css('width', '100%');
            
            toastr.success('Handshake capture completed successfully!');
            
            // Load handshakes to show the new one
            this.loadHandshakes();
        } else {
            $('#capture-status').html('<span class="text-danger">Failed</span>');
            toastr.warning('Handshake capture failed');
        }
    }
    
    captureError(error) {
        this.capturing = false;
        clearInterval(this.captureInterval);
        
        $('#start-capture-btn').prop('disabled', false);
        $('#stop-capture-btn').prop('disabled', true);
        $('#capture-status').html('<span class="text-danger">Error</span>');
        
        toastr.error(`Capture error: ${error}`);
    }
    
    stopCapture() {
        if (!this.capturing) return;
        
        $.ajax({
            url: '/api/v1/handshake/stop',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ capture_id: this.currentCapture }),
            success: (data) => {
                if (data.success) {
                    toastr.info('Capture stopped');
                    this.captureComplete({ success: false, message: 'Stopped by user' });
                }
            }
        });
    }
    
    verifyHandshake() {
        const file = $('#handshake-output').val();
        const bssid = $('#target-network').val();
        
        if (!file) {
            toastr.warning('Please specify a handshake file');
            return;
        }
        
        $.ajax({
            url: '/api/v1/handshake/verify',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ file: file, bssid: bssid }),
            success: (data) => {
                if (data.success) {
                    if (data.valid) {
                        toastr.success('Handshake is valid and contains 4-way handshake');
                        $('#handshake-status').html('<span class="text-success">Valid</span>');
                    } else {
                        toastr.warning('Handshake is invalid or missing 4-way handshake');
                        $('#handshake-status').html('<span class="text-warning">Invalid</span>');
                    }
                }
            }
        });
    }
    
    loadHandshakes() {
        $.ajax({
            url: '/api/v1/handshake/list',
            method: 'GET',
            success: (data) => {
                if (data.success) {
                    this.handshakes = data.handshakes;
                    this.updateHandshakesList();
                }
            }
        });
    }
    
    updateHandshakesList() {
        const tbody = $('#handshakes-list');
        tbody.empty();
        
        if (this.handshakes.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="6" class="text-center">No handshakes captured yet</td>
                </tr>
            `);
            return;
        }
        
        // Sort by date (newest first)
        this.handshakes.sort((a, b) => new Date(b.date) - new Date(a.date));
        
        this.handshakes.forEach(handshake => {
            const date = new Date(handshake.date);
            const status = handshake.valid ? 
                '<span class="badge badge-success">Valid</span>' : 
                '<span class="badge badge-warning">Unknown</span>';
            
            tbody.append(`
                <tr>
                    <td><code>${handshake.filename}</code></td>
                    <td><code>${handshake.bssid || 'Unknown'}</code></td>
                    <td>${handshake.ssid || '<Hidden>'}</td>
                    <td>${date.toLocaleString()}</td>
                    <td>${status}</td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="handshakeUI.verifyHandshakeFile('${handshake.filename}')">
                            <i class="fas fa-check"></i>
                        </button>
                        <button class="btn btn-sm btn-warning" onclick="handshakeUI.crackHandshake('${handshake.filename}')">
                            <i class="fas fa-hammer"></i>
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="handshakeUI.deleteHandshake('${handshake.filename}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `);
        });
    }
    
    verifyHandshakeFile(filename) {
        $.ajax({
            url: '/api/v1/handshake/verify',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ file: filename }),
            success: (data) => {
                if (data.success) {
                    if (data.valid) {
                        toastr.success(`${filename}: Valid handshake`);
                    } else {
                        toastr.warning(`${filename}: Invalid or no handshake found`);
                    }
                }
            }
        });
    }
    
    crackHandshake(filename) {
        // Redirect to cracking page with handshake pre-selected
        window.location.href = `/cracking?handshake=${encodeURIComponent(filename)}`;
    }
    
    deleteHandshake(filename) {
        if (confirm(`Delete handshake file: ${filename}?`)) {
            $.ajax({
                url: `/api/v1/handshake/delete/${encodeURIComponent(filename)}`,
                method: 'DELETE',
                success: (data) => {
                    if (data.success) {
                        toastr.success('Handshake deleted');
                        this.loadHandshakes();
                    }
                }
            });
        }
    }
    
    convertHashcat() {
        const file = $('#handshake-output').val();
        if (!file) {
            toastr.warning('Please specify a handshake file');
            return;
        }
        
        $.ajax({
            url: '/api/v1/handshake/convert',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ file: file, format: 'hashcat' }),
            success: (data) => {
                if (data.success) {
                    toastr.success(`Converted to Hashcat format: ${data.output_file}`);
                }
            }
        });
    }
    
    exportHandshake() {
        const file = $('#handshake-output').val();
        if (!file) {
            toastr.warning('Please specify a handshake file');
            return;
        }
        
        // Simple file download
        const a = document.createElement('a');
        a.href = `/api/v1/handshake/download/${encodeURIComponent(file)}`;
        a.download = file;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    }
}

// Initialize when page loads
$(document).ready(function() {
    window.handshakeUI = new HandshakeCaptureUI();
    
    // Connect socket
    connectSocket();
});

// Global functions for HTML onclick handlers
function startCapture() {
    handshakeUI.startCapture();
}

function stopCapture() {
    handshakeUI.stopCapture();
}

function verifyHandshake() {
    handshakeUI.verifyHandshake();
}

function scanClients() {
    handshakeUI.scanClients();
}

function refreshHandshakes() {
    handshakeUI.loadHandshakes();
}

function refreshNetworks() {
    handshakeUI.loadNetworks();
}

function convertHashcat() {
    handshakeUI.convertHashcat();
}

function exportHandshake() {
    handshakeUI.exportHandshake();
}

function batchConvert() {
    toastr.info('Batch conversion feature coming soon');
}

function cleanHandshakes() {
    toastr.info('Clean invalid handshakes feature coming soon');
}

function uploadHandshake() {
    toastr.info('Handshake upload feature coming soon');
}