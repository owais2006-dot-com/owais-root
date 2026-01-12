// attacks.js - Advanced Attacks Page JavaScript

class AttacksManager {
    constructor() {
        this.activeAttacks = {};
        this.networks = [];
        this.adapters = [];
        
        this.init();
    }
    
    init() {
        this.loadNetworks();
        this.loadAdapters();
        this.setupEventListeners();
        this.setupSocketListeners();
        this.updateStatus();
        
        // Refresh every 10 seconds
        setInterval(() => {
            this.loadNetworks();
            this.updateActiveAttacks();
        }, 10000);
    }
    
    loadNetworks() {
        fetch('/api/v1/networks')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.networks = data.networks;
                    this.updateNetworkSelects();
                }
            })
            .catch(error => console.error('Error loading networks:', error));
    }
    
    loadAdapters() {
        fetch('/api/v1/adapters')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.adapters = data.adapters;
                    this.updateAdapterSelects();
                }
            })
            .catch(error => console.error('Error loading adapters:', error));
    }
    
    updateNetworkSelects() {
        const selects = ['deauth-network', 'pmkid-network', 'wps-network'];
        selects.forEach(selectId => {
            const select = document.getElementById(selectId);
            if (select) {
                // Clear existing options except first
                while (select.options.length > 1) {
                    select.remove(1);
                }
                
                // Add network options
                this.networks.forEach(network => {
                    if (network.ssid && network.bssid) {
                        const option = document.createElement('option');
                        option.value = network.bssid;
                        option.textContent = `${network.ssid} (${network.bssid}) - Ch ${network.channel || '?'}`;
                        option.dataset.channel = network.channel || 6;
                        select.appendChild(option);
                    }
                });
            }
        });
    }
    
    updateAdapterSelects() {
        const selects = ['deauth-adapter', 'beacon-adapter', 'pmkid-adapter', 'evil-adapter', 'wps-adapter'];
        selects.forEach(selectId => {
            const select = document.getElementById(selectId);
            if (select) {
                // Clear existing options
                select.innerHTML = '';
                
                // Add adapter options
                this.adapters.forEach(adapter => {
                    const option = document.createElement('option');
                    option.value = adapter.interface || adapter;
                    option.textContent = adapter.interface || adapter;
                    if (adapter.current_monitor) {
                        option.textContent += ' (Monitor)';
                        option.selected = true;
                    }
                    select.appendChild(option);
                });
            }
        });
    }
    
    setupEventListeners() {
        // Deauth Attack
        document.getElementById('start-deauth').addEventListener('click', () => {
            this.startDeauthAttack();
        });
        
        // Beacon Flood
        document.getElementById('start-beacon').addEventListener('click', () => {
            this.startBeaconFlood();
        });
        
        // PMKID Attack
        document.getElementById('start-pmkid').addEventListener('click', () => {
            this.startPmkidAttack();
        });
        
        // Evil Twin
        document.getElementById('start-evil').addEventListener('click', () => {
            this.startEvilTwin();
        });
        
        // WPS Attack
        document.getElementById('start-wps').addEventListener('click', () => {
            this.startWpsAttack();
        });
        
        // Attack Controls
        document.getElementById('refresh-attacks').addEventListener('click', () => {
            this.updateActiveAttacks();
        });
        
        document.getElementById('stop-all-attacks').addEventListener('click', () => {
            this.stopAllAttacks();
        });
        
        document.getElementById('refresh-status').addEventListener('click', () => {
            this.updateStatus();
        });
        
        // Network selection updates channel
        ['deauth-network', 'pmkid-network', 'wps-network'].forEach(id => {
            document.getElementById(id).addEventListener('change', (e) => {
                const selectedOption = e.target.options[e.target.selectedIndex];
                const channel = selectedOption.dataset.channel;
                const attackType = id.split('-')[0];
                const channelInput = document.getElementById(`${attackType}-channel`);
                if (channelInput && channel) {
                    channelInput.value = channel;
                }
            });
        });
    }
    
    setupSocketListeners() {
        socket.on('attack_started', (data) => {
            this.addActiveAttack(data.attack_id, data);
            this.showNotification(`Attack started: ${data.attack_type}`, 'info');
        });
        
        socket.on('attack_progress', (data) => {
            this.updateAttackProgress(data.attack_id, data.progress, data.message);
        });
        
        socket.on('attack_completed', (data) => {
            this.updateAttackResult(data.attack_id, data.success, data.message);
            if (data.success) {
                this.showNotification(`Attack completed successfully: ${data.attack_type}`, 'success');
            } else {
                this.showNotification(`Attack failed: ${data.message}`, 'error');
            }
        });
        
        socket.on('attack_stopped', (data) => {
            this.removeActiveAttack(data.attack_id);
            this.showNotification(`Attack stopped: ${data.attack_id}`, 'warning');
        });
        
        socket.on('active_attacks', (data) => {
            this.updateActiveAttacksList(data.attacks);
        });
        
        socket.on('system_status_update', (data) => {
            this.updateSystemStatus(data);
        });
    }
    
    startDeauthAttack() {
        const bssid = document.getElementById('deauth-network').value;
        const adapter = document.getElementById('deauth-adapter').value;
        const count = document.getElementById('deauth-count').value;
        const channel = document.getElementById('deauth-channel').value;
        const client = document.getElementById('deauth-client').value;
        
        if (!bssid) {
            this.showNotification('Please select a target network', 'error');
            return;
        }
        
        const attackData = {
            attack_type: 'deauth',
            bssid: bssid,
            adapter: adapter,
            count: parseInt(count),
            channel: parseInt(channel),
            client_mac: client || undefined
        };
        
        // Show progress
        const progressId = 'deauth';
        this.showAttackProgress(progressId);
        
        // Start via API
        fetch('/api/v1/attack/deauth', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(attackData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('Deauth attack started', 'success');
            } else {
                this.hideAttackProgress(progressId);
                this.showNotification(data.error || 'Failed to start attack', 'error');
            }
        })
        .catch(error => {
            this.hideAttackProgress(progressId);
            this.showNotification('Network error: ' + error.message, 'error');
        });
    }
    
    startBeaconFlood() {
        const ssids = document.getElementById('beacon-ssids').value;
        const adapter = document.getElementById('beacon-adapter').value;
        const count = document.getElementById('beacon-count').value;
        const channel = document.getElementById('beacon-channel').value;
        
        if (!ssids.trim()) {
            this.showNotification('Please enter SSIDs', 'error');
            return;
        }
        
        const attackData = {
            attack_type: 'beacon_flood',
            adapter: adapter,
            count: parseInt(count),
            channel: parseInt(channel),
            ssid_list: ssids.split(',').map(s => s.trim()).filter(s => s)
        };
        
        // Show progress
        const progressId = 'beacon';
        this.showAttackProgress(progressId);
        
        // Start via API
        fetch('/api/v1/attack/beacon_flood', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(attackData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('Beacon flood started', 'success');
            } else {
                this.hideAttackProgress(progressId);
                this.showNotification(data.error || 'Failed to start attack', 'error');
            }
        })
        .catch(error => {
            this.hideAttackProgress(progressId);
            this.showNotification('Network error: ' + error.message, 'error');
        });
    }
    
    startPmkidAttack() {
        const bssid = document.getElementById('pmkid-network').value;
        const adapter = document.getElementById('pmkid-adapter').value;
        const channel = document.getElementById('pmkid-channel').value;
        
        if (!bssid) {
            this.showNotification('Please select a target network', 'error');
            return;
        }
        
        const attackData = {
            attack_type: 'pmkid',
            bssid: bssid,
            adapter: adapter,
            channel: parseInt(channel)
        };
        
        // Show progress
        const progressId = 'pmkid';
        this.showAttackProgress(progressId);
        
        // Start via API
        fetch('/api/v1/attack/pmkid', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(attackData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('PMKID capture started', 'success');
            } else {
                this.hideAttackProgress(progressId);
                this.showNotification(data.error || 'Failed to start attack', 'error');
            }
        })
        .catch(error => {
            this.hideAttackProgress(progressId);
            this.showNotification('Network error: ' + error.message, 'error');
        });
    }
    
    startEvilTwin() {
        const ssid = document.getElementById('evil-ssid').value;
        const adapter = document.getElementById('evil-adapter').value;
        const channel = document.getElementById('evil-channel').value;
        const portal = document.getElementById('evil-portal').value;
        
        if (!ssid.trim()) {
            this.showNotification('Please enter SSID', 'error');
            return;
        }
        
        const attackData = {
            attack_type: 'evil_twin',
            ssid: ssid,
            adapter: adapter,
            channel: parseInt(channel),
            portal_type: portal
        };
        
        // Show progress
        const progressId = 'evil';
        this.showAttackProgress(progressId);
        
        // Start via API
        fetch('/api/v1/attack/evil_twin', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(attackData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('Evil Twin attack started', 'success');
            } else {
                this.hideAttackProgress(progressId);
                this.showNotification(data.error || 'Failed to start attack', 'error');
            }
        })
        .catch(error => {
            this.hideAttackProgress(progressId);
            this.showNotification('Network error: ' + error.message, 'error');
        });
    }
    
    startWpsAttack() {
        const bssid = document.getElementById('wps-network').value;
        const adapter = document.getElementById('wps-adapter').value;
        const channel = document.getElementById('wps-channel').value;
        const method = document.getElementById('wps-method').value;
        
        if (!bssid) {
            this.showNotification('Please select a target network', 'error');
            return;
        }
        
        const attackData = {
            attack_type: 'wps',
            bssid: bssid,
            adapter: adapter,
            channel: parseInt(channel),
            method: method
        };
        
        // Show progress
        const progressId = 'wps';
        this.showAttackProgress(progressId);
        
        // Start via API
        fetch('/api/v1/attack/wps', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(attackData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('WPS attack started', 'success');
            } else {
                this.hideAttackProgress(progressId);
                this.showNotification(data.error || 'Failed to start attack', 'error');
            }
        })
        .catch(error => {
            this.hideAttackProgress(progressId);
            this.showNotification('Network error: ' + error.message, 'error');
        });
    }
    
    showAttackProgress(attackType) {
        const progressContainer = document.getElementById(`${attackType}-progress`);
        const progressFill = document.getElementById(`${attackType}-progress-fill`);
        const statusText = document.getElementById(`${attackType}-status`);
        
        if (progressContainer) {
            progressContainer.style.display = 'block';
            progressFill.style.width = '0%';
            statusText.textContent = 'Starting...';
        }
    }
    
    hideAttackProgress(attackType) {
        const progressContainer = document.getElementById(`${attackType}-progress`);
        if (progressContainer) {
            progressContainer.style.display = 'none';
        }
    }
    
    updateAttackProgress(attackId, progress, message) {
        const attackElement = document.querySelector(`.attack-item[data-id="${attackId}"]`);
        if (attackElement) {
            const progressBar = attackElement.querySelector('.attack-progress-fill');
            const status = attackElement.querySelector('.attack-status');
            
            if (progressBar) progressBar.style.width = `${progress}%`;
            if (status) status.textContent = message;
        }
    }
    
    addActiveAttack(attackId, data) {
        this.activeAttacks[attackId] = {
            id: attackId,
            type: data.attack_type,
            target: data.target || data.bssid || data.ssid,
            startTime: new Date(),
            progress: 0,
            status: 'running'
        };
        
        this.updateActiveAttacksList();
    }
    
    updateAttackResult(attackId, success, message) {
        if (this.activeAttacks[attackId]) {
            this.activeAttacks[attackId].status = success ? 'completed' : 'failed';
            this.activeAttacks[attackId].endTime = new Date();
            this.activeAttacks[attackId].result = message;
            
            // Remove after 5 seconds
            setTimeout(() => {
                this.removeActiveAttack(attackId);
            }, 5000);
        }
        
        this.updateActiveAttacksList();
    }
    
    removeActiveAttack(attackId) {
        delete this.activeAttacks[attackId];
        this.updateActiveAttacksList();
    }
    
    updateActiveAttacksList() {
        const container = document.getElementById('active-attacks');
        const attacks = Object.values(this.activeAttacks);
        
        if (attacks.length === 0) {
            container.innerHTML = '<div class="no-attacks"><p>No active attacks</p></div>';
        } else {
            container.innerHTML = attacks.map(attack => `
                <div class="attack-item" data-id="${attack.id}">
                    <div class="attack-header">
                        <span class="attack-type ${attack.type}">${this.getAttackIcon(attack.type)} ${attack.type}</span>
                        <span class="attack-target">${attack.target}</span>
                    </div>
                    <div class="attack-body">
                        <div class="attack-progress">
                            <div class="attack-progress-bar">
                                <div class="attack-progress-fill" style="width: ${attack.progress}%"></div>
                            </div>
                            <span class="attack-status">${attack.status}</span>
                        </div>
                        <div class="attack-time">
                            Started: ${attack.startTime.toLocaleTimeString()}
                            ${attack.endTime ? `<br>Ended: ${attack.endTime.toLocaleTimeString()}` : ''}
                        </div>
                        ${attack.result ? `<div class="attack-result">${attack.result}</div>` : ''}
                    </div>
                    <button class="btn-stop-attack" data-id="${attack.id}">Stop</button>
                </div>
            `).join('');
            
            // Add stop button listeners
            document.querySelectorAll('.btn-stop-attack').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const attackId = e.target.dataset.id;
                    this.stopAttack(attackId);
                });
            });
        }
        
        // Update stats
        this.updateStats(attacks);
    }
    
    updateStats(attacks) {
        const total = attacks.length;
        const successful = attacks.filter(a => a.status === 'completed').length;
        const failed = attacks.filter(a => a.status === 'failed').length;
        const active = attacks.filter(a => a.status === 'running').length;
        
        document.getElementById('stat-total').textContent = total;
        document.getElementById('stat-success').textContent = successful;
        document.getElementById('stat-failed').textContent = failed;
        document.getElementById('stat-active').textContent = active;
    }
    
    getAttackIcon(type) {
        const icons = {
            'deauth': '🔄',
            'beacon_flood': '📡',
            'pmkid': '🔑',
            'evil_twin': '👥',
            'wps': '🔓',
            'handshake_capture': '🤝',
            'crack': '🔨'
        };
        return icons[type] || '⚡';
    }
    
    stopAttack(attackId) {
        fetch('/api/v1/attack/stop', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({attack_id: attackId})
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.removeActiveAttack(attackId);
                this.showNotification(`Attack ${attackId} stopped`, 'success');
            }
        });
    }
    
    stopAllAttacks() {
        Object.keys(this.activeAttacks).forEach(attackId => {
            this.stopAttack(attackId);
        });
    }
    
    updateActiveAttacks() {
        fetch('/api/v1/attack/active')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.updateActiveAttacksList();
                }
            });
        
        fetch('/api/v1/attack/stats')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.updateStats(data.stats);
                }
            });
    }
    
    updateStatus() {
        fetch('/api/v1/system/status')
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('status-monitor').textContent = data.monitor_interface || 'Not active';
                    document.getElementById('status-root').textContent = data.root_user ? '✓ Yes' : '✗ No';
                    document.getElementById('status-root').className = data.root_user ? 'success' : 'error';
                    document.getElementById('status-adapter').textContent = data.monitor_active ? 'Active' : 'Inactive';
                    document.getElementById('status-adapter').className = data.monitor_active ? 'success' : 'error';
                }
            });
    }
    
    updateSystemStatus(data) {
        // Update system status from socket
        document.getElementById('status-monitor').textContent = data.owais_root?.adapter || 'Unknown';
    }
    
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <span class="notification-message">${message}</span>
            <button class="notification-close">&times;</button>
        `;
        
        // Add to page
        document.body.appendChild(notification);
        
        // Remove on close
        notification.querySelector('.notification-close').addEventListener('click', () => {
            notification.remove();
        });
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.attacksManager = new AttacksManager();
});
