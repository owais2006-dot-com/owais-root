// web/static/js/socket.js
/**
 * Socket.IO client for OWAIS-ROOT
 */

class SocketManager {
    constructor() {
        this.socket = null;
        this.connected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.eventHandlers = new Map();
        this.roomHandlers = new Map();
        this.autoReconnect = true;
    }
    
    connect() {
        if (this.socket && this.connected) {
            console.log('Socket already connected');
            return;
        }
        
        // Disconnect existing socket
        if (this.socket) {
            this.socket.disconnect();
        }
        
        // Create new socket connection
        this.socket = io({
            reconnection: false, // We'll handle reconnection manually
            timeout: 10000,
            transports: ['websocket', 'polling']
        });
        
        this.setupEventListeners();
        this.updateConnectionStatus('connecting');
        
        toastr.info('Connecting to server...');
    }
    
    setupEventListeners() {
        if (!this.socket) return;
        
        // Connection events
        this.socket.on('connect', () => {
            console.log('Socket connected');
            this.connected = true;
            this.reconnectAttempts = 0;
            this.updateConnectionStatus('connected');
            toastr.success('Connected to server');
            
            // Join default room
            this.joinRoom('dashboard');
            
            // Request initial data
            this.emit('system_status');
            this.emit('get_active_attacks');
        });
        
        this.socket.on('disconnect', (reason) => {
            console.log('Socket disconnected:', reason);
            this.connected = false;
            this.updateConnectionStatus('disconnected');
            
            if (reason === 'io server disconnect') {
                // Server initiated disconnect, try to reconnect
                toastr.warning('Disconnected from server');
                if (this.autoReconnect) {
                    this.scheduleReconnect();
                }
            } else {
                toastr.error('Connection lost');
            }
        });
        
        this.socket.on('connect_error', (error) => {
            console.error('Socket connection error:', error);
            this.updateConnectionStatus('error');
            
            if (this.reconnectAttempts < this.maxReconnectAttempts) {
                this.scheduleReconnect();
            } else {
                toastr.error('Failed to connect to server');
            }
        });
        
        // System events
        this.socket.on('system_status_update', (data) => {
            this.handleEvent('system_status', data);
        });
        
        this.socket.on('system_monitor_update', (data) => {
            this.handleEvent('system_monitor', data);
        });
        
        // Scanning events
        this.socket.on('scan_started', (data) => {
            this.handleEvent('scan_started', data);
            toastr.info(`Scan started on ${data.adapter}`);
        });
        
        this.socket.on('scan_completed', (data) => {
            this.handleEvent('scan_completed', data);
            toastr.success(`Scan completed: ${data.networks_found} networks found`);
        });
        
        this.socket.on('network_batch', (data) => {
            this.handleEvent('network_batch', data);
        });
        
        this.socket.on('scan_summary', (data) => {
            this.handleEvent('scan_summary', data);
        });
        
        this.socket.on('scan_error', (data) => {
            this.handleEvent('scan_error', data);
            toastr.error(`Scan error: ${data.error}`);
        });
        
        this.socket.on('live_scan_update', (data) => {
            this.handleEvent('live_scan_update', data);
        });
        
        // Monitor mode events
        this.socket.on('monitor_mode_changed', (data) => {
            this.handleEvent('monitor_changed', data);
            const status = data.mode === 'monitor' ? 'enabled' : 'disabled';
            toastr.info(`Monitor mode ${status} on ${data.adapter}`);
        });
        
        this.socket.on('monitor_status', (data) => {
            this.handleEvent('monitor_status', data);
        });
        
        // Handshake events
        this.socket.on('handshake_started', (data) => {
            this.handleEvent('handshake_started', data);
            toastr.info(`Handshake capture started for ${data.bssid}`);
        });
        
        this.socket.on('handshake_captured', (data) => {
            this.handleEvent('handshake_captured', data);
            toastr.success(`Handshake captured for ${data.bssid}`);
        });
        
        this.socket.on('handshake_progress', (data) => {
            this.handleEvent('handshake_progress', data);
        });
        
        this.socket.on('handshake_complete', (data) => {
            this.handleEvent('handshake_complete', data);
            if (data.success) {
                toastr.success(`Handshake capture completed for ${data.bssid}`);
            } else {
                toastr.error(`Handshake capture failed for ${data.bssid}`);
            }
        });
        
        this.socket.on('handshake_error', (data) => {
            this.handleEvent('handshake_error', data);
            toastr.error(`Handshake error: ${data.error}`);
        });
        
        // Cracking events
        this.socket.on('crack_started', (data) => {
            this.handleEvent('crack_started', data);
            toastr.info(`Cracking started for ${data.handshake_file}`);
        });
        
        this.socket.on('crack_progress', (data) => {
            this.handleEvent('crack_progress', data);
        });
        
        this.socket.on('crack_complete', (data) => {
            this.handleEvent('crack_complete', data);
            if (data.success) {
                toastr.success(`Password cracked: ${data.result.password}`);
            } else {
                toastr.warning('Password not found in wordlist');
            }
        });
        
        this.socket.on('crack_error', (data) => {
            this.handleEvent('crack_error', data);
            toastr.error(`Cracking error: ${data.error}`);
        });
        
        // Attack events
        this.socket.on('attack_started', (data) => {
            this.handleEvent('attack_started', data);
            toastr.info(`${data.attack_type} attack started`);
        });
        
        this.socket.on('attack_progress', (data) => {
            this.handleEvent('attack_progress', data);
        });
        
        this.socket.on('attack_complete', (data) => {
            this.handleEvent('attack_complete', data);
            if (data.success) {
                toastr.success(`${data.attack_type} attack completed`);
            } else {
                toastr.error(`${data.attack_type} attack failed: ${data.error}`);
            }
        });
        
        this.socket.on('attack_stopped', (data) => {
            this.handleEvent('attack_stopped', data);
            toastr.info(`Attack stopped: ${data.attack_id}`);
        });
        
        // Log events
        this.socket.on('log_update', (data) => {
            this.handleEvent('log_update', data);
        });
        
        // Error events
        this.socket.on('error', (data) => {
            this.handleEvent('error', data);
            toastr.error(`Error: ${data.error}`);
        });
        
        // Room events
        this.socket.on('room_joined', (data) => {
            this.handleRoomEvent('joined', data);
        });
        
        this.socket.on('room_left', (data) => {
            this.handleRoomEvent('left', data);
        });
        
        // Ping/pong
        this.socket.on('pong', (data) => {
            this.handleEvent('pong', data);
        });
    }
    
    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('Max reconnection attempts reached');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
        
