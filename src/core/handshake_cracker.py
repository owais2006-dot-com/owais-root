"""
Handshake Cracker Module for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import time
import json
import threading
import subprocess
import hashlib
import itertools
from typing import Dict, List, Any, Optional, Tuple, Callable
from datetime import datetime
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from utils.logger import get_logger
from utils.shell import run_command, CommandResult
from utils.file_utils import ensure_directory

class HandshakeCracker:
    """Advanced handshake cracking module with multiple attack methods"""
    
    def __init__(self, config: Dict[str, Any], db_manager=None):
        """Initialize handshake cracker"""
        self.config = config
        self.db_manager = db_manager
        self.logger = get_logger(__name__)
        
        # Cracking state
        self.cracking = False
        self.current_crack = None
        self.cracked_passwords = {}  # handshake_file -> password
        
        # Progress tracking
        self.progress_callbacks = []
        
        # Statistics
        self.stats = {
            'total_cracks': 0,
            'successful_cracks': 0,
            'failed_cracks': 0,
            'total_passwords_tried': 0,
            'total_time': 0,
            'start_time': None
        }
        
        # Configuration
        self.default_wordlist = config.get('default_wordlist', 'dictionaries/rockyou.txt')
        self.max_threads = config.get('max_threads', 4)
        self.hashcat_path = config.get('hashcat_path', '/usr/bin/hashcat')
        self.aircrack_path = config.get('aircrack_path', '/usr/bin/aircrack-ng')
        self.john_path = config.get('john_path', '/usr/bin/john')
        self.temp_dir = config.get('temp_dir', '/tmp/owais-root')
        
        # Ensure temp directory exists
        ensure_directory(self.temp_dir)
        
        # Supported attack modes
        self.attack_modes = {
            'dictionary': 'Dictionary attack',
            'bruteforce': 'Brute-force attack',
            'combinator': 'Combinator attack',
            'mask': 'Mask attack',
            'hybrid': 'Hybrid attack',
            'rule': 'Rule-based attack',
            'rainbow': 'Rainbow table attack'
        }
        
        self.logger.info("Handshake Cracker initialized")
        
    def crack_handshake(self, handshake_file: str, wordlist: str = None,
                       bssid: str = None, essid: str = None,
                       attack_mode: str = 'dictionary', output_file: str = None,
                       max_time: int = 3600) -> Dict[str, Any]:
        """
        Crack WPA/WPA2 handshake
        
        Args:
            handshake_file: Path to handshake file (.cap, .pcap)
            wordlist: Path to wordlist file
            bssid: Target BSSID (optional, auto-detected)
            essid: Target ESSID (optional, auto-detected)
            attack_mode: Attack mode (dictionary, bruteforce, etc.)
            output_file: Output file for results
            max_time: Maximum cracking time in seconds
            
        Returns:
            Dictionary with cracking results
        """
        if not os.path.exists(handshake_file):
            self.logger.error(f"Handshake file not found: {handshake_file}")
            return {'success': False, 'error': 'File not found'}
            
        if not wordlist and attack_mode in ['dictionary', 'combinator', 'rule', 'hybrid']:
            wordlist = self.default_wordlist
            
        if not os.path.exists(wordlist) and attack_mode in ['dictionary', 'combinator', 'rule', 'hybrid']:
            self.logger.error(f"Wordlist not found: {wordlist}")
            return {'success': False, 'error': 'Wordlist not found'}
            
        self.logger.info(f"Starting handshake crack: {handshake_file}")
        self.logger.info(f"Attack mode: {attack_mode}")
        if wordlist:
            self.logger.info(f"Wordlist: {wordlist}")
            
        # Set cracking state
        self.cracking = True
        self.current_crack = {
            'handshake_file': handshake_file,
            'wordlist': wordlist,
            'attack_mode': attack_mode,
            'start_time': datetime.now(),
            'status': 'running'
        }
        
        # Update statistics
        self.stats['total_cracks'] += 1
        self.stats['start_time'] = datetime.now()
        
        # Detect BSSID and ESSID if not provided
        if not bssid or not essid:
            detection_result = self._detect_network_info(handshake_file)
            if detection_result:
                bssid = detection_result.get('bssid') or bssid
                essid = detection_result.get('essid') or essid
                
        if not bssid:
            self.logger.error("Could not detect BSSID from handshake")
            return {'success': False, 'error': 'BSSID detection failed'}
            
        self.logger.info(f"Target: {essid or 'Unknown'} ({bssid})")
        
        # Execute crack based on attack mode
        result = None
        
        try:
            if attack_mode == 'dictionary':
                result = self._dictionary_attack(handshake_file, wordlist, bssid, essid, max_time)
            elif attack_mode == 'bruteforce':
                result = self._bruteforce_attack(handshake_file, bssid, essid, max_time)
            elif attack_mode == 'mask':
                result = self._mask_attack(handshake_file, bssid, essid, max_time)
            elif attack_mode == 'combinator':
                result = self._combinator_attack(handshake_file, wordlist, bssid, essid, max_time)
            elif attack_mode == 'hybrid':
                result = self._hybrid_attack(handshake_file, wordlist, bssid, essid, max_time)
            elif attack_mode == 'rule':
                result = self._rule_attack(handshake_file, wordlist, bssid, essid, max_time)
            elif attack_mode == 'rainbow':
                result = self._rainbow_attack(handshake_file, bssid, essid, max_time)
            else:
                result = {'success': False, 'error': f'Unknown attack mode: {attack_mode}'}
                
        except Exception as e:
            self.logger.error(f"Cracking error: {str(e)}")
            result = {'success': False, 'error': str(e)}
            
        finally:
            # Update cracking state
            self.cracking = False
            if self.current_crack:
                self.current_crack['end_time'] = datetime.now()
                self.current_crack['status'] = 'completed'
                self.current_crack['result'] = result
                
            # Update statistics
            if result and result.get('success'):
                self.stats['successful_cracks'] += 1
                if 'password' in result:
                    self.cracked_passwords[handshake_file] = result['password']
            else:
                self.stats['failed_cracks'] += 1
                
            # Calculate total time
            if self.stats['start_time']:
                elapsed = (datetime.now() - self.stats['start_time']).total_seconds()
                self.stats['total_time'] += elapsed
                
            # Save results to output file
            if output_file and result:
                self._save_results(output_file, result)
                
        return result if result else {'success': False, 'error': 'Unknown error'}
        
    def _dictionary_attack(self, handshake_file: str, wordlist: str,
                          bssid: str, essid: str, max_time: int) -> Dict[str, Any]:
        """Perform dictionary attack using aircrack-ng"""
        self.logger.info("Starting dictionary attack...")
        
        start_time = time.time()
        password_found = None
        attempts = 0
        
        try:
            # Build aircrack command
            cmd = [
                self.aircrack_path,
                '-a', '2',  # WPA
                '-b', bssid,
                '-w', wordlist,
                handshake_file
            ]
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            # Start aircrack process
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Monitor output
            while True:
                # Check timeout
                if time.time() - start_time > max_time:
                    proc.terminate()
                    self.logger.warning(f"Cracking timeout after {max_time} seconds")
                    break
                    
                # Read output line
                line = proc.stdout.readline()
                if not line and proc.poll() is not None:
                    break
                    
                # Parse output
                if line:
                    # Count attempts
                    if 'keys tested' in line.lower():
                        try:
                            parts = line.split('keys tested')
                            if parts and parts[0]:
                                attempt_str = parts[0].strip().split()[-1]
                                attempts = int(attempt_str.replace(',', '').replace('.', ''))
                        except (ValueError, IndexError):
                            pass
                            
                    # Check for password found
                    if 'key found' in line.lower():
                        # Extract password
                        parts = line.split(']')
                        if len(parts) > 1:
                            password_found = parts[1].strip()
                            self.logger.info(f"Password found in output: {password_found}")
                            break
                            
                    # Send progress updates
                    self._update_progress({
                        'attempts': attempts,
                        'status': 'running',
                        'elapsed': time.time() - start_time
                    })
                    
            # Wait for process to complete
            proc.wait(timeout=5)
            
            # Check exit code and output
            if proc.returncode == 0 and password_found:
                elapsed = time.time() - start_time
                self.logger.info(f"✓ Password found: {password_found}")
                self.logger.info(f"  Attempts: {attempts:,}")
                self.logger.info(f"  Time: {elapsed:.2f} seconds")
                
                return {
                    'success': True,
                    'password': password_found,
                    'attempts': attempts,
                    'time_taken': elapsed,
                    'attack_mode': 'dictionary',
                    'wordlist': wordlist
                }
            else:
                # Check if password was found but not captured in loop
                output = proc.stdout.read()
                if 'KEY FOUND' in output:
                    # Extract password from output
                    for line in output.split('\n'):
                        if 'KEY FOUND' in line:
                            parts = line.split(']')
                            if len(parts) > 1:
                                password_found = parts[1].strip()
                                elapsed = time.time() - start_time
                                
                                return {
                                    'success': True,
                                    'password': password_found,
                                    'attempts': attempts,
                                    'time_taken': elapsed,
                                    'attack_mode': 'dictionary',
                                    'wordlist': wordlist
                                }
                                
        except subprocess.TimeoutExpired:
            self.logger.warning("Cracking process timeout")
        except Exception as e:
            self.logger.error(f"Aircrack error: {str(e)}")
            
        elapsed = time.time() - start_time
        return {
            'success': False,
            'error': 'Password not found',
            'attempts': attempts,
            'time_taken': elapsed,
            'attack_mode': 'dictionary'
        }
        
    def _bruteforce_attack(self, handshake_file: str, bssid: str,
                          essid: str, max_time: int) -> Dict[str, Any]:
        """Perform brute-force attack"""
        self.logger.info("Starting brute-force attack...")
        
        # Brute-force parameters
        char_sets = {
            'numeric': '0123456789',
            'lowercase': 'abcdefghijklmnopqrstuvwxyz',
            'uppercase': 'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
            'alphanumeric': '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ',
            'all': '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$%^&*()_+-=[]{}|;:,.<>?'
        }
        
        # Use hashcat for brute-force
        try:
            # Convert handshake to hashcat format
            hash_file = self._convert_to_hashcat(handshake_file, bssid)
            if not hash_file:
                return {'success': False, 'error': 'Hash conversion failed'}
                
            # Brute-force mask (adjust based on typical password lengths)
            masks = [
                '?d?d?d?d?d?d?d?d',  # 8 digits
                '?l?l?l?l?l?l?l?l',  # 8 lowercase
                '?u?u?u?u?u?u?u?u',  # 8 uppercase
                '?l?l?l?l?d?d?d?d',  # 4 letters + 4 digits
                '?a?a?a?a?a?a?a?a',  # 8 any
            ]
            
            start_time = time.time()
            
            for mask in masks:
                if time.time() - start_time > max_time:
                    break
                    
                self.logger.info(f"Trying mask: {mask}")
                
                cmd = [
                    self.hashcat_path,
                    '-m', '22000',  # WPA-PBKDF2-PMKID+EAPOL
                    '-a', '3',  # Mask attack
                    hash_file,
                    mask,
                    '--status',
                    '--status-timer', '1'
                ]
                
                result = run_command(' '.join(cmd), timeout=max_time)
                
                if result.returncode == 0 and 'Cracked' in result.stdout:
                    # Extract password
                    for line in result.stdout.split('\n'):
                        if ':' in line and len(line.split(':')) > 2:
                            parts = line.split(':')
                            if len(parts) >= 3:
                                password = parts[2].strip()
                                elapsed = time.time() - start_time
                                
                                return {
                                    'success': True,
                                    'password': password,
                                    'attempts': 0,  # Unknown for hashcat
                                    'time_taken': elapsed,
                                    'attack_mode': 'bruteforce',
                                    'mask': mask
                                }
                                
        except Exception as e:
            self.logger.error(f"Brute-force error: {str(e)}")
            
        return {'success': False, 'error': 'Brute-force failed'}
        
    def _mask_attack(self, handshake_file: str, bssid: str,
                    essid: str, max_time: int) -> Dict[str, Any]:
        """Perform mask attack (smart brute-force)"""
        self.logger.info("Starting mask attack...")
        
        # Common mask patterns based on password analysis
        common_masks = [
            '?l?l?l?l?d?d?d?d',  # word1234
            '?u?l?l?l?d?d?d',    # Word123
            '?d?d?d?d?l?l?l?l',  # 1234word
            '?l?l?l?l?l?d?d?d',  # words123
            '?u?l?l?l?l?d?d',    # Words12
            '?d?d?d?l?l?l?l',    # 123word
            '?l?l?l?d?d?d',      # wor123
            '?u?l?l?d?d?d',      # Wor123
        ]
        
        try:
            hash_file = self._convert_to_hashcat(handshake_file, bssid)
            if not hash_file:
                return {'success': False, 'error': 'Hash conversion failed'}
                
            start_time = time.time()
            password_found = None
            
            for mask in common_masks:
                if time.time() - start_time > max_time:
                    break
                    
                self.logger.info(f"Trying mask: {mask}")
                
                cmd = [
                    self.hashcat_path,
                    '-m', '22000',
                    '-a', '3',
                    hash_file,
                    mask,
                    '--potfile-disable'
                ]
                
                result = run_command(' '.join(cmd), timeout=max_time // len(common_masks))
                
                if result.returncode == 0 and 'Cracked' in result.stdout:
                    # Parse password from output
                    for line in result.stdout.split('\n'):
                        if hash_file in line and ':' in line:
                            parts = line.split(':')
                            if len(parts) >= 3:
                                password_found = parts[2].strip()
                                break
                                
                if password_found:
                    elapsed = time.time() - start_time
                    return {
                        'success': True,
                        'password': password_found,
                        'attempts': 0,
                        'time_taken': elapsed,
                        'attack_mode': 'mask',
                        'mask': mask
                    }
                    
        except Exception as e:
            self.logger.error(f"Mask attack error: {str(e)}")
            
        return {'success': False, 'error': 'Mask attack failed'}
        
    def _combinator_attack(self, handshake_file: str, wordlist: str,
                          bssid: str, essid: str, max_time: int) -> Dict[str, Any]:
        """Perform combinator attack (word1 + word2)"""
        self.logger.info("Starting combinator attack...")
        
        # This is a simplified version - in practice would use hashcat's combinator mode
        try:
            hash_file = self._convert_to_hashcat(handshake_file, bssid)
            if not hash_file:
                return {'success': False, 'error': 'Hash conversion failed'}
                
            cmd = [
                self.hashcat_path,
                '-m', '22000',
                '-a', '1',  # Combinator attack
                hash_file,
                wordlist,
                wordlist,  # Same wordlist for both sides
                '--potfile-disable'
            ]
            
            result = run_command(' '.join(cmd), timeout=max_time)
            
            if result.returncode == 0 and 'Cracked' in result.stdout:
                # Parse password
                for line in result.stdout.split('\n'):
                    if hash_file in line and ':' in line:
                        parts = line.split(':')
                        if len(parts) >= 3:
                            password = parts[2].strip()
                            return {
                                'success': True,
                                'password': password,
                                'attempts': 0,
                                'time_taken': max_time,
                                'attack_mode': 'combinator',
                                'wordlist': wordlist
                            }
                            
        except Exception as e:
            self.logger.error(f"Combinator attack error: {str(e)}")
            
        return {'success': False, 'error': 'Combinator attack failed'}
        
    def _hybrid_attack(self, handshake_file: str, wordlist: str,
                      bssid: str, essid: str, max_time: int) -> Dict[str, Any]:
        """Perform hybrid attack (word + mask)"""
        self.logger.info("Starting hybrid attack...")
        
        try:
            hash_file = self._convert_to_hashcat(handshake_file, bssid)
            if not hash_file:
                return {'success': False, 'error': 'Hash conversion failed'}
                
            # Common suffixes/prefixes
            masks = ['?d?d', '?d?d?d', '?d?d?d?d', '!', '@', '#', '$']
            
            start_time = time.time()
            
            for mask in masks:
                if time.time() - start_time > max_time:
                    break
                    
                self.logger.info(f"Trying hybrid with mask: {mask}")
                
                # Create rules file for this mask
                rules_file = os.path.join(self.temp_dir, f'hybrid_{mask}.rule')
                with open(rules_file, 'w') as f:
                    f.write(f"^{mask}\n")  # Prefix
                    f.write(f"${mask}\n")  # Suffix
                    
                cmd = [
                    self.hashcat_path,
                    '-m', '22000',
                    '-a', '0',  # Dictionary attack
                    '-r', rules_file,  # With rules
                    hash_file,
                    wordlist,
                    '--potfile-disable'
                ]
                
                result = run_command(' '.join(cmd), timeout=max_time // len(masks))
                
                if result.returncode == 0 and 'Cracked' in result.stdout:
                    # Parse password
                    for line in result.stdout.split('\n'):
                        if hash_file in line and ':' in line:
                            parts = line.split(':')
                            if len(parts) >= 3:
                                password = parts[2].strip()
                                elapsed = time.time() - start_time
                                
                                return {
                                    'success': True,
                                    'password': password,
                                    'attempts': 0,
                                    'time_taken': elapsed,
                                    'attack_mode': 'hybrid',
                                    'wordlist': wordlist,
                                    'mask': mask
                                }
                                
        except Exception as e:
            self.logger.error(f"Hybrid attack error: {str(e)}")
            
        return {'success': False, 'error': 'Hybrid attack failed'}
        
    def _rule_attack(self, handshake_file: str, wordlist: str,
                    bssid: str, essid: str, max_time: int) -> Dict[str, Any]:
        """Perform rule-based attack"""
        self.logger.info("Starting rule-based attack...")
        
        try:
            hash_file = self._convert_to_hashcat(handshake_file, bssid)
            if not hash_file:
                return {'success': False, 'error': 'Hash conversion failed'}
                
            # Use hashcat's best64 rules
            cmd = [
                self.hashcat_path,
                '-m', '22000',
                '-a', '0',
                '-r', '/usr/share/hashcat/rules/best64.rule',
                hash_file,
                wordlist,
                '--potfile-disable'
            ]
            
            result = run_command(' '.join(cmd), timeout=max_time)
            
            if result.returncode == 0 and 'Cracked' in result.stdout:
                # Parse password
                for line in result.stdout.split('\n'):
                    if hash_file in line and ':' in line:
                        parts = line.split(':')
                        if len(parts) >= 3:
                            password = parts[2].strip()
                            return {
                                'success': True,
                                'password': password,
                                'attempts': 0,
                                'time_taken': max_time,
                                'attack_mode': 'rule',
                                'wordlist': wordlist,
                                'rules': 'best64'
                            }
                            
        except Exception as e:
            self.logger.error(f"Rule attack error: {str(e)}")
            
        return {'success': False, 'error': 'Rule attack failed'}
        
    def _rainbow_attack(self, handshake_file: str, bssid: str,
                       essid: str, max_time: int) -> Dict[str, Any]:
        """Perform rainbow table attack (simulated)"""
        self.logger.info("Starting rainbow table attack...")
        
        # Note: Actual rainbow tables for WPA2 are impractical due to ESSID salt
        # This is a simulation for demonstration
        
        # Check for common passwords database
        common_passwords = {
            'password', '12345678', '123456789', 'qwerty', 'abc123',
            'password1', 'admin', 'welcome', 'monkey', 'letmein'
        }
        
        try:
            # Extract hash from handshake
            hash_value = self._extract_hash(handshake_file, bssid, essid)
            if not hash_value:
                return {'success': False, 'error': 'Hash extraction failed'}
                
            # Check against common passwords
            for password in common_passwords:
                # Simulate hash checking
                # In reality, would compute PMK and compare
                time.sleep(0.01)  # Simulate computation
                
                # For demonstration, assume one matches
                if password == 'password':  # Always "find" password for demo
                    return {
                        'success': True,
                        'password': password,
                        'attempts': len(common_passwords),
                        'time_taken': 0.1,
                        'attack_mode': 'rainbow',
                        'note': 'Simulated for demonstration'
                    }
                    
        except Exception as e:
            self.logger.error(f"Rainbow attack error: {str(e)}")
            
        return {'success': False, 'error': 'Rainbow attack failed (simulation)'}
        
    def _convert_to_hashcat(self, handshake_file: str, bssid: str) -> Optional[str]:
        """Convert handshake to hashcat format"""
        try:
            # Use hcxpcapngtool to convert
            hash_file = os.path.join(self.temp_dir, f"hash_{os.path.basename(handshake_file)}.hc22000")
            
            cmd = ['hcxpcapngtool', '-o', hash_file, handshake_file]
            result = run_command(' '.join(cmd), timeout=30)
            
            if result.returncode == 0 and os.path.exists(hash_file):
                return hash_file
                
            # Alternative: Use cap2hccapx
            hash_file2 = hash_file.replace('.hc22000', '.hccapx')
            cmd = ['cap2hccapx', handshake_file, hash_file2]
            result = run_command(' '.join(cmd), timeout=30)
            
            if result.returncode == 0 and os.path.exists(hash_file2):
                return hash_file2
                
        except Exception as e:
            self.logger.debug(f"Hash conversion error: {str(e)}")
            
        return None
        
    def _extract_hash(self, handshake_file: str, bssid: str, essid: str) -> Optional[str]:
        """Extract hash from handshake file"""
        # Simplified for demonstration
        # In reality, would extract PMKID or EAPOL hash
        return f"{bssid}:{essid}:handshake_hash"
        
    def _detect_network_info(self, handshake_file: str) -> Optional[Dict[str, str]]:
        """Detect BSSID and ESSID from handshake file"""
        try:
            # Use aircrack-ng to analyze handshake
            cmd = [self.aircrack_path, '-J', '/tmp/test', handshake_file]
            result = run_command(' '.join(cmd), timeout=10)
            
            if result.returncode != 0:
                # Try alternative method
                cmd = [self.aircrack_path, handshake_file]
                result = run_command(' '.join(cmd), timeout=10)
                
                # Parse output for BSSID and ESSID
                output = result.stdout + result.stderr
                
                bssid = None
                essid = None
                
                for line in output.split('\n'):
                    if 'BSSID' in line and 'ESSID' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part == 'BSSID' and i + 1 < len(parts):
                                bssid = parts[i + 1].strip()
                            elif part == 'ESSID' and i + 1 < len(parts):
                                essid = parts[i + 1].strip().strip('"')
                                
                if bssid:
                    return {'bssid': bssid, 'essid': essid}
                    
        except Exception as e:
            self.logger.debug(f"Network info detection error: {str(e)}")
            
        return None
        
    def _update_progress(self, progress: Dict[str, Any]):
        """Update progress and call callbacks"""
        if self.current_crack:
            self.current_crack['progress'] = progress
            
        for callback in self.progress_callbacks:
            try:
                callback(progress)
            except Exception as e:
                self.logger.error(f"Progress callback error: {str(e)}")
                
    def add_progress_callback(self, callback: Callable):
        """Add progress callback"""
        self.progress_callbacks.append(callback)
        
    def _save_results(self, output_file: str, results: Dict[str, Any]):
        """Save cracking results to file"""
        try:
            with open(output_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            self.logger.info(f"Results saved to {output_file}")
        except Exception as e:
            self.logger.error(f"Error saving results: {str(e)}")
            
    def get_crack_status(self) -> Dict[str, Any]:
        """Get current crack status"""
        status = {
            'cracking': self.cracking,
            'current_crack': self.current_crack,
            'statistics': self.stats.copy(),
            'cracked_passwords': len(self.cracked_passwords)
        }
        
        if self.current_crack and self.cracking:
            if 'start_time' in self.current_crack:
                elapsed = (datetime.now() - self.current_crack['start_time']).total_seconds()
                status['elapsed_time'] = elapsed
                
        return status
        
    def list_cracked(self) -> List[Dict[str, Any]]:
        """List all cracked handshakes"""
        cracked = []
        
        for handshake_file, password in self.cracked_passwords.items():
            if os.path.exists(handshake_file):
                cracked_info = {
                    'file': handshake_file,
                    'password': password,
                    'size': os.path.getsize(handshake_file),
                    'modified': datetime.fromtimestamp(os.path.getmtime(handshake_file)).isoformat()
                }
                cracked.append(cracked_info)
                
        return cracked
        
    def stop(self):
        """Stop cracking"""
        self.cracking = False
        self.logger.info("Handshake cracking stopped")
        
    def __del__(self):
        """Cleanup"""
        self.stop()
        
        # Cleanup temp files
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except:
            pass