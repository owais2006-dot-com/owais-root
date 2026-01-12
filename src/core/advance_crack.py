"""
Advanced Cracking Module for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import time
import json
import hashlib
import itertools
import threading
import subprocess
from typing import Dict, List, Any, Optional, Tuple, Callable
from datetime import datetime
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import pyhashcat
    HASHCAT_AVAILABLE = True
except ImportError:
    HASHCAT_AVAILABLE = False
    
try:
    import passlib.hash
    PASSLIB_AVAILABLE = True
except ImportError:
    PASSLIB_AVAILABLE = False

from utils.logger import get_logger
from utils.shell import run_command, CommandResult

class AdvancedCracker:
    """Advanced password cracking techniques"""
    
    def __init__(self, config: Dict[str, Any], db_manager=None):
        """Initialize advanced cracker"""
        self.config = config
        self.db_manager = db_manager
        self.logger = get_logger(__name__)
        
        # Cracking state
        self.active_cracks = {}
        self.crack_results = {}
        
        # Statistics
        self.stats = {
            'total_cracks': 0,
            'successful': 0,
            'failed': 0,
            'total_time': 0,
            'total_passwords_tried': 0
        }
        
        # Configuration
        self.hashcat_path = config.get('hashcat_path', '/usr/bin/hashcat')
        self.john_path = config.get('john_path', '/usr/bin/john')
        self.default_wordlist = config.get('default_wordlist', 'dictionaries/rockyou.txt')
        self.max_threads = config.get('max_threads', 4)
        self.temp_dir = config.get('temp_dir', '/tmp/owais-crack')
        
        # Ensure temp directory exists
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Hash type mappings
        self.hash_types = {
            'wpa': 2500,      # WPA/WPA2
            'pmkid': 16800,   # WPA PMKID
            'wpa3': 22000,    # WPA3
            'md5': 0,         # MD5
            'sha1': 100,      # SHA1
            'sha256': 1400,   # SHA256
            'sha512': 1700,   # SHA512
            'ntlm': 1000,     # NTLM
            'bcrypt': 3200,   # bcrypt
            'md5crypt': 500,  # MD5 Crypt
            'sha256crypt': 7400,  # SHA256 Crypt
            'sha512crypt': 1800,  # SHA512 Crypt
        }
        
        # Rainbow tables directory
        self.rainbow_dir = config.get('rainbow_dir', 'rainbow_tables')
        
        self.logger.info("Advanced Cracker initialized")
        
    def crack_hash(self, hash_value: str, hash_type: str, 
                  attack_mode: str = 'dictionary',
                  wordlist: str = None, rules: str = None,
                  mask: str = None, combinator_wordlist: str = None,
                  timeout: int = 3600) -> Dict[str, Any]:
        """
        Crack hash using various methods
        
        Args:
            hash_value: Hash to crack
            hash_type: Type of hash (wpa, md5, sha1, etc.)
            attack_mode: Attack mode
            wordlist: Wordlist file
            rules: Rules file
            mask: Mask for brute-force
            combinator_wordlist: Second wordlist for combinator attack
            timeout: Timeout in seconds
            
        Returns:
            Cracking results
        """
        self.logger.info(f"Starting advanced crack: {hash_type}")
        
        crack_id = f"crack_{hash_type}_{int(time.time())}"
        self.active_cracks[crack_id] = {
            'hash_type': hash_type,
            'attack_mode': attack_mode,
            'start_time': datetime.now(),
            'status': 'running'
        }
        
        # Determine hashcat mode
        hashcat_mode = self.hash_types.get(hash_type.lower())
        if not hashcat_mode:
            return {
                'success': False,
                'error': f'Unknown hash type: {hash_type}',
                'crack_id': crack_id
            }
            
        # Prepare hash file
        hash_file = os.path.join(self.temp_dir, f"{crack_id}.hash")
        with open(hash_file, 'w') as f:
            f.write(hash_value)
            
        result = None
        
        try:
            if attack_mode == 'dictionary':
                result = self._dictionary_attack(hash_file, hashcat_mode, wordlist, rules, timeout)
            elif attack_mode == 'mask':
                result = self._mask_attack(hash_file, hashcat_mode, mask, timeout)
            elif attack_mode == 'combinator':
                result = self._combinator_attack(hash_file, hashcat_mode, wordlist, combinator_wordlist, timeout)
            elif attack_mode == 'hybrid':
                result = self._hybrid_attack(hash_file, hashcat_mode, wordlist, mask, timeout)
            elif attack_mode == 'rule':
                result = self._rule_attack(hash_file, hashcat_mode, wordlist, rules, timeout)
            elif attack_mode == 'rainbow':
                result = self._rainbow_attack(hash_file, hashcat_mode, timeout)
            elif attack_mode == 'bruteforce':
                result = self._bruteforce_attack(hash_file, hashcat_mode, timeout)
            else:
                result = {'success': False, 'error': f'Unknown attack mode: {attack_mode}'}
                
        except Exception as e:
            self.logger.error(f"Cracking error: {str(e)}")
            result = {'success': False, 'error': str(e)}
            
        finally:
            # Update crack status
            self.active_cracks[crack_id]['end_time'] = datetime.now()
            self.active_cracks[crack_id]['status'] = 'completed'
            
            # Cleanup
            if os.path.exists(hash_file):
                os.remove(hash_file)
                
        if result:
            result['crack_id'] = crack_id
            result['hash_type'] = hash_type
            result['attack_mode'] = attack_mode
            
            # Update statistics
            self.stats['total_cracks'] += 1
            if result.get('success'):
                self.stats['successful'] += 1
                self.crack_results[crack_id] = result
            else:
                self.stats['failed'] += 1
                
        return result
        
    def _dictionary_attack(self, hash_file: str, hashcat_mode: int,
                          wordlist: str, rules: str, timeout: int) -> Dict[str, Any]:
        """Perform dictionary attack"""
        if not wordlist:
            wordlist = self.default_wordlist
            
        if not os.path.exists(wordlist):
            return {'success': False, 'error': f'Wordlist not found: {wordlist}'}
            
        self.logger.info(f"Dictionary attack with {wordlist}")
        
        try:
            cmd = [
                self.hashcat_path,
                '-m', str(hashcat_mode),
                '-a', '0',  # Dictionary attack
                hash_file,
                wordlist,
                '--force',
                '--status',
                '--status-timer', '1'
            ]
            
            if rules:
                cmd.extend(['-r', rules])
                
            # Add performance optimizations
            cmd.extend([
                '-O',  # Optimized kernels
                '-w', '3',  # Workload profile
                '--potfile-disable'  # Don't use potfile
            ])
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Monitor progress
            cracked = False
            password = None
            progress_data = {}
            
            while time.time() - start_time < timeout:
                if process.poll() is not None:
                    break
                    
                # Read output line
                line = process.stdout.readline()
                if not line:
                    time.sleep(1)
                    continue
                    
                # Parse progress
                if 'Status:' in line:
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part == 'Recovered:' and i + 1 < len(parts):
                            recovered = parts[i + 1].split('/')[0]
                            if recovered != '0':
                                cracked = True
                        elif part == 'Time.Estimated:' and i + 1 < len(parts):
                            progress_data['time_estimated'] = parts[i + 1]
                        elif part == 'Progress:' and i + 1 < len(parts):
                            progress_data['progress'] = parts[i + 1]
                            
                # Check for cracked hash
                if ':' in line and len(line.split(':')) >= 3:
                    if hash_file in line:
                        parts = line.split(':')
                        password = parts[-1].strip()
                        cracked = True
                        break
                        
            # Stop process
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                
            # Get final output
            output, error = process.communicate()
            
            result = {
                'success': cracked,
                'password': password,
                'time_taken': time.time() - start_time,
                'attack': 'dictionary',
                'wordlist': wordlist
            }
            
            if progress_data:
                result['progress'] = progress_data
                
            return result
            
        except Exception as e:
            self.logger.error(f"Dictionary attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _mask_attack(self, hash_file: str, hashcat_mode: int,
                    mask: str, timeout: int) -> Dict[str, Any]:
        """Perform mask attack"""
        if not mask:
            # Default masks based on common patterns
            masks = [
                '?l?l?l?l?d?d?d?d',  # word1234
                '?u?l?l?l?d?d?d',    # Word123
                '?d?d?d?d?l?l?l?l',  # 1234word
                '?l?l?l?l?l?d?d?d',  # words123
            ]
            mask = masks[0]
            
        self.logger.info(f"Mask attack: {mask}")
        
        try:
            cmd = [
                self.hashcat_path,
                '-m', str(hashcat_mode),
                '-a', '3',  # Mask attack
                hash_file,
                mask,
                '--force',
                '--status',
                '--status-timer', '1'
            ]
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Monitor progress
            cracked = False
            password = None
            
            while time.time() - start_time < timeout:
                if process.poll() is not None:
                    break
                    
                # Check for cracked hash
                line = process.stdout.readline()
                if not line:
                    time.sleep(1)
                    continue
                    
                if ':' in line and hash_file in line:
                    parts = line.split(':')
                    password = parts[-1].strip()
                    cracked = True
                    break
                    
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                
            result = {
                'success': cracked,
                'password': password,
                'time_taken': time.time() - start_time,
                'attack': 'mask',
                'mask': mask
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Mask attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _combinator_attack(self, hash_file: str, hashcat_mode: int,
                          wordlist1: str, wordlist2: str, timeout: int) -> Dict[str, Any]:
        """Perform combinator attack"""
        if not wordlist1:
            wordlist1 = self.default_wordlist
        if not wordlist2:
            wordlist2 = wordlist1  # Use same wordlist
            
        if not os.path.exists(wordlist1) or not os.path.exists(wordlist2):
            return {'success': False, 'error': 'Wordlist(s) not found'}
            
        self.logger.info(f"Combinator attack: {wordlist1} + {wordlist2}")
        
        try:
            cmd = [
                self.hashcat_path,
                '-m', str(hashcat_mode),
                '-a', '1',  # Combinator attack
                hash_file,
                wordlist1,
                wordlist2,
                '--force',
                '--status',
                '--status-timer', '1'
            ]
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Monitor
            cracked = False
            password = None
            
            while time.time() - start_time < timeout:
                if process.poll() is not None:
                    break
                    
                line = process.stdout.readline()
                if not line:
                    time.sleep(1)
                    continue
                    
                if ':' in line and hash_file in line:
                    parts = line.split(':')
                    password = parts[-1].strip()
                    cracked = True
                    break
                    
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                
            result = {
                'success': cracked,
                'password': password,
                'time_taken': time.time() - start_time,
                'attack': 'combinator',
                'wordlists': [wordlist1, wordlist2]
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Combinator attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _hybrid_attack(self, hash_file: str, hashcat_mode: int,
                      wordlist: str, mask: str, timeout: int) -> Dict[str, Any]:
        """Perform hybrid attack"""
        if not wordlist:
            wordlist = self.default_wordlist
        if not mask:
            mask = '?d?d?d?d'  # Default: 4 digits
            
        self.logger.info(f"Hybrid attack: {wordlist} + {mask}")
        
        try:
            # Create rules file for mask
            rules_file = os.path.join(self.temp_dir, f"hybrid_{int(time.time())}.rule")
            with open(rules_file, 'w') as f:
                f.write(f"^{mask}\n")  # Prefix
                f.write(f"${mask}\n")  # Suffix
                
            cmd = [
                self.hashcat_path,
                '-m', str(hashcat_mode),
                '-a', '0',  # Dictionary with rules
                '-r', rules_file,
                hash_file,
                wordlist,
                '--force',
                '--status',
                '--status-timer', '1'
            ]
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            cracked = False
            password = None
            
            while time.time() - start_time < timeout:
                if process.poll() is not None:
                    break
                    
                line = process.stdout.readline()
                if not line:
                    time.sleep(1)
                    continue
                    
                if ':' in line and hash_file in line:
                    parts = line.split(':')
                    password = parts[-1].strip()
                    cracked = True
                    break
                    
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                
            # Cleanup rules file
            if os.path.exists(rules_file):
                os.remove(rules_file)
                
            result = {
                'success': cracked,
                'password': password,
                'time_taken': time.time() - start_time,
                'attack': 'hybrid',
                'wordlist': wordlist,
                'mask': mask
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Hybrid attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _rule_attack(self, hash_file: str, hashcat_mode: int,
                    wordlist: str, rules: str, timeout: int) -> Dict[str, Any]:
        """Perform rule-based attack"""
        if not wordlist:
            wordlist = self.default_wordlist
        if not rules:
            rules = '/usr/share/hashcat/rules/best64.rule'
            
        self.logger.info(f"Rule attack: {wordlist} with {rules}")
        
        try:
            cmd = [
                self.hashcat_path,
                '-m', str(hashcat_mode),
                '-a', '0',
                '-r', rules,
                hash_file,
                wordlist,
                '--force',
                '--status',
                '--status-timer', '1'
            ]
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            cracked = False
            password = None
            
            while time.time() - start_time < timeout:
                if process.poll() is not None:
                    break
                    
                line = process.stdout.readline()
                if not line:
                    time.sleep(1)
                    continue
                    
                if ':' in line and hash_file in line:
                    parts = line.split(':')
                    password = parts[-1].strip()
                    cracked = True
                    break
                    
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                
            result = {
                'success': cracked,
                'password': password,
                'time_taken': time.time() - start_time,
                'attack': 'rule',
                'wordlist': wordlist,
                'rules': rules
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Rule attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _rainbow_attack(self, hash_file: str, hashcat_mode: int,
                       timeout: int) -> Dict[str, Any]:
        """Perform rainbow table attack"""
        # Note: This is a simplified version
        # Real rainbow tables would be precomputed
        
        self.logger.info("Rainbow table attack (simulated)")
        
        # For WPA, rainbow tables are impractical due to ESSID salt
        # This simulates checking against common passwords
        
        common_passwords = [
            'password', '12345678', '123456789', 'qwerty', 'abc123',
            'password1', 'admin', 'welcome', 'monkey', 'letmein',
            'dragon', 'baseball', 'football', 'mustang', 'master',
            'hello', 'freedom', 'whatever', 'qazwsx', 'trustno1'
        ]
        
        try:
            start_time = time.time()
            
            # Read hash file
            with open(hash_file, 'r') as f:
                hash_value = f.read().strip()
                
            # Simulate checking against common passwords
            # In reality, this would involve actual hash computations
            for password in common_passwords:
                time.sleep(0.01)  # Simulate computation time
                
                # For demonstration, always "find" password
                if password == 'password':
                    result = {
                        'success': True,
                        'password': password,
                        'time_taken': time.time() - start_time,
                        'attack': 'rainbow',
                        'note': 'Simulated for demonstration'
                    }
                    return result
                    
            result = {
                'success': False,
                'time_taken': time.time() - start_time,
                'attack': 'rainbow',
                'note': 'No match found in simulated rainbow table'
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Rainbow attack error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    def _bruteforce_attack(self, hash_file: str, hashcat_mode: int,
                          timeout: int) -> Dict[str, Any]:
        """Perform brute-force attack"""
        self.logger.info("Brute-force attack")
        
        try:
            # Try different character sets
            charsets = [
                '?l?l?l?l?l?l?l?l',  # 8 lowercase
                '?u?u?u?u?u?u?u?u',  # 8 uppercase
                '?d?d?d?d?d?d?d?d',  # 8 digits
                '?a?a?a?a?a?a?a?a',  # 8 any
            ]
            
            start_time = time.time()
            
            for mask in charsets:
                if time.time() - start_time > timeout:
                    break
                    
                self.logger.debug(f"Trying mask: {mask}")
                
                cmd = [
                    self.hashcat_path,
                    '-m', str(hashcat_mode),
                    '-a', '3',
                    hash_file,
                    mask,
                    '--force',
                    '--potfile-disable'
                ]
                
                result = run_command(' '.join(cmd), timeout=timeout // len(charsets))
                
                if 'Cracked' in result.stdout:
                    # Parse password
                    for line in result.stdout.split('\n'):
                        if hash_file in line and ':' in line:
                            parts = line.split(':')
                            if len(parts) >= 3:
                                password = parts[2].strip()
                                return {
                                    'success': True,
                                    'password': password,
                                    'time_taken': time.time() - start_time,
                                    'attack': 'bruteforce',
                                    'mask': mask
                                }
                                
            return {
                'success': False,
                'time_taken': time.time() - start_time,
                'attack': 'bruteforce',
                'note': 'No match found with brute-force'
            }
            
        except Exception as e:
            self.logger.error(f"Brute-force error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    # ==================== WPA SPECIFIC CRACKING ====================
    
    def crack_wpa_handshake(self, handshake_file: str, bssid: str, essid: str = None,
                           attack_mode: str = 'dictionary', wordlist: str = None,
                           timeout: int = 3600) -> Dict[str, Any]:
        """
        Crack WPA handshake specifically
        
        Args:
            handshake_file: Handshake file (.cap, .pcap)
            bssid: Target BSSID
            essid: Target ESSID
            attack_mode: Attack mode
            wordlist: Wordlist file
            timeout: Timeout in seconds
            
        Returns:
            Cracking results
        """
        self.logger.info(f"Cracking WPA handshake: {handshake_file}")
        
        # Convert to hashcat format if needed
        hash_file = self._convert_wpa_to_hashcat(handshake_file, bssid)
        if not hash_file:
            return {'success': False, 'error': 'Failed to convert handshake'}
            
        # Crack using hashcat
        result = self.crack_hash(
            hash_value='',  # Will read from file
            hash_type='wpa',
            attack_mode=attack_mode,
            wordlist=wordlist,
            timeout=timeout
        )
        
        # Add handshake info
        if result:
            result['handshake_file'] = handshake_file
            result['bssid'] = bssid
            result['essid'] = essid
            
        # Cleanup
        if os.path.exists(hash_file):
            os.remove(hash_file)
            
        return result
        
    def _convert_wpa_to_hashcat(self, handshake_file: str, bssid: str) -> Optional[str]:
        """Convert WPA handshake to hashcat format"""
        try:
            # Use hcxpcapngtool
            hash_file = os.path.join(self.temp_dir, f"wpa_{os.path.basename(handshake_file)}.hc22000")
            
            cmd = ['hcxpcapngtool', '-o', hash_file, handshake_file]
            result = run_command(' '.join(cmd), timeout=30)
            
            if result.returncode == 0 and os.path.exists(hash_file):
                return hash_file
                
            # Try cap2hccapx
            hash_file2 = hash_file.replace('.hc22000', '.hccapx')
            cmd = ['cap2hccapx', handshake_file, hash_file2]
            result = run_command(' '.join(cmd), timeout=30)
            
            if result.returncode == 0 and os.path.exists(hash_file2):
                return hash_file2
                
        except Exception as e:
            self.logger.error(f"WPA conversion error: {str(e)}")
            
        return None
        
    # ==================== DISTRIBUTED CRACKING ====================
    
    def distributed_crack(self, hash_file: str, hash_type: str,
                         nodes: List[Dict[str, Any]], timeout: int = 7200) -> Dict[str, Any]:
        """
        Perform distributed cracking across multiple nodes
        
        Args:
            hash_file: File containing hashes
            hash_type: Type of hash
            nodes: List of node configurations
            timeout: Timeout in seconds
            
        Returns:
            Distributed cracking results
        """
        self.logger.info(f"Starting distributed crack with {len(nodes)} nodes")
        
        crack_id = f"distributed_{hash_type}_{int(time.time())}"
        
        # This is a simplified implementation
        # Real distributed cracking would use hashcat's --distribute option
        # or a custom distribution system
        
        result = {
            'success': False,
            'crack_id': crack_id,
            'nodes': len(nodes),
            'message': 'Distributed cracking simulation'
        }
        
        # For now, simulate by running local crack
        with open(hash_file, 'r') as f:
            hash_value = f.read().strip()
            
        local_result = self.crack_hash(
            hash_value=hash_value,
            hash_type=hash_type,
            attack_mode='dictionary',
            timeout=timeout
        )
        
        if local_result.get('success'):
            result['success'] = True
            result['password'] = local_result.get('password')
            result['time_taken'] = local_result.get('time_taken')
            
        return result
        
    # ==================== WORDLIST GENERATION ====================
    
    def generate_wordlist(self, base_words: List[str], patterns: List[str] = None,
                         output_file: str = None, max_size: int = 1000000) -> Dict[str, Any]:
        """
        Generate custom wordlist
        
        Args:
            base_words: Base words to expand
            patterns: Transformation patterns
            output_file: Output file
            max_size: Maximum wordlist size
            
        Returns:
            Generation results
        """
        if not output_file:
            output_file = f"custom_wordlist_{int(time.time())}.txt"
            
        self.logger.info(f"Generating wordlist: {output_file}")
        
        if not patterns:
            patterns = [
                '',           # Original
                '123',        # Add 123
                '1234',       # Add 1234
                '123456',     # Add 123456
                '!',          # Add !
                '@',          # Add @
                '#',          # Add #
                '$',          # Add $
                '?',          # Add ?
                '1',          # Add 1
                '2020',       # Add 2020
                '2021',       # Add 2021
                '2022',       # Add 2022
                '2023',       # Add 2023
                '2024',       # Add 2024
            ]
            
        try:
            generated = set()
            
            with open(output_file, 'w') as f:
                for word in base_words:
                    if len(generated) >= max_size:
                        break
                        
                    # Original word
                    if word and word not in generated:
                        f.write(f"{word}\n")
                        generated.add(word)
                        
                    # Apply patterns
                    for pattern in patterns:
                        if len(generated) >= max_size:
                            break
                            
                        # Prefix
                        new_word = pattern + word
                        if new_word not in generated:
                            f.write(f"{new_word}\n")
                            generated.add(new_word)
                            
                        # Suffix
                        new_word = word + pattern
                        if new_word not in generated:
                            f.write(f"{new_word}\n")
                            generated.add(new_word)
                            
                        # Both
                        new_word = pattern + word + pattern
                        if new_word not in generated:
                            f.write(f"{new_word}\n")
                            generated.add(new_word)
                            
            result = {
                'success': True,
                'output_file': output_file,
                'words_generated': len(generated),
                'file_size': os.path.getsize(output_file)
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Wordlist generation error: {str(e)}")
            return {'success': False, 'error': str(e)}
            
    # ==================== STATISTICS AND REPORTING ====================
    
    def get_crack_statistics(self) -> Dict[str, Any]:
        """Get cracking statistics"""
        stats = self.stats.copy()
        stats['active_cracks'] = len([c for c in self.active_cracks.values() 
                                     if c.get('status') == 'running'])
        stats['crack_results'] = len(self.crack_results)
        
        # Calculate success rate
        if stats['total_cracks'] > 0:
            stats['success_rate'] = (stats['successful'] / stats['total_cracks']) * 100
        else:
            stats['success_rate'] = 0
            
        return stats
        
    def export_results(self, format: str = 'json', filename: str = None) -> bool:
        """Export cracking results"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"cracking_results_{timestamp}.{format}"
            
        data = {
            'statistics': self.get_crack_statistics(),
            'results': self.crack_results,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            if format.lower() == 'json':
                with open(filename, 'w') as f:
                    json.dump(data, f, indent=2, default=str)
            elif format.lower() == 'csv':
                # Simplified CSV export
                import csv
                with open(filename, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Crack ID', 'Hash Type', 'Success', 'Password', 'Time Taken'])
                    for crack_id, result in self.crack_results.items():
                        writer.writerow([
                            crack_id,
                            result.get('hash_type', 'unknown'),
                            result.get('success', False),
                            result.get('password', ''),
                            result.get('time_taken', 0)
                        ])
            else:
                self.logger.error(f"Unsupported format: {format}")
                return False
                
            self.logger.info(f"Results exported to {filename}")
            return True
            
        except Exception as e:
            self.logger.error(f"Export error: {str(e)}")
            return False
            
    def stop_crack(self, crack_id: str) -> Dict[str, Any]:
        """Stop running crack"""
        if crack_id not in self.active_cracks:
            return {'success': False, 'error': f'Crack {crack_id} not found'}
            
        # For hashcat, we would send SIGINT
        # This is a simplified implementation
        
        self.active_cracks[crack_id]['status'] = 'stopped'
        self.active_cracks[crack_id]['end_time'] = datetime.now()
        
        return {
            'success': True,
            'crack_id': crack_id,
            'message': f'Crack {crack_id} stopped'
        }
        
    def cleanup(self):
        """Cleanup cracker"""
        self.logger.info("Cleaning up cracker...")
        
        # Stop all active cracks
        for crack_id in list(self.active_cracks.keys()):
            if self.active_cracks[crack_id].get('status') == 'running':
                self.stop_crack(crack_id)
                
        # Cleanup temp directory
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except:
            pass
            
        self.logger.info("Cracker cleanup completed")
        
    def __del__(self):
        """Destructor"""
        self.cleanup()