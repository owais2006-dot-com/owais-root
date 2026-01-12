# database/db_manager.py
"""
Database manager for OWAIS-ROOT Framework
"""
import os
import sqlite3
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

from utils.logger import get_logger

class DatabaseManager:
    """Database manager for storing scan results, handshakes, and logs"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize database manager"""
        self.config = config
        self.logger = get_logger(__name__)
        self.db_path = config.get('path', 'data/owais-root.db')
        self.max_connections = config.get('max_connections', 10)
        self.retention_days = config.get('retention_days', 30)
        self.backup_enabled = config.get('backup_enabled', True)
        self.backup_interval = config.get('backup_interval', 24)
        
        # Thread lock for thread-safe operations
        self.lock = threading.RLock()
        
        # Create data directory
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        self.logger.info(f"Database initialized: {self.db_path}")
        
    def init_database(self):
        """Initialize database schema"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                # Enable foreign keys
                cursor.execute("PRAGMA foreign_keys = ON")
                
                # Create scans table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    adapter TEXT NOT NULL,
                    duration INTEGER,
                    networks_found INTEGER,
                    data TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                ''')
                
                # Create networks table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS networks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bssid TEXT NOT NULL,
                    ssid TEXT,
                    channel INTEGER,
                    signal INTEGER,
                    encryption TEXT,
                    band TEXT,
                    frequency INTEGER,
                    security_level TEXT,
                    wps BOOLEAN DEFAULT 0,
                    first_seen TEXT,
                    last_seen TEXT,
                    scan_id INTEGER,
                    data TEXT,
                    FOREIGN KEY (scan_id) REFERENCES scans (id) ON DELETE CASCADE,
                    UNIQUE(bssid, scan_id)
                )
                ''')
                
                # Create clients table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mac TEXT NOT NULL,
                    ap_mac TEXT NOT NULL,
                    first_seen TEXT,
                    last_seen TEXT,
                    packet_count INTEGER DEFAULT 0,
                    manufacturer TEXT,
                    vendor TEXT,
                    network_id INTEGER,
                    FOREIGN KEY (network_id) REFERENCES networks (id) ON DELETE CASCADE,
                    UNIQUE(mac, ap_mac)
                )
                ''')
                
                # Create handshakes table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS handshakes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    bssid TEXT NOT NULL,
                    essid TEXT,
                    channel INTEGER,
                    file_path TEXT NOT NULL,
                    file_size INTEGER,
                    hash TEXT,
                    valid BOOLEAN DEFAULT 0,
                    captured_by TEXT,
                    capture_duration INTEGER,
                    data TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                ''')
                
                # Create crack_results table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS crack_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    handshake_id INTEGER,
                    wordlist TEXT,
                    attack_mode TEXT,
                    password TEXT,
                    attempts INTEGER,
                    time_taken REAL,
                    success BOOLEAN DEFAULT 0,
                    error TEXT,
                    data TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (handshake_id) REFERENCES handshakes (id) ON DELETE CASCADE
                )
                ''')
                
                # Create attacks table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS attacks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attack_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    attack_type TEXT NOT NULL,
                    target TEXT,
                    adapter TEXT,
                    status TEXT,
                    result TEXT,
                    data TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(attack_id)
                )
                ''')
                
                # Create logs table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    module TEXT,
                    function TEXT,
                    line INTEGER,
                    message TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                ''')
                
                # Create reports table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    report_type TEXT NOT NULL,
                    title TEXT,
                    description TEXT,
                    data TEXT NOT NULL,
                    format TEXT,
                    file_path TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(report_id)
                )
                ''')
                
                # Create settings table
                cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    description TEXT,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_networks_bssid ON networks(bssid)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_networks_ssid ON networks(ssid)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_handshakes_bssid ON handshakes(bssid)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_attacks_attack_id ON attacks(attack_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_level ON logs(level)')
                
                conn.commit()
                self.logger.info("Database schema initialized")
                
            except Exception as e:
                self.logger.error(f"Database initialization failed: {str(e)}")
                raise
            finally:
                conn.close()
                
    def save_scan(self, scan_data: Dict[str, Any]) -> int:
        """Save scan results to database"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                INSERT INTO scans (timestamp, adapter, duration, networks_found, data)
                VALUES (?, ?, ?, ?, ?)
                ''', (
                    scan_data.get('timestamp', datetime.now().isoformat()),
                    scan_data.get('adapter', 'unknown'),
                    scan_data.get('duration', 0),
                    scan_data.get('networks_found', 0),
                    json.dumps(scan_data, default=str)
                ))
                
                scan_id = cursor.lastrowid
                
                # Save networks
                networks = scan_data.get('networks', [])
                for network in networks:
                    cursor.execute('''
                    INSERT OR REPLACE INTO networks 
                    (bssid, ssid, channel, signal, encryption, band, frequency, 
                     security_level, wps, first_seen, last_seen, scan_id, data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        network.get('bssid'),
                        network.get('ssid'),
                        network.get('channel'),
                        network.get('signal'),
                        network.get('encryption'),
                        network.get('band'),
                        network.get('frequency'),
                        network.get('security_level'),
                        1 if network.get('wps') else 0,
                        network.get('first_seen', datetime.now().isoformat()),
                        network.get('last_seen', datetime.now().isoformat()),
                        scan_id,
                        json.dumps(network, default=str)
                    ))
                    
                conn.commit()
                self.logger.debug(f"Scan saved with ID: {scan_id}")
                return scan_id
                
            except Exception as e:
                self.logger.error(f"Failed to save scan: {str(e)}")
                return -1
            finally:
                conn.close()
                
    def save_handshake(self, handshake_data: Dict[str, Any]) -> int:
        """Save handshake capture to database"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                file_path = handshake_data.get('file_path')
                file_size = 0
                if file_path and os.path.exists(file_path):
                    file_size = os.path.getsize(file_path)
                    
                cursor.execute('''
                INSERT INTO handshakes 
                (timestamp, bssid, essid, channel, file_path, file_size, hash, 
                 valid, captured_by, capture_duration, data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    handshake_data.get('timestamp', datetime.now().isoformat()),
                    handshake_data.get('bssid'),
                    handshake_data.get('essid'),
                    handshake_data.get('channel'),
                    file_path,
                    file_size,
                    handshake_data.get('hash'),
                    1 if handshake_data.get('valid', False) else 0,
                    handshake_data.get('captured_by', 'system'),
                    handshake_data.get('capture_duration', 0),
                    json.dumps(handshake_data, default=str)
                ))
                
                handshake_id = cursor.lastrowid
                conn.commit()
                self.logger.debug(f"Handshake saved with ID: {handshake_id}")
                return handshake_id
                
            except Exception as e:
                self.logger.error(f"Failed to save handshake: {str(e)}")
                return -1
            finally:
                conn.close()
                
    def save_crack_result(self, crack_data: Dict[str, Any]) -> int:
        """Save crack result to database"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                INSERT INTO crack_results 
                (timestamp, handshake_id, wordlist, attack_mode, password, 
                 attempts, time_taken, success, error, data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    crack_data.get('timestamp', datetime.now().isoformat()),
                    crack_data.get('handshake_id'),
                    crack_data.get('wordlist'),
                    crack_data.get('attack_mode'),
                    crack_data.get('password'),
                    crack_data.get('attempts', 0),
                    crack_data.get('time_taken', 0.0),
                    1 if crack_data.get('success', False) else 0,
                    crack_data.get('error'),
                    json.dumps(crack_data, default=str)
                ))
                
                result_id = cursor.lastrowid
                conn.commit()
                self.logger.debug(f"Crack result saved with ID: {result_id}")
                return result_id
                
            except Exception as e:
                self.logger.error(f"Failed to save crack result: {str(e)}")
                return -1
            finally:
                conn.close()
                
    def save_attack(self, attack_data: Dict[str, Any]) -> int:
        """Save attack information to database"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                INSERT OR REPLACE INTO attacks 
                (attack_id, timestamp, attack_type, target, adapter, status, result, data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    attack_data.get('attack_id'),
                    attack_data.get('timestamp', datetime.now().isoformat()),
                    attack_data.get('attack_type'),
                    attack_data.get('target'),
                    attack_data.get('adapter'),
                    attack_data.get('status', 'running'),
                    json.dumps(attack_data.get('result', {}), default=str),
                    json.dumps(attack_data, default=str)
                ))
                
                attack_id = cursor.lastrowid
                conn.commit()
                self.logger.debug(f"Attack saved with ID: {attack_id}")
                return attack_id
                
            except Exception as e:
                self.logger.error(f"Failed to save attack: {str(e)}")
                return -1
            finally:
                conn.close()
                
    def save_log(self, log_data: Dict[str, Any]) -> int:
        """Save log entry to database"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                INSERT INTO logs (timestamp, level, module, function, line, message)
                VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    log_data.get('timestamp', datetime.now().isoformat()),
                    log_data.get('level', 'INFO'),
                    log_data.get('module'),
                    log_data.get('function'),
                    log_data.get('line'),
                    log_data.get('message', '')
                ))
                
                log_id = cursor.lastrowid
                conn.commit()
                return log_id
                
            except Exception:
                return -1
            finally:
                conn.close()
                
    def get_scans(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get recent scans"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                SELECT * FROM scans 
                ORDER BY timestamp DESC 
                LIMIT ? OFFSET ?
                ''', (limit, offset))
                
                rows = cursor.fetchall()
                scans = []
                for row in rows:
                    scan = dict(row)
                    scan['data'] = json.loads(scan['data']) if scan['data'] else {}
                    scans.append(scan)
                    
                return scans
            except Exception as e:
                self.logger.error(f"Failed to get scans: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_networks(self, bssid: str = None, ssid: str = None, 
                    limit: int = 100) -> List[Dict[str, Any]]:
        """Get networks with optional filters"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = 'SELECT * FROM networks WHERE 1=1'
                params = []
                
                if bssid:
                    query += ' AND bssid = ?'
                    params.append(bssid)
                    
                if ssid:
                    query += ' AND ssid LIKE ?'
                    params.append(f'%{ssid}%')
                    
                query += ' ORDER BY last_seen DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                networks = []
                for row in rows:
                    network = dict(row)
                    network['data'] = json.loads(network['data']) if network['data'] else {}
                    networks.append(network)
                    
                return networks
            except Exception as e:
                self.logger.error(f"Failed to get networks: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_handshakes(self, bssid: str = None, valid_only: bool = False,
                      limit: int = 100) -> List[Dict[str, Any]]:
        """Get captured handshakes"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = 'SELECT * FROM handshakes WHERE 1=1'
                params = []
                
                if bssid:
                    query += ' AND bssid = ?'
                    params.append(bssid)
                    
                if valid_only:
                    query += ' AND valid = 1'
                    
                query += ' ORDER BY timestamp DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                handshakes = []
                for row in rows:
                    handshake = dict(row)
                    handshake['data'] = json.loads(handshake['data']) if handshake['data'] else {}
                    handshakes.append(handshake)
                    
                return handshakes
            except Exception as e:
                self.logger.error(f"Failed to get handshakes: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_crack_results(self, handshake_id: int = None, 
                         success_only: bool = False,
                         limit: int = 100) -> List[Dict[str, Any]]:
        """Get crack results"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = 'SELECT * FROM crack_results WHERE 1=1'
                params = []
                
                if handshake_id:
                    query += ' AND handshake_id = ?'
                    params.append(handshake_id)
                    
                if success_only:
                    query += ' AND success = 1'
                    
                query += ' ORDER BY timestamp DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                results = []
                for row in rows:
                    result = dict(row)
                    result['data'] = json.loads(result['data']) if result['data'] else {}
                    results.append(result)
                    
                return results
            except Exception as e:
                self.logger.error(f"Failed to get crack results: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_active_attacks(self) -> List[Dict[str, Any]]:
        """Get active attacks"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                SELECT * FROM attacks 
                WHERE status IN ('running', 'starting', 'pending')
                ORDER BY timestamp DESC
                ''')
                
                rows = cursor.fetchall()
                attacks = []
                for row in rows:
                    attack = dict(row)
                    attack['data'] = json.loads(attack['data']) if attack['data'] else {}
                    attack['result'] = json.loads(attack['result']) if attack['result'] else {}
                    attacks.append(attack)
                    
                return attacks
            except Exception as e:
                self.logger.error(f"Failed to get active attacks: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_logs(self, level: str = None, module: str = None,
                start_date: str = None, end_date: str = None,
                limit: int = 1000) -> List[Dict[str, Any]]:
        """Get log entries with filters"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = 'SELECT * FROM logs WHERE 1=1'
                params = []
                
                if level:
                    query += ' AND level = ?'
                    params.append(level.upper())
                    
                if module:
                    query += ' AND module LIKE ?'
                    params.append(f'%{module}%')
                    
                if start_date:
                    query += ' AND timestamp >= ?'
                    params.append(start_date)
                    
                if end_date:
                    query += ' AND timestamp <= ?'
                    params.append(end_date)
                    
                query += ' ORDER BY timestamp DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
            except Exception as e:
                self.logger.error(f"Failed to get logs: {str(e)}")
                return []
            finally:
                conn.close()
                
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                stats = {}
                
                # Count records
                tables = ['scans', 'networks', 'handshakes', 'crack_results', 'attacks', 'logs']
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    stats[f'{table}_count'] = cursor.fetchone()[0]
                    
                # Get latest scan
                cursor.execute('SELECT MAX(timestamp) FROM scans')
                stats['latest_scan'] = cursor.fetchone()[0]
                
                # Get successful cracks
                cursor.execute('SELECT COUNT(*) FROM crack_results WHERE success = 1')
                stats['successful_cracks'] = cursor.fetchone()[0]
                
                # Get valid handshakes
                cursor.execute('SELECT COUNT(*) FROM handshakes WHERE valid = 1')
                stats['valid_handshakes'] = cursor.fetchone()[0]
                
                # Get active attacks
                cursor.execute('''
                SELECT COUNT(*) FROM attacks 
                WHERE status IN ('running', 'starting', 'pending')
                ''')
                stats['active_attacks'] = cursor.fetchone()[0]
                
                # Get database size
                if os.path.exists(self.db_path):
                    stats['database_size'] = os.path.getsize(self.db_path)
                    stats['database_size_human'] = self._human_readable_size(stats['database_size'])
                else:
                    stats['database_size'] = 0
                    stats['database_size_human'] = '0 B'
                    
                return stats
            except Exception as e:
                self.logger.error(f"Failed to get statistics: {str(e)}")
                return {}
            finally:
                conn.close()
                
    def cleanup_old_records(self, days: int = None) -> Dict[str, int]:
        """Cleanup old records"""
        with self.lock:
            try:
                if days is None:
                    days = self.retention_days
                    
                cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                deleted_counts = {}
                
                # Delete old scans (cascades to networks)
                cursor.execute('DELETE FROM scans WHERE timestamp < ?', (cutoff_date,))
                deleted_counts['scans'] = cursor.rowcount
                
                # Delete old handshakes
                cursor.execute('DELETE FROM handshakes WHERE timestamp < ?', (cutoff_date,))
                deleted_counts['handshakes'] = cursor.rowcount
                
                # Delete old attacks
                cursor.execute('DELETE FROM attacks WHERE timestamp < ?', (cutoff_date,))
                deleted_counts['attacks'] = cursor.rowcount
                
                # Delete old logs
                cursor.execute('DELETE FROM logs WHERE timestamp < ?', (cutoff_date,))
                deleted_counts['logs'] = cursor.rowcount
                
                conn.commit()
                
                # Vacuum database to reclaim space
                cursor.execute('VACUUM')
                
                self.logger.info(f"Cleaned up {sum(deleted_counts.values())} old records")
                return deleted_counts
                
            except Exception as e:
                self.logger.error(f"Failed to cleanup old records: {str(e)}")
                return {}
            finally:
                conn.close()
                
    def backup_database(self, backup_dir: str = 'backups') -> Optional[str]:
        """Create database backup"""
        if not self.backup_enabled or not os.path.exists(self.db_path):
            return None
            
        try:
            os.makedirs(backup_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(backup_dir, f'owais-root_{timestamp}.db')
            
            with sqlite3.connect(self.db_path) as src:
                with sqlite3.connect(backup_file) as dst:
                    src.backup(dst)
                    
            self.logger.info(f"Database backed up to: {backup_file}")
            return backup_file
            
        except Exception as e:
            self.logger.error(f"Failed to backup database: {str(e)}")
            return None
            
    def _human_readable_size(self, size: int) -> str:
        """Convert bytes to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
        
    def close(self):
        """Close database connection"""
        pass  # SQLite handles connection pooling automatically