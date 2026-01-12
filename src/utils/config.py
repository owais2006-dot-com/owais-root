# utils/config.py
"""
Configuration management for OWAIS-ROOT Framework
"""
import os
import yaml
import json
from typing import Dict, Any, Optional
from pathlib import Path

class Config:
    """Configuration manager for OWAIS-ROOT"""
    
    def __init__(self, config_file: str = None):
        """
        Initialize configuration
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file or self._find_config_file()
        self.config_data = self._load_config()
        self._setup_directories()
        
    def _find_config_file(self) -> str:
        """Find configuration file"""
        possible_paths = [
            'config.yaml',
            'config.yml',
            '/etc/owais-root/config.yaml',
            str(Path.home() / '.owais-root' / 'config.yaml'),
            'src/config.yaml'
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
                
        # Create default if not found
        default_config = self._get_default_config()
        os.makedirs('config', exist_ok=True)
        with open('config.yaml', 'w') as f:
            yaml.dump(default_config, f, default_flow_style=False)
        return 'config.yaml'
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            with open(self.config_file, 'r') as f:
                config = yaml.safe_load(f) or {}
                
            # Merge with defaults
            default_config = self._get_default_config()
            return self._deep_merge(default_config, config)
            
        except Exception as e:
            print(f"Error loading config: {e}, using defaults")
            return self._get_default_config()
            
    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries"""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
        
    def _setup_directories(self):
        """Create required directories"""
        dirs = [
            self.config_data.get('directories', {}).get('logs', 'logs'),
            self.config_data.get('directories', {}).get('captures', 'captures'),
            self.config_data.get('directories', {}).get('handshakes', 'handshakes'),
            self.config_data.get('directories', {}).get('wordlists', 'dictionaries'),
            self.config_data.get('directories', {}).get('exports', 'exports'),
            self.config_data.get('directories', {}).get('reports', 'reports'),
            self.config_data.get('directories', {}).get('uploads', 'uploads'),
        ]
        
        for directory in dirs:
            os.makedirs(directory, exist_ok=True)
            
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'app': {
                'name': 'OWAIS-ROOT WiFi Pentesting Framework',
                'version': '1.0.0',
                'description': 'Educational WiFi Security Testing Framework',
                'debug': False,
                'secret_key': 'change-this-in-production',
                'max_upload_size': 100 * 1024 * 1024,  # 100MB
            },
            'web': {
                'host': '127.0.0.1',
                'port': 8080,
                'debug': False,
                'threaded': True,
                'ssl_enabled': False,
                'ssl_cert': None,
                'ssl_key': None,
                'session_timeout': 3600,
            },
            'network': {
                'default_adapter': 'wlan0',
                'scan_duration': 10,
                'channel_hop_interval': 0.5,
                'max_scan_time': 300,
                'deauth_packets': 10,
                'handshake_timeout': 120,
                'pmkid_timeout': 300,
                'wps_timeout': 300,
            },
            'cracking': {
                'default_wordlist': 'dictionaries/rockyou.txt',
                'max_crack_time': 3600,
                'hashcat_path': '/usr/bin/hashcat',
                'aircrack_path': '/usr/bin/aircrack-ng',
                'john_path': '/usr/bin/john',
                'enable_gpu': True,
                'gpu_devices': '0',
                'optimization': '3',
            },
            'database': {
                'type': 'sqlite',
                'path': 'data/owais-root.db',
                'max_connections': 10,
                'retention_days': 30,
                'backup_enabled': True,
                'backup_interval': 24,  # hours
            },
            'modules': {
                'pmkid_attack': True,
                'evil_twin': True,
                'krack': True,
                'wps_attack': True,
                'deauth_attack': True,
                'beacon_flood': True,
                'packet_injection': True,
                'client_isolation': True,
                'mac_spoofing': True,
                'packet_analysis': True,
            },
            'security': {
                'require_authentication': False,
                'default_username': 'admin',
                'default_password': 'admin',
                'session_timeout': 3600,
                'max_login_attempts': 5,
                'block_time': 300,
                'allowed_ips': [],
                'rate_limit': 100,
                'rate_limit_window': 60,
            },
            'logging': {
                'level': 'INFO',
                'file': 'owais-root.log',
                'max_size': 10485760,  # 10MB
                'backup_count': 5,
                'enable_console': True,
                'enable_file': True,
                'enable_database': False,
            },
            'directories': {
                'logs': 'logs',
                'captures': 'captures',
                'handshakes': 'handshakes',
                'wordlists': 'dictionaries',
                'exports': 'exports',
                'reports': 'reports',
                'uploads': 'uploads',
                'templates': 'src/web/templates',
                'static': 'src/web/static',
            },
            'tools': {
                'aircrack_ng': '/usr/bin/aircrack-ng',
                'aireplay_ng': '/usr/bin/aireplay-ng',
                'airodump_ng': '/usr/bin/airodump-ng',
                'airmon_ng': '/usr/bin/airmon-ng',
                'iwconfig': '/usr/sbin/iwconfig',
                'iw': '/usr/bin/iw',
                'ifconfig': '/sbin/ifconfig',
                'hcxdumptool': '/usr/bin/hcxdumptool',
                'hcxpcaptool': '/usr/bin/hcxpcaptool',
                'hashcat': '/usr/bin/hashcat',
                'reaver': '/usr/bin/reaver',
                'bully': '/usr/bin/bully',
                'mdk3': '/usr/bin/mdk3',
                'mdk4': '/usr/bin/mdk4',
                'scapy': None,  # Python module
                'tshark': '/usr/bin/tshark',
                'nmap': '/usr/bin/nmap',
            },
        }
        
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value
        
        Args:
            key: Configuration key (dot notation supported)
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
                
        return value
        
    def set(self, key: str, value: Any):
        """
        Set configuration value
        
        Args:
            key: Configuration key (dot notation supported)
            value: Value to set
        """
        keys = key.split('.')
        config = self.config_data
        
        for i, k in enumerate(keys[:-1]):
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]
            
        config[keys[-1]] = value
        
    def save(self, config_file: str = None):
        """
        Save configuration to file
        
        Args:
            config_file: Path to save configuration
        """
        file_path = config_file or self.config_file
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        
        with open(file_path, 'w') as f:
            yaml.dump(self.config_data, f, default_flow_style=False)
            
    def reload(self):
        """Reload configuration from file"""
        self.config_data = self._load_config()
        
    @property
    def app_config(self) -> Dict[str, Any]:
        """Get app configuration"""
        return self.config_data.get('app', {})
        
    @property
    def web_config(self) -> Dict[str, Any]:
        """Get web configuration"""
        return self.config_data.get('web', {})
        
    @property
    def network_config(self) -> Dict[str, Any]:
        """Get network configuration"""
        return self.config_data.get('network', {})
        
    @property
    def cracking_config(self) -> Dict[str, Any]:
        """Get cracking configuration"""
        return self.config_data.get('cracking', {})
        
    @property
    def database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return self.config_data.get('database', {})
        
    @property
    def modules_config(self) -> Dict[str, Any]:
        """Get modules configuration"""
        return self.config_data.get('modules', {})
        
    @property
    def security_config(self) -> Dict[str, Any]:
        """Get security configuration"""
        return self.config_data.get('security', {})
        
    @property
    def logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return self.config_data.get('logging', {})
        
    @property
    def tools_config(self) -> Dict[str, Any]:
        """Get tools configuration"""
        return self.config_data.get('tools', {})
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return self.config_data.copy()
        
    def to_json(self) -> str:
        """Convert configuration to JSON string"""
        return json.dumps(self.config_data, indent=2)