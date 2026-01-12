// web/static/js/cracking.js
/**
 * Password Cracking for OWAIS-ROOT
 */

class PasswordCrackerUI {
    constructor() {
        this.cracking = false;
        this.currentCrack = null;
        this.handshakes = [];
        this.wordlists = [];
        this.results = [];
        this.init();
    }
    
    init() {
        this.loadHandshakes();
        this.loadWordlists();
        this.setupEventListeners();
        
        // Check URL parameters for pre-filled data
        this.checkUrlParams();
    }
    
    setupEventListeners() {
        $('#attack-type').change(() => {
            this.updateAttackType();
        });
        
        $('#cracking-engine').change(() => {
            this.updateCrackingEngine();
        });
        
        $('#crack-handshake').change(() => {
            this.updateHandshakeInfo();
        });
        
        // Auto-refresh every 30 seconds when not cracking
        setInterval(() => {
            if (!this.cracking) {
                this.loadWordlists();
            }
        }, 30000);
    }
    
    checkUrlParams() {
        const params = new URLSearchParams(window.location.search);
        const handshake = params.get('handshake');
        
        if (handshake) {
            setTimeout(() => {
                $('#crack-handshake').val(handshake).trigger('change');
            }, 1000);
        }
    }
    
    loadHandshakes() {
        $.ajax({
            url: '/api/v1/handshake/list',
            method: 'GET',
            success: (data) => {
                if (data.success) {
                    this.handshakes = data.handshakes;
                    this.updateHandshakeSelect();
                }
            }
        });
    }
    
    updateHandshakeSelect() {
        const select = $('#crack-handshake');
        const currentValue = select.val();
        
        select.empty();
        select.append('<option value="">Select a handshake...</option>');
        
        this.handshakes.forEach(handshake => {
            const name = handshake.filename;
            const ssid = handshake.ssid || 'Unknown';
            const option = `<option value="${name}">${name} (${ssid})</option>`;
            select.append(option);
        });
        
        // Restore previous selection if still valid
        if (currentValue) {
            select.val(currentValue);
        }
    }
    
    updateHandshakeInfo() {
        const filename = $('#crack-handshake').val();
        if (!filename) {
            $('#handshake-info').html('<p class="text-center text-muted">Select a handshake to view details</p>');
            return;
        }
        
        const handshake = this.handshakes.find(h => h.filename === filename);
        if (!handshake) return;
        
        const date = new Date(handshake.date);
        const status = handshake.valid ? 
            '<span class="badge badge-success">Valid</span>' : 
            '<span class="badge badge-warning">Unknown</span>';
        
        $('#handshake-info').html(`
            <div class="handshake-summary">
                <h6>${handshake.filename}</h6>
                <div class="summary-details">
                    <div><strong>BSSID:</strong> <code>${handshake.bssid || 'Unknown'}</code></div>
                    <div><strong>SSID:</strong> ${handshake.ssid || '<Hidden>'}</div>
                    <div><strong>Date:</strong> ${date.toLocaleString()}</div>
                    <div><strong>Status:</strong> ${status}</div>
                    <div><strong>Size:</strong> ${handshake.size || 'Unknown'}</div>
                </div>
            </div>
        `);
    }
    
    loadWordlists() {
        $.ajax({
            url: '/api/v1/crack/wordlists',
            method: 'GET',
            success: (data) => {
                if (data.success) {
                    this.wordlists = data.wordlists;
                    this.updateWordlistSelect();
                    this.updateWordlistTable();
                }
            }
        });
    }
    
    updateWordlistSelect() {
        const select = $('#crack-wordlist');
        const currentValue = select.val();
        
        select.empty();
        select.append('<option value="">Select a wordlist...</option>');
        
        this.wordlists.forEach(wordlist => {
            const name = wordlist.name;
            const size = wordlist.size_human;
            const option = `<option value="${wordlist.path}">${name} (${size})</option>`;
            select.append(option);
        });
        
        // Restore previous selection if still valid
        if (currentValue) {
            select.val(currentValue);
        }
    }
    