        console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
        
        setTimeout(() => {
            if (!this.connected) {
                this.connect();
            }
        }, delay);
    }
    
    updateConnectionStatus(status) {
        const element = document.getElementById('connection-status');
        if (!element) return;
        
        element.className = `status ${status}`;
        const icon = element.querySelector('i');
        
        switch(status) {
            case 'connected':
                element.innerHTML = '<i class="fas fa-circle"></i> Connected';
                element.classList.add('online');
                break;
            case 'connecting':
                element.innerHTML = '<i class="fas fa-circle"></i> Connecting...';
                element.classList.add('warning');
                break;
            case 'disconnected':
                element.innerHTML = '<i class="fas fa-circle"></i> Disconnected';
                element.classList.add('offline');
                break;
            case 'error':
                element.innerHTML = '<i class="fas fa-circle"></i> Error';
                element.classList.add('offline');
                break;
        }
    }
    
    emit(event, data = {}) {
        if (!this.socket || !this.connected) {
            console.warn('Cannot emit event: socket not connected');
            return false;
        }
        
        try {
            this.socket.emit(event, data);
            return true;
        } catch (error) {
            console.error('Error emitting event:', error);
            return false;
        }
    }
    
    on(event, handler) {
        this.eventHandlers.set(event, handler);
    }
    
    off(event) {
        this.eventHandlers.delete(event);
    }
    
    handleEvent(event, data) {
        const handler = this.eventHandlers.get(event);
        if (handler) {
            try {
                handler(data);
            } catch (error) {
                console.error(`Error in event handler for ${event}:`, error);
            }
        }
        
        // Also trigger global event
        this.triggerGlobalEvent(event, data);
    }
    
    triggerGlobalEvent(event, data) {
        const customEvent = new CustomEvent(`socket:${event}`, {
            detail: data
        });
        window.dispatchEvent(customEvent);
    }
    
    joinRoom(room) {
        if (!this.connected) return false;
        
        return this.emit('join_room', { room: room });
    }
    
    leaveRoom(room) {
        if (!this.connected) return false;
        
        return this.emit('leave_room', { room: room });
    }
    
    onRoomEvent(room, event, handler) {
        const roomKey = `${room}:${event}`;
        this.roomHandlers.set(roomKey, handler);
    }
    
    handleRoomEvent(event, data) {
        const roomKey = `${data.room}:${event}`;
        const handler = this.roomHandlers.get(roomKey);
        if (handler) {
            try {
                handler(data);
            } catch (error) {
                console.error(`Error in room event handler for ${roomKey}:`, error);
            }
        }
    }
    
    disconnect() {
        if (this.socket) {
            this.socket.disconnect();
            this.socket = null;
            this.connected = false;
            this.updateConnectionStatus('disconnected');
        }
    }
    
    isConnected() {
        return this.connected;
    }
    
    // Convenience methods for common operations
    
    startScan(adapter, duration = 10, channels = null, passive = false) {
        return this.emit('start_scan', {
            adapter: adapter,
            duration: duration,
            channels: channels,
            passive: passive
        });
    }
    
    startLiveScan(adapter, interval = 10) {
        return this.emit('start_live_scan', {
            adapter: adapter,
            interval: interval
        });
    }
    
    stopLiveScan() {
        return this.emit('stop_live_scan', {});
    }
    
    enableMonitorMode(adapter, monitorInterface = null) {
        return this.emit('enable_monitor', {
            adapter: adapter,
            monitor_interface: monitorInterface
        });
    }
    
    disableMonitorMode(adapter) {
        return this.emit('disable_monitor', {
            adapter: adapter
        });
    }
    
    startHandshakeCapture(adapter, bssid, channel, clientMac = null, outputFile = null) {
        return this.emit('start_handshake_capture', {
            adapter: adapter,
            bssid: bssid,
            channel: channel,
            client_mac: clientMac,
            output_file: outputFile
        });
    }
    
    startCracking(handshakeFile, wordlist, bssid = null, essid = null) {
        return this.emit('start_cracking', {
            handshake_file: handshakeFile,
            wordlist: wordlist,
            bssid: bssid,
            essid: essid
        });
    }
    
    startAttack(attackType, target, options = {}) {
        return this.emit('start_attack', {
            type: attackType,
            target: target,
            ...options
        });
    }
    
    stopAttack(attackId) {
        return this.emit('stop_attack', {
            attack_id: attackId
        });
    }
    
    getSystemStatus() {
        return this.emit('system_status', {});
    }
    
    startSystemMonitoring(interval = 5) {
        return this.emit('start_system_monitoring', {
            interval: interval
        });
    }
    
    ping() {
        return this.emit('ping', {});
    }
}

