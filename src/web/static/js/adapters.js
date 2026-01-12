// web/static/js/adapters.js
/**
 * Adapter management for OWAIS-ROOT
 */

class AdapterManagerUI {
    constructor() {
        this.currentAdapter = null;
        this.adapters = [];
        this.init();
    }
    
    init() {
        this.loadAdapters();
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        $('#selected-adapter').change(() => {
            this.selectAdapter($('#selected-adapter').val());
        });
        
        $('#attack-type').change(() => {
            this.updateAttackConfig();
        });
        
        // Auto-refresh every 30 seconds
        setInterval(() => this.loadAdapters(), 30000);
    }
    
    loadAdapters() {
        $.ajax({
            url: '/api/v1/adapters',
            method: 'GET',
            success: (data) => {
                if (data.success) {
                    this.adapters = data.adapters;
                    this.updateAdaptersList(data.adapters);
                    this.updateAdapterSelect(data.adapters);
                }
            },
            error: (xhr, status, error) => {
                console.error('Failed to load adapters:', error);
                toastr.error('Failed to load adapters');
            }
        });
    }
    
    updateAdaptersList(adapters) {
        const tbody = $('#adapters-list');
        tbody.empty();
        
        if (adapters.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="7" class="text-center">No wireless adapters found</td>
                </tr>
            `);
            return;
        }
        
        adapters.forEach(adapter => {
            const statusClass = adapter.state === 'up' ? 'success' : 'danger';
            const modeClass = adapter.mode === 'monitor' ? 'warning' : 'info';
            
            tbody.append(`
                <tr data-interface="${adapter.interface}">
                    <td><strong>${adapter.interface}</strong></td>
                    <td>${adapter.driver || 'Unknown'}</td>
                    <td>${adapter.chipset || 'Unknown'}</td>
                    <td><code>${adapter.mac_address}</code></td>
                    <td><span class="badge badge-${modeClass}">${adapter.mode}</span></td>
                    <td><span class="badge badge-${statusClass}">${adapter.state}</span></td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="adapterManager.selectAdapter('${adapter.interface}')">
                            <i class="fas fa-info"></i>
                        </button>
                        <button class="btn btn-sm btn-warning" onclick="adapterManager.setMode('${adapter.interface}', 'monitor')">
                            <i class="fas fa-eye"></i>
                        </button>
                        <button class="btn btn-sm btn-success" onclick="adapterManager.setMode('${adapter.interface}', 'managed')">
                            <i class="fas fa-network-wired"></i>
                        </button>
                    </td>
                </tr>
            `);
        });
    }
    
    updateAdapterSelect(adapters) {
        const select = $('#selected-adapter');
        select.empty();
        select.append('<option value="">-- Select Adapter --</option>');
        
        adapters.forEach(adapter => {
            select.append(`<option value="${adapter.interface}">${adapter.interface} (${adapter.driver})</option>`);
        });
        
        // Also update other adapter selects on the page
        $('.adapter-select').each(function() {
            if ($(this).attr('id') !== 'selected-adapter') {
                $(this).empty();
                adapters.forEach(adapter => {
                    $(this).append(`<option value="${adapter.interface}">${adapter.interface}</option>`);
                });
            }
        });
    }
    
    selectAdapter(interface) {
        if (!interface) {
            $('#adapter-details').html('<p class="text-center text-muted">Select an adapter to view details</p>');
            return;
        }
        
        const adapter = this.adapters.find(a => a.interface === interface);
        if (!adapter) return;
        
        this.currentAdapter = adapter;
        
        // Update adapter details
        $('#adapter-details').html(`
            <div class="adapter-detail">
                <h5>${adapter.interface}</h5>
                <div class="detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">Driver:</span>
                        <span class="detail-value">${adapter.driver || 'Unknown'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Chipset:</span>
                        <span class="detail-value">${adapter.chipset || 'Unknown'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">MAC Address:</span>
                        <span class="detail-value"><code>${adapter.mac_address}</code></span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Mode:</span>
                        <span class="detail-value badge badge-${adapter.mode === 'monitor' ? 'warning' : 'info'}">${adapter.mode}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">State:</span>
                        <span class="detail-value badge badge-${adapter.state === 'up' ? 'success' : 'danger'}">${adapter.state}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Monitor Capable:</span>
                        <span class="detail-value">${adapter.monitor_capable ? 'Yes' : 'No'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Injection Capable:</span>
                        <span class="detail-value">${adapter.injection_capable ? 'Yes' : 'No'}</span>
                    </div>
                </div>
            </div>
        `);
        
        // Update capabilities
        this.updateCapabilities(adapter);
    }
    
    updateCapabilities(adapter) {
        let capabilities = '<div class="capabilities-grid">';
        
        if (adapter.capabilities && adapter.capabilities.length > 0) {
            adapter.capabilities.forEach(cap => {
                capabilities += `
                    <div class="capability-item">
                        <i class="fas fa-check text-success"></i>
                        <span>${cap}</span>
                    </div>
                `;
            });
        } else {
            capabilities = '<p class="text-center text-muted">No capability information available</p>';
        }
        
        capabilities += '</div>';
        $('#capabilities-list').html(capabilities);
    }
    
    setMode(interface, mode) {
        if (!interface) {
            toastr.warning('Please select an adapter first');
            return;
        }
        
        $.ajax({
            url: `/api/v1/adapters/${interface}/mode`,
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ mode: mode }),
            success: (data) => {
                if (data.success) {
                    toastr.success(`Adapter ${interface} set to ${mode} mode`);
                    this.loadAdapters();
                } else {
                    toastr.error(`Failed to set mode: ${data.message}`);
                }
            },
            error: (xhr, status, error) => {
                toastr.error(`Failed to set adapter mode: ${error}`);
            }
        });
    }
    
    setChannel(interface, channel) {
        if (!interface) {
            toastr.warning('Please select an adapter first');
            return;
        }
        
        $.ajax({
            url: `/api/v1/adapters/${interface}/channel`,
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ channel: channel }),
            success: (data) => {
                if (data.success) {
                    toastr.success(`Adapter ${interface} set to channel ${channel}`);
                } else {
                    toastr.error(`Failed to set channel: ${data.message}`);
                }
            },
            error: (xhr, status, error) => {
                toastr.error(`Failed to set channel: ${error}`);
            }
        });
    }
    
    applyAdapterSettings() {
        const interface = $('#selected-adapter').val();
        const mode = $('#adapter-mode').val();
        const channel = $('#adapter-channel').val();
        const txpower = $('#adapter-txpower').val();
        
        if (!interface) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        // Set mode
        if (mode) {
            this.setMode(interface, mode);
        }
        
        // Set channel
        if (channel) {
            this.setChannel(interface, channel);
        }
        
        // Note: TX power setting would require additional API endpoint
        if (txpower) {
            toastr.info('TX power setting requires additional configuration');
        }
    }
    
    enableMonitorMode() {
        const interface = $('#selected-adapter').val();
        if (!interface) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        this.setMode(interface, 'monitor');
    }
    
    disableMonitorMode() {
        const interface = $('#selected-adapter').val();
        if (!interface) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        this.setMode(interface, 'managed');
    }
    
    restartNetworkManager() {
        $.ajax({
            url: '/api/v1/system/restart',
            method: 'POST',
            data: JSON.stringify({ service: 'network' }),
            contentType: 'application/json',
            success: (data) => {
                if (data.success) {
                    toastr.success('Network manager restarted');
                }
            },
            error: (xhr, status, error) => {
                toastr.error('Failed to restart network manager');
            }
        });
    }
    
    restartAdapter() {
        const interface = $('#selected-adapter').val();
        if (!interface) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        $.ajax({
            url: `/api/v1/adapters/${interface}/restart`,
            method: 'POST',
            success: (data) => {
                if (data.success) {
                    toastr.success(`Adapter ${interface} restarted`);
                    setTimeout(() => this.loadAdapters(), 2000);
                }
            },
            error: (xhr, status, error) => {
                toastr.error('Failed to restart adapter');
            }
        });
    }
    
    resetAdapter() {
        const interface = $('#selected-adapter').val();
        if (!interface) {
            toastr.warning('Please select an adapter');
            return;
        }
        
        // Reset to managed mode
        this.setMode(interface, 'managed');
        
        // Clear form
        $('#adapter-channel').val('');
        $('#adapter-txpower').val('');
        
        toastr.info('Adapter settings reset to defaults');
    }
}

// Initialize when page loads
$(document).ready(function() {
    window.adapterManager = new AdapterManagerUI();
    
    // Connect socket
    connectSocket();
    
    // Socket event handlers for adapter updates
    socketManager.on('monitor_mode_changed', (data) => {
        toastr.info(`Monitor mode ${data.mode} on ${data.adapter}`);
        adapterManager.loadAdapters();
    });
    
    socketManager.on('adapter_status', (data) => {
        adapterManager.loadAdapters();
    });
});

// Global functions for HTML onclick handlers
function refreshAdapters() {
    adapterManager.loadAdapters();
}

function enableMonitorMode() {
    adapterManager.enableMonitorMode();
}

function disableMonitorMode() {
    adapterManager.disableMonitorMode();
}

function restartNetworkManager() {
    adapterManager.restartNetworkManager();
}

function restartAdapter() {
    adapterManager.restartAdapter();
}

function applyAdapterSettings() {
    adapterManager.applyAdapterSettings();
}

function resetAdapter() {
    adapterManager.resetAdapter();
}