    updateWordlistTable() {
        const tbody = $('#wordlists-list');
        tbody.empty();
        
        if (this.wordlists.length === 0) {
            tbody.append(`
                <tr>
                    <td colspan="4" class="text-center">No wordlists found</td>
                </tr>
            `);
            return;
        }
        
        this.wordlists.forEach(wordlist => {
            tbody.append(`
                <tr>
                    <td>${wordlist.name}</td>
                    <td>${wordlist.size_human}</td>
                    <td>${wordlist.entries || 'Unknown'}</td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="crackerUI.previewWordlist('${wordlist.path}')">
                            <i class="fas fa-eye"></i>
                        </button>
                        <button class="btn btn-sm btn-danger" onclick="crackerUI.deleteWordlist('${wordlist.path}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `);
        });
    }
    
    previewWordlist(path) {
        $.ajax({
            url: `/api/v1/wordlist/preview`,
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ path: path, lines: 10 }),
            success: (data) => {
                if (data.success) {
                    const preview = data.preview.join('\n');
                    modalManager.showModal('wordlist-preview', {
                        title: 'Wordlist Preview',
                        content: `<pre>${preview}</pre>`,
                        buttons: [
                            { text: 'Close', type: 'secondary' }
                        ]
                    });
                }
            }
        });
    }
    
    deleteWordlist(path) {
        if (confirm('Delete this wordlist?')) {
            $.ajax({
                url: `/api/v1/wordlist/delete`,
                method: 'DELETE',
                contentType: 'application/json',
                data: JSON.stringify({ path: path }),
                success: (data) => {
                    if (data.success) {
                        toastr.success('Wordlist deleted');
                        this.loadWordlists();
                    }
                }
            });
        }
    }
    
    updateAttackType() {
        const attackType = $('#attack-type').val();
        
        // Show/hide relevant fields
        $('#mask-group').toggle(attackType === 'mask');
        $('#bruteforce-group').toggle(attackType === 'bruteforce');
        
        // Update help text
        let helpText = '';
        switch(attackType) {
            case 'dictionary':
                helpText = 'Try passwords from a wordlist file';
                break;
            case 'bruteforce':
                helpText = 'Try all possible combinations (slow)';
                break;
            case 'mask':
                helpText = 'Try patterns like ?l?l?l?d?d?d (3 letters + 3 digits)';
                break;
            case 'hybrid':
                helpText = 'Combine wordlist with masks';
                break;
            case 'combinator':
                helpText = 'Combine two wordlists';
                break;
            case 'rule':
                helpText = 'Apply transformation rules to wordlist';
                break;
        }
        
        toastr.info(helpText);
    }
    
    updateCrackingEngine() {
        const engine = $('#cracking-engine').val();
        const gpuGroup = $('#gpu-devices').parent();
        
        if (engine === 'hashcat') {
            gpuGroup.show();
            toastr.info('Hashcat selected - GPU acceleration enabled');
        } else {
            gpuGroup.hide();
            toastr.info('CPU-based cracking selected');
        }
    }
    
    validateCrackParams() {
        const handshake = $('#crack-handshake').val();
        const attackType = $('#attack-type').val();
        const wordlist = $('#crack-wordlist').val();
        const maxLength = $('#max-length').val();
        
        if (!handshake) {
            toastr.warning('Please select a handshake');
            return false;
        }
        
        if (attackType === 'dictionary' && !wordlist) {
            toastr.warning('Please select a wordlist for dictionary attack');
            return false;
        }
        
                return true;
    }
    
    startCracking() {
        if (this.cracking) {
            toastr.warning('Cracking already in progress');
            return;
        }
        
        if (!this.validateCrackParams()) {
            return;
        }
        
        const handshake = $('#crack-handshake').val();
        const attackType = $('#attack-type').val();
        const wordlist = $('#crack-wordlist').val();
        const rules = $('#rules-file').val();
        const mask = $('#mask-pattern').val();
        const maxLength = $('#max-length').val();
        const engine = $('#cracking-engine').val();
        const workload = $('#workload-profile').val();
        const optimization = $('#optimization-level').val();
        const benchmark = $('#enable-benchmark').is(':checked');
        
        this.cracking = true;
        this.crackStartTime = Date.now();
        
        // Update UI
        $('#start-crack-btn').prop('disabled', true);
        $('#stop-crack-btn').prop('disabled', false);
        $('#crack-status').text('Starting...').removeClass('text-success').addClass('text-warning');
        $('#crack-progress').text('0%');
        $('#crack-speed').text('0 H/s');
        $('#crack-time').text('00:00:00');
        
        // Reset progress bar
        $('#crack-progress-bar').css('width', '0%');
        
        // Prepare crack data
        const crackData = {
            handshake_file: handshake,
            attack_mode: attackType,
            wordlist: wordlist,
            rules: rules,
            mask: mask,
            max_length: parseInt(maxLength),
            engine: engine,
            workload: workload,
            optimization: optimization,
            benchmark: benchmark,
            timeout: 3600 // 1 hour default
        };
        
        // Get handshake info for BSSID/ESSID
        const handshakeInfo = this.handshakes.find(h => h.filename === handshake);
        if (handshakeInfo) {
            crackData.bssid = handshakeInfo.bssid;
            crackData.essid = handshakeInfo.ssid;
        }
        
        // Start cracking via API
        $.ajax({
            url: '/api/v1/crack',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify(crackData),
            success: (data) => {
                if (data.success) {
                    this.currentCrack = data.crack_id;
                    toastr.success(`Cracking started: ${data.message}`);
                    
                    // Start progress monitoring
                    this.monitorCrackProgress();
                    
                    // Listen for crack events
                    socketManager.on('crack_started', (crackData) => {
                        if (crackData.crack_id === this.currentCrack) {
                            $('#crack-status').text('Cracking in progress');
                        }
                    });
                    
                    socketManager.on('crack_progress', (data) => {
                        if (data.crack_id === this.currentCrack) {
                            this.updateCrackProgress(data);
                        }
                    });
                    
                    socketManager.on('crack_complete', (data) => {
                        if (data.crack_id === this.currentCrack) {
                            this.crackComplete(data);
                        }
                    });
                    
                    socketManager.on('crack_error', (data) => {
                        if (data.crack_id === this.currentCrack) {
                            this.crackError(data.error);
                        }
                    });
                }
            },
            error: (xhr, status, error) => {
                toastr.error(`Failed to start cracking: ${error}`);
                this.cracking = false;
                $('#start-crack-btn').prop('disabled', false);
                $('#stop-crack-btn').prop('disabled', true);
            }
        });
    }
    
    monitorCrackProgress() {
        const updateTime = () => {
            if (!this.cracking) return;
            
            const elapsed = Math.floor((Date.now() - this.crackStartTime) / 1000);
            const hours = Math.floor(elapsed / 3600);
            const minutes = Math.floor((elapsed % 3600) / 60);
            const seconds = elapsed % 60;
            
            $('#crack-time').text(
                `${hours.toString().padStart(2, '0')}:` +
                `${minutes.toString().padStart(2, '0')}:` +
                `${seconds.toString().padStart(2, '0')}`
            );
        };
        
        this.timeInterval = setInterval(updateTime, 1000);
    }
    
    updateCrackProgress(data) {
        const progress = data.progress || 0;
        const speed = data.speed || 0;
        const recovered = data.recovered || 0;
        const tried = data.tried || 0;
        const total = data.total || 0;
        
        // Update UI
        $('#crack-progress').text(`${progress.toFixed(1)}%`);
        $('#crack-progress-bar').css('width', `${progress}%`);
        $('#crack-speed').text(this.formatSpeed(speed));
        $('#crack-recovered').text(recovered);
        
        // Update status with more info
        if (total > 0) {
            const percent = ((tried / total) * 100).toFixed(1);
            $('#crack-status').text(`Testing: ${tried}/${total} (${percent}%)`);
        }
    }
    
    formatSpeed(speed) {
        if (speed >= 1000000) {
            return `${(speed / 1000000).toFixed(2)} MH/s`;
        } else if (speed >= 1000) {
            return `${(speed / 1000).toFixed(2)} kH/s`;
        } else {
            return `${speed} H/s`;
        }
    }
    
    crackComplete(data) {
        this.cracking = false;
        clearInterval(this.timeInterval);
        
        $('#start-crack-btn').prop('disabled', false);
        $('#stop-crack-btn').prop('disabled', true);
        
        if (data.success) {
            $('#crack-status').html('<span class="text-success">Complete</span>');
            $('#crack-progress-bar').css('width', '100%');
            $('#crack-progress').text('100%');
            
            if (data.result && data.result.password) {
                this.showCrackResult(data.result);
                toastr.success(`Password found: ${data.result.password}`);
            } else {
                toastr.warning('Password not found in wordlist');
                this.showNoResult();
            }
        } else {
            $('#crack-status').html('<span class="text-danger">Failed</span>');
            toastr.error('Cracking failed');
        }
        
        // Add to recent cracks
        this.addRecentCrack(data);
    }
    
    crackError(error) {
        this.cracking = false;
        clearInterval(this.timeInterval);
        
        $('#start-crack-btn').prop('disabled', false);
        $('#stop-crack-btn').prop('disabled', true);
        $('#crack-status').html('<span class="text-danger">Error</span>');
        
        toastr.error(`Cracking error: ${error}`);
    }
    
    showCrackResult(result) {
        const handshake = this.handshakes.find(h => h.filename === result.handshake_file);
        const timeTaken = result.time_taken || 0;
        const attempts = result.attempts || 0;
        const speed = result.speed || 0;
        
        $('#crack-results').html(`
            <div class="crack-result success">
                <h5 class="text-success"><i class="fas fa-key"></i> Password Found!</h5>
                <div class="result-details">
                    <div><strong>Network:</strong> ${handshake ? handshake.ssid : 'Unknown'}</div>
                    <div><strong>BSSID:</strong> <code>${handshake ? handshake.bssid : 'Unknown'}</code></div>
                    <div><strong>Password:</strong> <code class="password">${result.password}</code></div>
                    <div><strong>Time Taken:</strong> ${timeTaken.toFixed(2)} seconds</div>
                    <div><strong>Attempts:</strong> ${attempts.toLocaleString()}</div>
                    <div><strong>Average Speed:</strong> ${this.formatSpeed(speed)}</div>
                    <div><strong>Method:</strong> ${result.method || 'Dictionary'}</div>
                </div>
                <div class="mt-3">
                    <button class="btn btn-success" onclick="crackerUI.copyPassword('${result.password}')">
                        <i class="fas fa-copy"></i> Copy Password
                    </button>
                    <button class="btn btn-primary" onclick="crackerUI.saveResult()">
                        <i class="fas fa-save"></i> Save Result
                    </button>
                </div>
            </div>
        `);
    }
    
    showNoResult() {
        $('#crack-results').html(`
            <div class="crack-result warning">
                <h5 class="text-warning"><i class="fas fa-search"></i> No Password Found</h5>
                <p>The password was not found in the wordlist. Try:</p>
                <ul>
                    <li>Using a different wordlist</li>
                    <li>Trying a brute force attack</li>
                    <li>Using mask attacks with common patterns</li>
                    <li>Checking for rule-based variations</li>
                </ul>
                <div class="mt-3">
                    <button class="btn btn-warning" onclick="crackerUI.retryWithRules()">
                        <i class="fas fa-redo"></i> Try with Rules
                    </button>
                    <button class="btn btn-info" onclick="crackerUI.switchToBruteforce()">
                        <i class="fas fa-cogs"></i> Try Brute Force
                    </button>
                </div>
            </div>
        `);
    }
    
    addRecentCrack(data) {
        const handshake = this.handshakes.find(h => h.filename === data.result.handshake_file);
        if (!handshake) return;
        
        const tbody = $('#recent-cracks');
        const row = `
            <tr>
                <td><code>${handshake.bssid}</code></td>
                <td>${handshake.ssid || '<Hidden>'}</td>
                <td>${data.result.password ? `<code>${data.result.password}</code>` : 'Not Found'}</td>
                <td>${new Date().toLocaleTimeString()}</td>
            </tr>
        `;
        
        // Add to top
        tbody.prepend(row);
        
        // Limit to 10 entries
        if (tbody.children().length > 10) {
            tbody.children().last().remove();
        }
    }
    
    stopCracking() {
        if (!this.cracking) return;
        
        $.ajax({
            url: '/api/v1/crack/stop',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ crack_id: this.currentCrack }),
            success: (data) => {
                if (data.success) {
                    toastr.info('Cracking stopped');
                    this.crackComplete({ success: false, message: 'Stopped by user' });
                }
            }
        });
    }
    
    pauseCracking() {
        if (!this.cracking) return;
        
        $.ajax({
            url: '/api/v1/crack/pause',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ crack_id: this.currentCrack }),
            success: (data) => {
                if (data.success) {
                    toastr.info('Cracking paused');
                    $('#crack-status').text('Paused');
                }
            }
        });
    }
    
    resumeCracking() {
        if (this.cracking) return;
        
        $.ajax({
            url: '/api/v1/crack/resume',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ crack_id: this.currentCrack }),
            success: (data) => {
                if (data.success) {
                    this.cracking = true;
                    toastr.info('Cracking resumed');
                    $('#crack-status').text('Resuming...');
                }
            }
        });
    }
    
    copyPassword(password) {
        navigator.clipboard.writeText(password).then(() => {
            toastr.success('Password copied to clipboard');
        }).catch(err => {
            console.error('Failed to copy:', err);
        });
    }
    
    saveResult() {
        toastr.info('Save result feature coming soon');
    }
    
    retryWithRules() {
        $('#rules-file').val('best64');
        $('#attack-type').val('rule');
        toastr.info('Switched to rule-based attack with Best64 rules');
    }
    
    switchToBruteforce() {
        $('#attack-type').val('bruteforce');
        $('#charset').val('?l?d');
        $('#max-length').val('8');
        toastr.info('Switched to brute force attack with lowercase + digits');
    }
    
    addWordlist() {
        modalManager.showModal('add-wordlist', {
            title: 'Add Wordlist',
            content: `
                <div class="form-group">
                    <label class="form-label">Wordlist Name</label>
                    <input type="text" class="form-control" id="new-wordlist-name" placeholder="custom_wordlist.txt">
                </div>
                <div class="form-group">
                    <label class="form-label">Wordlist Type</label>
                    <select class="form-control" id="wordlist-type">
                        <option value="upload">Upload File</option>
                        <option value="generate">Generate New</option>
                        <option value="download">Download Online</option>
                    </select>
                </div>
                <div id="wordlist-upload-section">
                    <div class="form-group">
                        <label class="form-label">Select File</label>
                        <input type="file" class="form-control" id="wordlist-file">
                    </div>
                </div>
            `,
            buttons: [
                { text: 'Cancel', type: 'secondary' },
                { text: 'Add', type: 'primary', onclick: 'crackerUI.uploadWordlist()' }
            ]
        });
    }
    
    uploadWordlist() {
        const fileInput = $('#wordlist-file')[0];
        if (!fileInput.files.length) {
            toastr.warning('Please select a file');
            return;
        }
        
        const formData = new FormData();
        formData.append('wordlist', fileInput.files[0]);
        formData.append('name', $('#new-wordlist-name').val());
        
        $.ajax({
            url: '/api/v1/wordlist/upload',
            method: 'POST',
            data: formData,
            contentType: false,
            processData: false,
            success: (data) => {
                if (data.success) {
                    toastr.success('Wordlist uploaded successfully');
                    modalManager.hideModal('add-wordlist');
                    this.loadWordlists();
                }
            },
            error: (xhr, status, error) => {
                toastr.error('Failed to upload wordlist');
            }
        });
    }
    
    generateWordlist() {
        const pattern = $('#gen-pattern').val();
        if (!pattern) {
            toastr.warning('Please enter a pattern');
            return;
        }
        
        $.ajax({
            url: '/api/v1/wordlist/generate',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ pattern: pattern }),
            success: (data) => {
                if (data.success) {
                    toastr.success(`Generated ${data.count} variations`);
                    this.loadWordlists();
                }
            }
        });
    }
    
    exportResults() {
        $.ajax({
            url: '/api/v1/crack/export',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ format: 'json' }),
            success: (data) => {
                if (data.success && data.file) {
                    // Download the file
                    const a = document.createElement('a');
                    a.href = `/api/v1/download/${data.file}`;
                    a.download = data.file;
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    
                    toastr.success('Results exported');
                }
            }
        });
    }
}

// Initialize when page loads
$(document).ready(function() {
    window.crackerUI = new PasswordCrackerUI();
    
    // Connect socket
    connectSocket();
});

// Global functions for HTML onclick handlers
function startCracking() {
    crackerUI.startCracking();
}

function stopCracking() {
    crackerUI.stopCracking();
}

function pauseCracking() {
    crackerUI.pauseCracking();
}

function resumeCracking() {
    crackerUI.resumeCracking();
}

function exportResults() {
    crackerUI.exportResults();
}

function addWordlist() {
    crackerUI.addWordlist();
}

function generateWordlist() {
    crackerUI.generateWordlist();
}

function refreshHandshakes() {
    crackerUI.loadHandshakes();
}
            


        