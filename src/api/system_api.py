"""
System API Module for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import json
import platform
import psutil
import shutil
from typing import Dict, List, Any, Optional
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file
from flask_cors import CORS

from utils.logger import get_logger
from utils.config import Config
from core.system_checks import SystemChecks

class SystemAPI:
    """System management and monitoring API"""
    
    def __init__(self, config: Config, components: Dict[str, Any]):
        """Initialize System API"""
        self.config = config
        self.components = components
        self.logger = get_logger(__name__)
        
        # Initialize system checker
        self.system_checks = SystemChecks(config)
        
        # API state
        self.api_routes = Blueprint('system_api', __name__)
        CORS(self.api_routes)
        
        # Register routes
        self._register_routes()
        
        self.logger.info("System API initialized")
        
    def _register_routes(self):
        """Register API routes"""
        
        # ==================== SYSTEM INFO ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/info', methods=['GET'])
        def system_info():
            """Get system information"""
            try:
                info = self._get_system_info()
                return jsonify({
                    'success': True,
                    'info': info
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/stats', methods=['GET'])
        def system_stats():
            """Get system statistics"""
            try:
                stats = self._get_system_stats()
                return jsonify({
                    'success': True,
                    'stats': stats
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/processes', methods=['GET'])
        def system_processes():
            """Get running processes"""
            try:
                processes = self._get_running_processes()
                return jsonify({
                    'success': True,
                    'processes': processes,
                    'count': len(processes)
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/services', methods=['GET'])
        def system_services():
            """Get system services"""
            try:
                services = self._get_system_services()
                return jsonify({
                    'success': True,
                    'services': services,
                    'count': len(services)
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== RESOURCE MONITORING ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/resources', methods=['GET'])
        def system_resources():
            """Get system resource usage"""
            try:
                resources = self._get_resource_usage()
                return jsonify({
                    'success': True,
                    'resources': resources
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/disk', methods=['GET'])
        def system_disk():
            """Get disk usage"""
            try:
                disk_info = self._get_disk_info()
                return jsonify({
                    'success': True,
                    'disk': disk_info
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/network', methods=['GET'])
        def system_network():
            """Get network information"""
            try:
                network_info = self._get_network_info()
                return jsonify({
                    'success': True,
                    'network': network_info
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== SYSTEM CHECKS ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/check', methods=['POST'])
        def system_check():
            """Run system compatibility check"""
            try:
                data = request.get_json() or {}
                check_type = data.get('type', 'all')
                
                results = {}
                
                if check_type == 'all' or check_type == 'comprehensive':
                    results = self.system_checks.run_comprehensive_check()
                elif check_type == 'python':
                    results = self.system_checks.check_python_version()
                elif check_type == 'tools':
                    results = self.system_checks.check_required_tools()
                elif check_type == 'packages':
                    results = self.system_checks.check_python_packages()
                elif check_type == 'adapters':
                    results = self.system_checks.check_wireless_adapters()
                elif check_type == 'monitor':
                    results = self.system_checks.check_monitor_mode_support()
                elif check_type == 'injection':
                    results = self.system_checks.check_packet_injection()
                elif check_type == 'permissions':
                    results = self.system_checks.check_permissions()
                else:
                    return jsonify({'error': f'Unknown check type: {check_type}'}), 400
                    
                return jsonify({
                    'success': True,
                    'check_type': check_type,
                    'results': results
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/report', methods=['POST'])
        def system_report():
            """Generate system report"""
            try:
                data = request.get_json() or {}
                format = data.get('format', 'text')
                
                report = self.system_checks.generate_report(format)
                
                # Save report to file
                filename = f"system_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format}"
                with open(filename, 'w') as f:
                    f.write(report)
                    
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'format': format,
                    'report': report if format == 'json' else 'Saved to file'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== CONFIGURATION ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/config', methods=['GET'])
        def get_config():
            """Get current configuration"""
            try:
                # Return sanitized config (remove sensitive data)
                config_copy = self.config.get_config().copy()
                
                # Remove sensitive fields
                sensitive_fields = ['secret_key', 'admin_password', 'api_key']
                for field in sensitive_fields:
                    if field in config_copy.get('app', {}):
                        config_copy['app'][field] = '********'
                        
                return jsonify({
                    'success': True,
                    'config': config_copy
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/config', methods=['POST'])
        def update_config():
            """Update configuration"""
            try:
                data = request.get_json()
                if not data:
                    return jsonify({'error': 'Configuration data required'}), 400
                    
                # Update configuration
                success = self.config.update_config(data)
                
                if success:
                    return jsonify({
                        'success': True,
                        'message': 'Configuration updated',
                        'config': self.config.get_config()
                    })
                else:
                    return jsonify({'error': 'Failed to update configuration'}), 500
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/config/reset', methods=['POST'])
        def reset_config():
            """Reset configuration to defaults"""
            try:
                # Create backup of current config
                backup_file = f"config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"
                self.config.save_config(backup_file)
                
                # Reset to defaults
                self.config.reset_to_defaults()
                
                return jsonify({
                    'success': True,
                    'message': 'Configuration reset to defaults',
                    'backup': backup_file
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/config/backup', methods=['POST'])
        def backup_config():
            """Backup configuration"""
            try:
                data = request.get_json() or {}
                filename = data.get('filename')
                
                if not filename:
                    filename = f"config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"
                    
                success = self.config.save_config(filename)
                
                if success:
                    return jsonify({
                        'success': True,
                        'message': f'Configuration backed up to {filename}',
                        'filename': filename
                    })
                else:
                    return jsonify({'error': 'Failed to backup configuration'}), 500
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/config/restore', methods=['POST'])
        def restore_config():
            """Restore configuration from backup"""
            try:
                data = request.get_json()
                if not data or 'filename' not in data:
                    return jsonify({'error': 'Filename parameter required'}), 400
                    
                filename = data['filename']
                
                if not os.path.exists(filename):
                    return jsonify({'error': f'File not found: {filename}'}), 404
                    
                # Load configuration
                success = self.config.load_config(filename)
                
                if success:
                    return jsonify({
                        'success': True,
                        'message': f'Configuration restored from {filename}',
                        'config': self.config.get_config()
                    })
                else:
                    return jsonify({'error': 'Failed to restore configuration'}), 500
                    
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== LOG MANAGEMENT ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/logs', methods=['GET'])
        def get_system_logs():
            """Get system logs"""
            try:
                logs_dir = 'logs'
                log_files = []
                
                if os.path.exists(logs_dir):
                    for filename in os.listdir(logs_dir):
                        filepath = os.path.join(logs_dir, filename)
                        if os.path.isfile(filepath) and filename.endswith('.log'):
                            size = os.path.getsize(filepath)
                            modified = os.path.getmtime(filepath)
                            log_files.append({
                                'name': filename,
                                'path': filepath,
                                'size': size,
                                'size_human': self._human_readable_size(size),
                                'modified': datetime.fromtimestamp(modified).isoformat()
                            })
                            
                # Sort by modification time (newest first)
                log_files.sort(key=lambda x: x['modified'], reverse=True)
                
                return jsonify({
                    'success': True,
                    'logs': log_files,
                    'count': len(log_files)
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/logs/<filename>', methods=['GET'])
        def get_log_file(filename):
            """Get specific log file content"""
            try:
                # Security check: prevent directory traversal
                if '..' in filename or '/' in filename:
                    return jsonify({'error': 'Invalid filename'}), 400
                    
                log_path = os.path.join('logs', filename)
                
                if not os.path.exists(log_path):
                    return jsonify({'error': f'Log file not found: {filename}'}), 404
                    
                # Read log file with line limit
                lines_limit = request.args.get('lines', 100, type=int)
                
                with open(log_path, 'r') as f:
                    lines = f.readlines()
                    
                # Get last N lines
                if lines_limit > 0:
                    lines = lines[-lines_limit:]
                    
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'lines': len(lines),
                    'content': [line.strip() for line in lines]
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/logs/<filename>/download', methods=['GET'])
        def download_log_file(filename):
            """Download log file"""
            try:
                # Security check
                if '..' in filename or '/' in filename:
                    return jsonify({'error': 'Invalid filename'}), 400
                    
                log_path = os.path.join('logs', filename)
                
                if not os.path.exists(log_path):
                    return jsonify({'error': f'Log file not found: {filename}'}), 404
                    
                return send_file(
                    log_path,
                    as_attachment=True,
                    download_name=filename,
                    mimetype='text/plain'
                )
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/logs/cleanup', methods=['POST'])
        def cleanup_logs():
            """Cleanup old log files"""
            try:
                data = request.get_json() or {}
                max_age_days = data.get('max_age_days', 7)
                max_total_size_mb = data.get('max_total_size_mb', 100)
                
                logs_dir = 'logs'
                if not os.path.exists(logs_dir):
                    return jsonify({'error': 'Logs directory not found'}), 404
                    
                # Calculate cutoff time
                cutoff_time = datetime.now().timestamp() - (max_age_days * 24 * 3600)
                max_total_size = max_total_size_mb * 1024 * 1024
                
                deleted_files = []
                deleted_size = 0
                current_size = 0
                
                # Get all log files
                log_files = []
                for filename in os.listdir(logs_dir):
                    filepath = os.path.join(logs_dir, filename)
                    if os.path.isfile(filepath) and filename.endswith('.log'):
                        stat = os.stat(filepath)
                        log_files.append({
                            'path': filepath,
                            'size': stat.st_size,
                            'mtime': stat.st_mtime,
                            'name': filename
                        })
                        current_size += stat.st_size
                        
                # Sort by modification time (oldest first)
                log_files.sort(key=lambda x: x['mtime'])
                
                # Delete old files
                for log_file in log_files:
                    should_delete = False
                    
                    # Check age
                    if log_file['mtime'] < cutoff_time:
                        should_delete = True
                        
                    # Check total size
                    elif current_size - deleted_size > max_total_size:
                        should_delete = True
                        
                    if should_delete:
                        try:
                            os.remove(log_file['path'])
                            deleted_files.append(log_file['name'])
                            deleted_size += log_file['size']
                        except Exception as e:
                            self.logger.error(f"Error deleting {log_file['name']}: {str(e)}")
                            
                return jsonify({
                    'success': True,
                    'deleted_files': deleted_files,
                    'deleted_count': len(deleted_files),
                    'deleted_size': deleted_size,
                    'deleted_size_human': self._human_readable_size(deleted_size),
                    'message': f'Cleaned up {len(deleted_files)} log files'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== FILE MANAGEMENT ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/files', methods=['GET'])
        def list_files():
            """List files in directory"""
            try:
                path = request.args.get('path', '.')
                
                # Security check: prevent directory traversal
                if '..' in path or path.startswith('/'):
                    return jsonify({'error': 'Invalid path'}), 400
                    
                if not os.path.exists(path):
                    return jsonify({'error': f'Path not found: {path}'}), 404
                    
                files = []
                directories = []
                
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    
                    if os.path.isfile(item_path):
                        stat = os.stat(item_path)
                        files.append({
                            'name': item,
                            'path': item_path,
                            'size': stat.st_size,
                            'size_human': self._human_readable_size(stat.st_size),
                            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                            'type': 'file'
                        })
                    elif os.path.isdir(item_path):
                        directories.append({
                            'name': item,
                            'path': item_path,
                            'type': 'directory'
                        })
                        
                # Sort files and directories
                files.sort(key=lambda x: x['name'].lower())
                directories.sort(key=lambda x: x['name'].lower())
                
                return jsonify({
                    'success': True,
                    'path': os.path.abspath(path),
                    'files': files,
                    'directories': directories,
                    'total_files': len(files),
                    'total_directories': len(directories)
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/files/upload', methods=['POST'])
        def upload_file():
            """Upload file"""
            try:
                if 'file' not in request.files:
                    return jsonify({'error': 'No file provided'}), 400
                    
                file = request.files['file']
                if file.filename == '':
                    return jsonify({'error': 'No file selected'}), 400
                    
                # Get upload directory
                upload_dir = request.form.get('directory', 'uploads')
                os.makedirs(upload_dir, exist_ok=True)
                
                # Security: sanitize filename
                filename = self._sanitize_filename(file.filename)
                filepath = os.path.join(upload_dir, filename)
                
                # Save file
                file.save(filepath)
                
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'path': filepath,
                    'size': os.path.getsize(filepath),
                    'message': f'File uploaded successfully: {filename}'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/files/download', methods=['GET'])
        def download_file():
            """Download file"""
            try:
                filepath = request.args.get('file')
                if not filepath:
                    return jsonify({'error': 'File parameter required'}), 400
                    
                # Security check
                if '..' in filepath or filepath.startswith('/'):
                    return jsonify({'error': 'Invalid file path'}), 400
                    
                if not os.path.exists(filepath):
                    return jsonify({'error': f'File not found: {filepath}'}), 404
                    
                return send_file(
                    filepath,
                    as_attachment=True,
                    download_name=os.path.basename(filepath)
                )
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/files/delete', methods=['POST'])
        def delete_file():
            """Delete file"""
            try:
                data = request.get_json()
                if not data or 'file' not in data:
                    return jsonify({'error': 'File parameter required'}), 400
                    
                filepath = data['file']
                
                # Security check
                if '..' in filepath or filepath.startswith('/'):
                    return jsonify({'error': 'Invalid file path'}), 400
                    
                if not os.path.exists(filepath):
                    return jsonify({'error': f'File not found: {filepath}'}), 404
                    
                # Get file info before deletion
                stat = os.stat(filepath)
                file_info = {
                    'name': os.path.basename(filepath),
                    'size': stat.st_size,
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
                
                # Delete file
                os.remove(filepath)
                
                return jsonify({
                    'success': True,
                    'file': file_info,
                    'message': f'File deleted: {file_info["name"]}'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== SYSTEM CONTROL ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/restart', methods=['POST'])
        def restart_system():
            """Restart system services"""
            try:
                # This would typically restart the application
                # For now, just return success
                return jsonify({
                    'success': True,
                    'message': 'System restart initiated',
                    'note': 'In a real implementation, this would restart the application'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/shutdown', methods=['POST'])
        def shutdown_system():
            """Shutdown system"""
            try:
                # This would typically shutdown the application
                return jsonify({
                    'success': True,
                    'message': 'System shutdown initiated',
                    'note': 'In a real implementation, this would shutdown the application'
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        # ==================== DIAGNOSTICS ROUTES ====================
        
        @self.api_routes.route('/api/v1/system/diagnostics', methods=['GET'])
        def run_diagnostics():
            """Run system diagnostics"""
            try:
                diagnostics = self._run_diagnostics()
                return jsonify({
                    'success': True,
                    'diagnostics': diagnostics
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
        @self.api_routes.route('/api/v1/system/benchmark', methods=['POST'])
        def run_benchmark():
            """Run system benchmark"""
            try:
                data = request.get_json() or {}
                benchmark_type = data.get('type', 'cpu')
                
                results = self._run_benchmark(benchmark_type)
                
                return jsonify({
                    'success': True,
                    'benchmark': benchmark_type,
                    'results': results
                })
            except Exception as e:
                return jsonify({'error': str(e)}), 500
                
    def _get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        info = {
            'platform': {
                'system': platform.system(),
                'release': platform.release(),
                'version': platform.version(),
                'machine': platform.machine(),
                'processor': platform.processor()
            },
            'python': {
                'version': platform.python_version(),
                'implementation': platform.python_implementation(),
                'compiler': platform.python_compiler()
            },
            'host': {
                'name': platform.node(),
                'arch': platform.architecture()[0],
                'platform': platform.platform()
            },
            'environment': {
                'cwd': os.getcwd(),
                'user': os.getenv('USER', 'unknown'),
                'home': os.getenv('HOME', 'unknown'),
                'shell': os.getenv('SHELL', 'unknown')
            },
            'owais_root': {
                'version': '1.0.0',
                'config_path': self.config.config_file,
                'log_dir': 'logs',
                'captures_dir': 'captures',
                'dictionaries_dir': 'dictionaries'
            }
        }
        
        # Try to get additional info
        try:
            import distro
            info['platform']['distribution'] = distro.name(pretty=True)
            info['platform']['distro_id'] = distro.id()
            info['platform']['distro_version'] = distro.version()
        except:
            pass
            
        return info
        
    def _get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        stats = {
            'timestamp': datetime.now().isoformat(),
            'uptime': self._get_system_uptime(),
            'load_average': self._get_load_average(),
            'memory': self._get_memory_stats(),
            'cpu': self._get_cpu_stats(),
            'disk': self._get_disk_stats(),
            'network': self._get_network_stats()
        }
        return stats
        
    def _get_system_uptime(self) -> Dict[str, Any]:
        """Get system uptime"""
        try:
            with open('/proc/uptime', 'r') as f:
                uptime_seconds = float(f.readline().split()[0])
                
            days = int(uptime_seconds // 86400)
            hours = int((uptime_seconds % 86400) // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            seconds = int(uptime_seconds % 60)
            
            return {
                'seconds': uptime_seconds,
                'formatted': f'{days}d {hours}h {minutes}m {seconds}s',
                'days': days,
                'hours': hours,
                'minutes': minutes,
                'seconds': seconds
            }
        except:
            return {'error': 'Could not get uptime'}
            
    def _get_load_average(self) -> Dict[str, Any]:
        """Get system load average"""
        try:
            load1, load5, load15 = os.getloadavg()
            cpu_count = os.cpu_count() or 1
            
            return {
                'load1': load1,
                'load5': load5,
                'load15': load15,
                'cpu_count': cpu_count,
                'load1_per_cpu': load1 / cpu_count,
                'load5_per_cpu': load5 / cpu_count,
                'load15_per_cpu': load15 / cpu_count
            }
        except:
            return {'error': 'Could not get load average'}
            
    def _get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics"""
        try:
            import psutil
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            return {
                'physical': {
                    'total': memory.total,
                    'available': memory.available,
                    'used': memory.used,
                    'free': memory.free,
                    'percent': memory.percent,
                    'total_human': self._human_readable_size(memory.total),
                    'available_human': self._human_readable_size(memory.available),
                    'used_human': self._human_readable_size(memory.used),
                    'free_human': self._human_readable_size(memory.free)
                },
                'swap': {
                    'total': swap.total,
                    'used': swap.used,
                    'free': swap.free,
                    'percent': swap.percent,
                    'total_human': self._human_readable_size(swap.total),
                    'used_human': self._human_readable_size(swap.used),
                    'free_human': self._human_readable_size(swap.free)
                }
            }
        except:
            return {'error': 'Could not get memory stats'}
            
    def _get_cpu_stats(self) -> Dict[str, Any]:
        """Get CPU statistics"""
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_times = psutil.cpu_times_percent(interval=1)
            cpu_freq = psutil.cpu_freq()
            
            stats = {
                'count': psutil.cpu_count(),
                'count_logical': psutil.cpu_count(logical=True),
                'percent': cpu_percent,
                'times': {
                    'user': cpu_times.user,
                    'system': cpu_times.system,
                    'idle': cpu_times.idle,
                    'iowait': getattr(cpu_times, 'iowait', 0),
                    'irq': getattr(cpu_times, 'irq', 0),
                    'softirq': getattr(cpu_times, 'softirq', 0)
                }
            }
            
            if cpu_freq:
                stats['frequency'] = {
                    'current': cpu_freq.current,
                    'min': cpu_freq.min,
                    'max': cpu_freq.max
                }
                
            return stats
        except:
            return {'error': 'Could not get CPU stats'}
            
    def _get_disk_stats(self) -> Dict[str, Any]:
        """Get disk statistics"""
        try:
            import psutil
            disk_partitions = psutil.disk_partitions()
            disk_usage = []
            disk_io = psutil.disk_io_counters()
            
            for partition in disk_partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_usage.append({
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': usage.percent,
                        'total_human': self._human_readable_size(usage.total),
                        'used_human': self._human_readable_size(usage.used),
                        'free_human': self._human_readable_size(usage.free)
                    })
                except:
                    continue
                    
            stats = {
                'partitions': disk_usage,
                'io': {
                    'read_count': disk_io.read_count if disk_io else 0,
                    'write_count': disk_io.write_count if disk_io else 0,
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0,
                    'read_time': disk_io.read_time if disk_io else 0,
                    'write_time': disk_io.write_time if disk_io else 0
                }
            }
            
            return stats
        except:
            return {'error': 'Could not get disk stats'}
            
    def _get_network_stats(self) -> Dict[str, Any]:
        """Get network statistics"""
        try:
            import psutil
            net_io = psutil.net_io_counters()
            net_connections = psutil.net_connections()
            net_if_addrs = psutil.net_if_addrs()
            net_if_stats = psutil.net_if_stats()
            
            # Count connections by type
            connection_types = {}
            for conn in net_connections:
                conn_type = conn.type.name if hasattr(conn.type, 'name') else str(conn.type)
                connection_types[conn_type] = connection_types.get(conn_type, 0) + 1
                
            # Get interface information
            interfaces = []
            for interface, addrs in net_if_addrs.items():
                interface_info = {
                    'name': interface,
                    'addresses': [],
                    'stats': {}
                }
                
                for addr in addrs:
                    interface_info['addresses'].append({
                        'family': addr.family.name,
                        'address': addr.address,
                        'netmask': addr.netmask,
                        'broadcast': addr.broadcast
                    })
                    
                if interface in net_if_stats:
                    stats = net_if_stats[interface]
                    interface_info['stats'] = {
                        'isup': stats.isup,
                        'duplex': stats.duplex.name,
                        'speed': stats.speed,
                        'mtu': stats.mtu
                    }
                    
                interfaces.append(interface_info)
                
            stats = {
                'io': {
                    'bytes_sent': net_io.bytes_sent,
                    'bytes_recv': net_io.bytes_recv,
                    'packets_sent': net_io.packets_sent,
                    'packets_recv': net_io.packets_recv,
                    'errin': net_io.errin,
                    'errout': net_io.errout,
                    'dropin': net_io.dropin,
                    'dropout': net_io.dropout
                },
                'connections': {
                    'total': len(net_connections),
                    'by_type': connection_types
                },
                'interfaces': interfaces
            }
            
            return stats
        except:
            return {'error': 'Could not get network stats'}
            
    def _get_running_processes(self) -> List[Dict[str, Any]]:
        """Get list of running processes"""
        processes = []
        
        try:
            import psutil
            
            for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent']):
                try:
                    process_info = proc.info
                    process_info['cpu_percent'] = process_info.get('cpu_percent', 0)
                    process_info['memory_percent'] = process_info.get('memory_percent', 0)
                    processes.append(process_info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
            # Sort by CPU usage (descending)
            processes.sort(key=lambda x: x.get('cpu_percent', 0), reverse=True)
            
            # Limit to top 50 processes
            processes = processes[:50]
            
        except Exception as e:
            self.logger.error(f"Error getting processes: {str(e)}")
            
        return processes
        
    def _get_system_services(self) -> List[Dict[str, Any]]:
        """Get system services"""
        services = []
        
        try:
            # Try to get systemd services
            import subprocess
            
            # This is a simplified version
            # In a real implementation, you would use systemd DBus API
            
            service_list = [
                {'name': 'NetworkManager', 'status': 'active', 'description': 'Network Manager'},
                {'name': 'sshd', 'status': 'active', 'description': 'SSH Server'},
                {'name': 'apache2', 'status': 'inactive', 'description': 'Apache Web Server'},
                {'name': 'mysql', 'status': 'active', 'description': 'MySQL Database'},
                {'name': 'postgresql', 'status': 'inactive', 'description': 'PostgreSQL Database'},
            ]
            
            services = service_list
            
        except Exception as e:
            self.logger.error(f"Error getting services: {str(e)}")
            
        return services
        
    def _get_resource_usage(self) -> Dict[str, Any]:
        """Get current resource usage"""
        resources = {
            'timestamp': datetime.now().isoformat(),
            'cpu': {},
            'memory': {},
            'disk': {},
            'network': {}
        }
        
        try:
            import psutil
            
            # CPU
            resources['cpu']['percent'] = psutil.cpu_percent(interval=1)
            resources['cpu']['per_cpu'] = psutil.cpu_percent(interval=1, percpu=True)
            
            # Memory
            memory = psutil.virtual_memory()
            resources['memory'] = {
                'percent': memory.percent,
                'used': memory.used,
                'available': memory.available,
                'total': memory.total
            }
            
            # Disk
            disk = psutil.disk_usage('.')
            resources['disk'] = {
                'percent': disk.percent,
                'used': disk.used,
                'free': disk.free,
                'total': disk.total
            }
            
            # Network
            net_io = psutil.net_io_counters()
            resources['network'] = {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv
            }
            
        except Exception as e:
            self.logger.error(f"Error getting resource usage: {str(e)}")
            resources['error'] = str(e)
            
        return resources
        
    def _get_disk_info(self) -> Dict[str, Any]:
        """Get detailed disk information"""
        disk_info = {
            'partitions': [],
            'usage': {}
        }
        
        try:
            import psutil
            
            # Get all partitions
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    
                    partition_info = {
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'opts': partition.opts,
                        'usage': {
                            'total': usage.total,
                            'used': usage.used,
                            'free': usage.free,
                            'percent': usage.percent,
                            'total_human': self._human_readable_size(usage.total),
                            'used_human': self._human_readable_size(usage.used),
                            'free_human': self._human_readable_size(usage.free)
                        }
                    }
                    disk_info['partitions'].append(partition_info)
                    
                except Exception as e:
                    self.logger.debug(f"Error getting partition info: {str(e)}")
                    
            # Get current directory usage
            current_dir = os.getcwd()
            usage = psutil.disk_usage(current_dir)
            disk_info['usage']['current'] = {
                'directory': current_dir,
                'total': usage.total,
                'used': usage.used,
                'free': usage.free,
                'percent': usage.percent
            }
            
        except Exception as e:
            self.logger.error(f"Error getting disk info: {str(e)}")
            disk_info['error'] = str(e)
            
        return disk_info
        
    def _get_network_info(self) -> Dict[str, Any]:
        """Get detailed network information"""
        network_info = {
            'interfaces': [],
            'connections': [],
            'stats': {}
        }
        
        try:
            import psutil
            import socket
            
            # Get network interfaces
            net_if_addrs = psutil.net_if_addrs()
            net_if_stats = psutil.net_if_stats()
            
            for interface, addrs in net_if_addrs.items():
                interface_info = {
                    'name': interface,
                    'addresses': [],
                    'stats': {}
                }
                
                for addr in addrs:
                    addr_info = {
                        'family': addr.family.name,
                        'address': addr.address
                    }
                    
                    if addr.netmask:
                        addr_info['netmask'] = addr.netmask
                    if addr.broadcast:
                        addr_info['broadcast'] = addr.broadcast
                        
                    interface_info['addresses'].append(addr_info)
                    
                # Get interface statistics
                if interface in net_if_stats:
                    stats = net_if_stats[interface]
                    interface_info['stats'] = {
                        'isup': stats.isup,
                        'duplex': stats.duplex.name,
                        'speed': stats.speed,
                        'mtu': stats.mtu
                    }
                    
                network_info['interfaces'].append(interface_info)
                
            # Get active connections
            connections = psutil.net_connections()
            for conn in connections[:20]:  # Limit to 20 connections
                try:
                    conn_info = {
                        'fd': conn.fd,
                        'family': conn.family.name if hasattr(conn.family, 'name') else str(conn.family),
                        'type': conn.type.name if hasattr(conn.type, 'name') else str(conn.type),
                        'laddr': f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else None,
                        'raddr': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else None,
                        'status': conn.status,
                        'pid': conn.pid
                    }
                    network_info['connections'].append(conn_info)
                except:
                    continue
                    
            # Get network statistics
            net_io = psutil.net_io_counters()
            network_info['stats'] = {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
                'errin': net_io.errin,
                'errout': net_io.errout,
                'dropin': net_io.dropin,
                'dropout': net_io.dropout
            }
            
            # Get DNS information
            try:
                import dns.resolver
                resolver = dns.resolver.Resolver()
                network_info['dns'] = {
                    'nameservers': resolver.nameservers,
                    'search': resolver.search
                }
            except:
                network_info['dns'] = {'error': 'DNS resolver not available'}
                
            # Get hostname and IP
            network_info['host'] = {
                'hostname': socket.gethostname(),
                'fqdn': socket.getfqdn(),
                'ip': socket.gethostbyname(socket.gethostname())
            }
            
        except Exception as e:
            self.logger.error(f"Error getting network info: {str(e)}")
            network_info['error'] = str(e)
            
        return network_info
        
    def _run_diagnostics(self) -> Dict[str, Any]:
        """Run system diagnostics"""
        diagnostics = {
            'timestamp': datetime.now().isoformat(),
            'checks': []
        }
        
        # Check disk space
        try:
            import shutil
            total, used, free = shutil.disk_usage('.')
            disk_status = 'OK' if free > 100 * 1024 * 1024 else 'LOW'  # 100MB minimum
            diagnostics['checks'].append({
                'check': 'disk_space',
                'status': disk_status,
                'details': {
                    'free': free,
                    'free_human': self._human_readable_size(free),
                    'required': '100MB'
                }
            })
        except Exception as e:
            diagnostics['checks'].append({
                'check': 'disk_space',
                'status': 'ERROR',
                'error': str(e)
            })
            
        # Check memory
        try:
            import psutil
            memory = psutil.virtual_memory()
            memory_status = 'OK' if memory.percent < 90 else 'HIGH'
            diagnostics['checks'].append({
                'check': 'memory',
                'status': memory_status,
                'details': {
                    'percent': memory.percent,
                    'available': memory.available,
                    'available_human': self._human_readable_size(memory.available)
                }
            })
        except Exception as e:
            diagnostics['checks'].append({
                'check': 'memory',
                'status': 'ERROR',
                'error': str(e)
            })
            
        # Check network connectivity
        try:
            import socket
            socket.create_connection(('8.8.8.8', 53), timeout=3)
            diagnostics['checks'].append({
                'check': 'network_connectivity',
                'status': 'OK',
                'details': {'connected': True}
            })
        except Exception as e:
            diagnostics['checks'].append({
                'check': 'network_connectivity',
                'status': 'ERROR',
                'error': str(e),
                'details': {'connected': False}
            })
            
        # Check required directories
        required_dirs = ['logs', 'captures', 'dictionaries', 'handshakes']
        for dir_name in required_dirs:
            if os.path.exists(dir_name):
                diagnostics['checks'].append({
                    'check': f'directory_{dir_name}',
                    'status': 'OK',
                    'details': {'exists': True}
                })
            else:
                diagnostics['checks'].append({
                    'check': f'directory_{dir_name}',
                    'status': 'WARNING',
                    'details': {'exists': False}
                })
                
        # Check configuration
        if os.path.exists(self.config.config_file):
            diagnostics['checks'].append({
                'check': 'configuration',
                'status': 'OK',
                'details': {'exists': True}
            })
        else:
            diagnostics['checks'].append({
                'check': 'configuration',
                'status': 'WARNING',
                'details': {'exists': False}
            })
            
        # Count successful checks
        status_counts = {'OK': 0, 'WARNING': 0, 'ERROR': 0}
        for check in diagnostics['checks']:
            status = check['status']
            if status in status_counts:
                status_counts[status] += 1
                
        diagnostics['summary'] = {
            'total_checks': len(diagnostics['checks']),
            'status_counts': status_counts,
            'overall_status': 'OK' if status_counts['ERROR'] == 0 else 'ERROR'
        }
        
        return diagnostics
        
    def _run_benchmark(self, benchmark_type: str) -> Dict[str, Any]:
        """Run system benchmark"""
        results = {
            'type': benchmark_type,
            'timestamp': datetime.now().isoformat(),
            'results': {}
        }
        
        if benchmark_type == 'cpu':
            # CPU benchmark
            import time
            
            def cpu_test():
                # Simple CPU test: calculate primes
                primes = []
                for num in range(2, 10000):
                    is_prime = True
                    for i in range(2, int(num ** 0.5) + 1):
                        if num % i == 0:
                            is_prime = False
                            break
                    if is_prime:
                        primes.append(num)
                return len(primes)
                
            # Run benchmark
            start_time = time.time()
            prime_count = cpu_test()
            end_time = time.time()
            
            results['results'] = {
                'time_taken': end_time - start_time,
                'primes_found': prime_count,
                'iterations_per_second': 10000 / (end_time - start_time)
            }
            
        elif benchmark_type == 'memory':
            # Memory benchmark
            import time
            
            def memory_test():
                # Allocate and manipulate large arrays
                size = 1000000
                array1 = list(range(size))
                array2 = [x * 2 for x in array1]
                array3 = [x + y for x, y in zip(array1, array2)]
                return sum(array3) / len(array3)
                
            start_time = time.time()
            avg = memory_test()
            end_time = time.time()
            
            results['results'] = {
                'time_taken': end_time - start_time,
                'average': avg,
                'operations_per_second': 1000000 / (end_time - start_time)
            }
            
        elif benchmark_type == 'disk':
            # Disk benchmark
            import time
            import tempfile
            
            test_file = tempfile.NamedTemporaryFile(delete=False)
            file_size = 10 * 1024 * 1024  # 10MB
            
            # Write test
            start_time = time.time()
            with open(test_file.name, 'wb') as f:
                f.write(os.urandom(file_size))
            write_time = time.time() - start_time
            
            # Read test
            start_time = time.time()
            with open(test_file.name, 'rb') as f:
                data = f.read()
            read_time = time.time() - start_time
            
            # Cleanup
            os.unlink(test_file.name)
            
            results['results'] = {
                'write_speed': file_size / write_time,
                'read_speed': file_size / read_time,
                'write_speed_human': self._human_readable_size(file_size / write_time) + '/s',
                'read_speed_human': self._human_readable_size(file_size / read_time) + '/s',
                'file_size': file_size,
                'write_time': write_time,
                'read_time': read_time
            }
            
        else:
            results['error'] = f'Unknown benchmark type: {benchmark_type}'
            
        return results
        
    def _human_readable_size(self, size: int) -> str:
        """Convert size to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
        
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename to prevent path traversal"""
        # Remove directory components
        filename = os.path.basename(filename)
        
        # Replace potentially dangerous characters
        dangerous_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in dangerous_chars:
            filename = filename.replace(char, '_')
            
        return filename
        
    def get_blueprint(self):
        """Get Flask blueprint"""
        return self.api_routes