// Create global socket manager instance
window.socketManager = new SocketManager();

// Global event listeners for socket events
window.addEventListener('socket:system_status', (e) => {
    // Update system status display
    const data = e.detail;
    // Update UI elements with system status data
});

window.addEventListener('socket:scan_completed', (e) => {
    // Update networks display
    const data = e.detail;
    toastr.success(`Found ${data.networks_found} networks`);
});

window.addEventListener('socket:handshake_captured', (e) => {
    // Update handshakes display
    const data = e.detail;
    console.log('Handshake captured:', data);
});

// Initialize socket connection when page loads
function connectSocket() {
    socketManager.connect();
    
    // Setup global socket event handlers
    setupSocketEventHandlers();
}

function setupSocketEventHandlers() {
    // System status updates
    socketManager.on('system_status', (data) => {
        updateSystemDisplay(data);
    });
    
    // Network scan updates
    socketManager.on('network_batch', (data) => {
        updateNetworksDisplay(data.networks);
    });
    
    // Handshake progress
    socketManager.on('handshake_progress', (data) => {
        updateHandshakeProgress(data);
    });
    
    // Crack progress
    socketManager.on('crack_progress', (data) => {
        updateCrackProgress(data);
    });
    
    // Attack updates
    socketManager.on('attack_progress', (data) => {
        updateAttackStatus(data);
    });
}

function updateSystemDisplay(data) {
    // Update CPU usage
    const cpuElement = document.getElementById('cpu-usage');
    if (cpuElement && data.cpu && data.cpu.percent) {
        cpuElement.textContent = `${data.cpu.percent}%`;
    }
    
    // Update memory usage
    const memoryElement = document.getElementById('memory-usage');
    if (memoryElement && data.memory && data.memory.percent) {
        memoryElement.textContent = `${data.memory.percent}%`;
    }
    
    // Update disk space
    const diskElement = document.getElementById('disk-space');
    if (diskElement && data.disk && data.disk.usage && data.disk.usage.current) {
        diskElement.textContent = `${data.disk.usage.current.percent}%`;
    }
    
    // Update uptime
    const uptimeElement = document.getElementById('uptime');
    if (uptimeElement && data.uptime && data.uptime.formatted) {
        uptimeElement.textContent = data.uptime.formatted;
    }
}

function updateNetworksDisplay(networks) {
    // Update networks count
    const networkCountElement = document.getElementById('network-count');
    if (networkCountElement) {
        // This would normally come from a separate count
        // For now, just increment
        const current = parseInt(networkCountElement.textContent) || 0;
        networkCountElement.textContent = current + networks.length;
    }
    
    // Update networks table if it exists
    const networksTable = window.dataTables['networks-table'];
    if (networksTable) {
        // Add new networks to table
        // This would require merging with existing data
    }
}

function updateHandshakeProgress(data) {
    // Update handshake progress bar or indicator
    const progressElement = document.getElementById('handshake-progress');
    if (progressElement) {
        progressElement.style.width = `${data.progress}%`;
        progressElement.textContent = `${data.progress}%`;
    }
}

function updateCrackProgress(data) {
    // Update cracking progress
    const progressElement = document.getElementById('crack-progress');
    if (progressElement) {
        progressElement.style.width = `${data.progress}%`;
        progressElement.textContent = `${data.progress}%`;
    }
}

function updateAttackStatus(data) {
    // Update attack status display
    const attackCountElement = document.getElementById('attack-count');
    if (attackCountElement) {
        // This would need to query active attacks count
    }
}

// Export to window
window.connectSocket = connectSocket;
