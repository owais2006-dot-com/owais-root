"""
Packet Analyzer Module for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import json
import struct
import binascii
import datetime
from typing import Dict, List, Any, Optional, Tuple, Set
from collections import defaultdict, Counter
import pprint

try:
    from scapy.all import *
    from scapy.layers.dot11 import *
    from scapy.layers.eap import EAPOL
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False
    print("Warning: Scapy not available. Packet analysis limited.")

from utils.logger import get_logger
from utils.shell import run_command

class PacketAnalyzer:
    """Advanced packet analyzer for WiFi network analysis"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize packet analyzer"""
        self.config = config
        self.logger = get_logger(__name__)
        
        # Analysis state
        self.packets = []
        self.analysis_results = {}
        self.statistics = defaultdict(int)
        
        # Known OUI database (Organizationally Unique Identifier)
        self.oui_db = self._load_oui_database()
        
        # Common SSID patterns
        self.common_ssid_patterns = {
            'default': ['default', 'linksys', 'netgear', 'dlink', 'tp-link', 'asus', 'belkin'],
            'isp': ['xfinitywifi', 'attwifi', 'cablewifi', 'optimumwifi', 'spectrum'],
            'corporate': ['corp', 'office', 'staff', 'employee', 'guest'],
            'public': ['free wifi', 'public wifi', 'hotspot', 'airport', 'starbucks'],
            'hidden': ['', '<hidden>', 'null']
        }
        
        # Security vulnerabilities database
        self.vulnerabilities = {
            'WEP': ['IV_weakness', 'key_reuse', 'packet_injection'],
            'WPA': ['TKIP_weakness', 'WPS_vulnerable', 'weak_handshake'],
            'WPA2': ['KRACK', 'WPS_vulnerable', 'downgrade_attack'],
            'WPA3': ['dragonblood', 'downgrade_attack'],
            'general': ['default_credentials', 'open_network', 'weak_encryption']
        }
        
        self.logger.info("Packet Analyzer initialized")
        
    def analyze_pcap(self, pcap_file: str, analysis_type: str = 'full') -> Dict[str, Any]:
        """
        Analyze pcap file
        
        Args:
            pcap_file: Path to pcap file
            analysis_type: Type of analysis (full, network, security, clients)
            
        Returns:
            Analysis results dictionary
        """
        if not os.path.exists(pcap_file):
            self.logger.error(f"PCAP file not found: {pcap_file}")
            return {'error': 'File not found'}
            
        if not SCAPY_AVAILABLE:
            self.logger.error("Scapy required for packet analysis")
            return {'error': 'Scapy not available'}
            
        self.logger.info(f"Analyzing pcap file: {pcap_file}")
        
        try:
            # Read packets from pcap
            packets = rdpcap(pcap_file)
            self.packets = packets
            self.statistics['total_packets'] = len(packets)
            
            # Perform analysis based on type
            results = {}
            
            if analysis_type in ['full', 'network']:
                results['network_analysis'] = self._analyze_networks(packets)
                
            if analysis_type in ['full', 'security']:
                results['security_analysis'] = self._analyze_security(packets)
                
            if analysis_type in ['full', 'clients']:
                results['client_analysis'] = self._analyze_clients(packets)
                
            if analysis_type in ['full', 'traffic']:
                results['traffic_analysis'] = self._analyze_traffic(packets)
                
            if analysis_type in ['full', 'handshake']:
                results['handshake_analysis'] = self._analyze_handshakes(packets)
                
            # Overall statistics
            results['statistics'] = {
                'total_packets': len(packets),
                'analysis_time': datetime.datetime.now().isoformat(),
                'file_size': os.path.getsize(pcap_file),
                'file_name': os.path.basename(pcap_file)
            }
            
            self.analysis_results = results
            self.logger.info(f"Analysis completed. Found {len(packets)} packets")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Analysis error: {str(e)}")
            return {'error': str(e)}
            
    def _analyze_networks(self, packets: List) -> Dict[str, Any]:
        """Analyze networks from packets"""
        networks = {}
        beacons = []
        probe_requests = []
        probe_responses = []
        
        for packet in packets:
            # Beacon frames
            if packet.haslayer(Dot11Beacon):
                beacons.append(packet)
                
                # Extract network info
                network_info = self._extract_network_info(packet)
                bssid = network_info.get('bssid')
                
                if bssid:
                    if bssid not in networks:
                        networks[bssid] = network_info
                    else:
                        # Update with new info
                        networks[bssid].update(network_info)
                        
            # Probe requests
            elif packet.haslayer(Dot11ProbeReq):
                probe_requests.append(packet)
                
            # Probe responses
            elif packet.haslayer(Dot11ProbeResp):
                probe_responses.append(packet)
                
        # Analyze network patterns
        network_analysis = {
            'total_networks': len(networks),
            'networks': networks,
            'beacon_count': len(beacons),
            'probe_request_count': len(probe_requests),
            'probe_response_count': len(probe_responses),
            'network_types': self._categorize_networks(networks),
            'hidden_networks': self._find_hidden_networks(beacons),
            'rogue_ap_candidates': self._detect_rogue_aps(networks)
        }
        
        return network_analysis
        
    def _extract_network_info(self, packet) -> Dict[str, Any]:
        """Extract detailed network information from packet"""
        info = {
            'bssid': None,
            'ssid': None,
            'channel': None,
            'frequency': None,
            'encryption': 'Open',
            'security': [],
            'signal_strength': None,
            'vendor': 'Unknown',
            'wps': False,
            'wps_info': {},
            'timestamp': None,
            'beacon_interval': None,
            'dtim_period': None,
            'supported_rates': [],
            'extended_rates': [],
            'ht_capabilities': False,
            'vht_capabilities': False,
            'he_capabilities': False,
            'country': None
        }
        
        try:
            # Basic Dot11 info
            if hasattr(packet, 'addr2'):
                info['bssid'] = packet.addr2
                info['vendor'] = self._get_vendor_from_mac(packet.addr2)
                
            # Signal strength
            if hasattr(packet, 'dBm_AntSignal'):
                info['signal_strength'] = packet.dBm_AntSignal
                
            # Beacon interval
            if packet.haslayer(Dot11Beacon):
                beacon = packet[Dot11Beacon]
                info['beacon_interval'] = beacon.beacon_interval
                
            # Parse information elements
            if packet.haslayer(Dot11Elt):
                elt = packet[Dot11Elt]
                while isinstance(elt, Dot11Elt):
                    if elt.ID == 0:  # SSID
                        ssid = elt.info
                        if ssid:
                            info['ssid'] = ssid.decode('utf-8', errors='ignore')
                        else:
                            info['ssid'] = '<Hidden>'
                            
                    elif elt.ID == 1:  # Supported Rates
                        rates = []
                        for rate_byte in elt.info:
                            rate = (rate_byte & 0x7F) * 0.5  # Mbps
                            rates.append(rate)
                        info['supported_rates'] = rates
                        
                    elif elt.ID == 3:  # Channel
                        info['channel'] = ord(elt.info)
                        # Calculate frequency
                        if 1 <= info['channel'] <= 14:
                            info['frequency'] = 2412 + (info['channel'] - 1) * 5
                        elif 36 <= info['channel'] <= 165:
                            info['frequency'] = 5180 + (info['channel'] - 36) * 5
                            
                    elif elt.ID == 5:  # Traffic Indication Map (TIM)
                        if len(elt.info) > 1:
                            info['dtim_period'] = elt.info[1]
                            
                    elif elt.ID == 7:  # Country
                        info['country'] = elt.info[:3].decode('utf-8', errors='ignore')
                        
                    elif elt.ID == 45:  # HT Capabilities (802.11n)
                        info['ht_capabilities'] = True
                        
                    elif elt.ID == 48:  # RSN Information (WPA2)
                        info['encryption'] = 'WPA2'
                        info['security'].append('WPA2')
                        # Parse RSN capabilities
                        rsn_info = self._parse_rsn_info(elt.info)
                        info['security'].extend(rsn_info.get('akm_suites', []))
                        info['security'].extend(rsn_info.get('ciphers', []))
                        
                    elif elt.ID == 50:  # Extended Supported Rates
                        rates = []
                        for rate_byte in elt.info:
                            rate = (rate_byte & 0x7F) * 0.5
                            rates.append(rate)
                        info['extended_rates'] = rates
                        
                    elif elt.ID == 61:  # HT Operation (802.11n)
                        info['ht_capabilities'] = True
                        
                    elif elt.ID == 191:  # VHT Capabilities (802.11ac)
                        info['vht_capabilities'] = True
                        
                    elif elt.ID == 221:  # Vendor Specific
                        # Check for WPA
                        if elt.info.startswith(b'\x00P\xf2\x01'):
                            info['encryption'] = 'WPA'
                            info['security'].append('WPA')
                            
                        # Check for WPS
                        elif elt.info.startswith(b'\x00P\xf2\x04'):
                            info['wps'] = True
                            wps_info = self._parse_wps_info(elt.info[4:])
                            info['wps_info'] = wps_info
                            
                        # Check for WMM (QoS)
                        elif elt.info.startswith(b'\x00P\xf2\x02'):
                            info['security'].append('WMM')
                            
                    elif elt.ID == 255:  # Extended Capabilities
                        # Check for various capabilities
                        pass
                        
                    elt = elt.payload
                    
            # Check for WEP
            if packet.haslayer(Dot11WEP):
                info['encryption'] = 'WEP'
                info['security'].append('WEP')
                
            # Check for EAP
            if packet.haslayer(EAPOL):
                info['security'].append('802.1X')
                
            # Timestamp
            if hasattr(packet, 'time'):
                info['timestamp'] = datetime.datetime.fromtimestamp(packet.time).isoformat()
                
        except Exception as e:
            self.logger.debug(f"Error extracting network info: {str(e)}")
            
        return info
        
    def _parse_rsn_info(self, rsn_data: bytes) -> Dict[str, Any]:
        """Parse RSN information element"""
        info = {
            'version': None,
            'group_cipher': None,
            'pairwise_ciphers': [],
            'akm_suites': [],
            'capabilities': None
        }
        
        try:
            if len(rsn_data) >= 2:
                info['version'] = struct.unpack('<H', rsn_data[0:2])[0]
                
            # Group cipher suite
            if len(rsn_data) >= 6:
                group_cipher = rsn_data[2:6]
                info['group_cipher'] = self._cipher_suite_to_str(group_cipher)
                
            # Pairwise cipher suite count
            if len(rsn_data) >= 8:
                pairwise_count = struct.unpack('<H', rsn_data[6:8])[0]
                offset = 8
                
                # Pairwise cipher suites
                for i in range(pairwise_count):
                    if offset + 4 <= len(rsn_data):
                        cipher = rsn_data[offset:offset+4]
                        info['pairwise_ciphers'].append(self._cipher_suite_to_str(cipher))
                        offset += 4
                        
                # AKM suite count
                if offset + 2 <= len(rsn_data):
                    akm_count = struct.unpack('<H', rsn_data[offset:offset+2])[0]
                    offset += 2
                    
                    # AKM suites
                    for i in range(akm_count):
                        if offset + 4 <= len(rsn_data):
                            akm = rsn_data[offset:offset+4]
                            info['akm_suites'].append(self._akm_suite_to_str(akm))
                            offset += 4
                            
                # RSN capabilities
                if offset + 2 <= len(rsn_data):
                    info['capabilities'] = struct.unpack('<H', rsn_data[offset:offset+2])[0]
                    
        except Exception as e:
            self.logger.debug(f"Error parsing RSN info: {str(e)}")
            
        return info
        
    def _cipher_suite_to_str(self, cipher: bytes) -> str:
        """Convert cipher suite to string"""
        cipher_map = {
            b'\x00\x0f\xac\x00': 'Use group cipher',
            b'\x00\x0f\xac\x01': 'WEP-40',
            b'\x00\x0f\xac\x02': 'TKIP',
            b'\x00\x0f\xac\x04': 'CCMP',
            b'\x00\x0f\xac\x05': 'WEP-104',
            b'\x00\x0f\xac\x06': 'BIP-CMAC-128',
            b'\x00\x0f\xac\x08': 'GCMP-128',
            b'\x00\x0f\xac\x09': 'GCMP-256',
            b'\x00\x0f\xac\x0a': 'CCMP-256',
            b'\x00\x0f\xac\x0b': 'BIP-GMAC-128',
            b'\x00\x0f\xac\x0c': 'BIP-GMAC-256'
        }
        
        return cipher_map.get(cipher, f'Unknown: {cipher.hex()}')
        
    def _akm_suite_to_str(self, akm: bytes) -> str:
        """Convert AKM suite to string"""
        akm_map = {
            b'\x00\x0f\xac\x01': '802.1X',
            b'\x00\x0f\xac\x02': 'PSK',
            b'\x00\x0f\xac\x03': 'FT/802.1X',
            b'\x00\x0f\xac\x04': 'FT/PSK',
            b'\x00\x0f\xac\x05': '802.1X/SHA-256',
            b'\x00\x0f\xac\x06': 'PSK/SHA-256',
            b'\x00\x0f\xac\x07': 'TDLS/TPK',
            b'\x00\x0f\xac\x08': 'SAE',
            b'\x00\x0f\xac\x09': 'FT/SAE',
            b'\x00\x0f\xac\x0a': '802.1X/SUITE-B',
            b'\x00\x0f\xac\x0b': '802.1X/SUITE-B-192',
            b'\x00\x0f\xac\x0c': 'FT/802.1X/SUITE-B-192'
        }
        
        return akm_map.get(akm, f'Unknown: {akm.hex()}')
        
    def _parse_wps_info(self, wps_data: bytes) -> Dict[str, Any]:
        """Parse WPS information"""
        info = {
            'version': None,
            'state': None,
            'setup_locked': False,
            'device_name': None,
            'manufacturer': None,
            'model_name': None,
            'model_number': None,
            'serial_number': None,
            'primary_type': None,
            'config_methods': []
        }
        
        try:
            pos = 0
            while pos < len(wps_data):
                if pos + 4 > len(wps_data):
                    break
                    
                # Type and length
                wps_type = struct.unpack('>H', wps_data[pos:pos+2])[0]
                wps_length = struct.unpack('>H', wps_data[pos+2:pos+4])[0]
                pos += 4
                
                if pos + wps_length > len(wps_data):
                    break
                    
                # Data
                data = wps_data[pos:pos+wps_length]
                pos += wps_length
                
                # Parse based on type
                if wps_type == 0x1021:  # Manufacturer
                    info['manufacturer'] = data.decode('utf-8', errors='ignore')
                elif wps_type == 0x1023:  # Device Name
                    info['device_name'] = data.decode('utf-8', errors='ignore')
                elif wps_type == 0x1024:  # Model Name
                    info['model_name'] = data.decode('utf-8', errors='ignore')
                elif wps_type == 0x1027:  # Model Number
                    info['model_number'] = data.decode('utf-8', errors='ignore')
                elif wps_type == 0x1042:  # Serial Number
                    info['serial_number'] = data.decode('utf-8', errors='ignore')
                elif wps_type == 0x1054:  # Primary Device Type
                    info['primary_type'] = self._parse_wps_device_type(data)
                elif wps_type == 0x1008:  # Config Methods
                    methods = struct.unpack('>H', data)[0]
                    info['config_methods'] = self._parse_wps_config_methods(methods)
                elif wps_type == 0x1044:  # Version
                    info['version'] = data[0]
                elif wps_type == 0x1047:  # Setup Locked
                    info['setup_locked'] = data[0] == 1
                    
        except Exception as e:
            self.logger.debug(f"Error parsing WPS info: {str(e)}")
            
        return info
        
    def _parse_wps_device_type(self, data: bytes) -> str:
        """Parse WPS device type"""
        if len(data) >= 8:
            category = struct.unpack('>H', data[0:2])[0]
            subcategory = struct.unpack('>H', data[2:4])[0]
            
            category_map = {
                1: 'Computer',
                2: 'Input Device',
                3: 'Print/Scan/Fax/Copy',
                4: 'Camera',
                5: 'Storage',
                6: 'Network Infrastructure',
                7: 'Display',
                8: 'Multimedia',
                9: 'Gaming',
                10: 'Telephone'
            }
            
            base = category_map.get(category, 'Unknown')
            return f"{base} (0x{category:04x}:0x{subcategory:04x})"
            
        return 'Unknown'
        
    def _parse_wps_config_methods(self, methods: int) -> List[str]:
        """Parse WPS configuration methods"""
        method_map = {
            0x0001: 'USB',
            0x0002: 'Ethernet',
            0x0004: 'Label',
            0x0008: 'Display',
            0x0010: 'External NFC',
            0x0020: 'Internal NFC',
            0x0040: 'NFC Interface',
            0x0080: 'Push Button',
            0x0100: 'Keypad'
        }
        
        config_methods = []
        for method_bit, method_name in method_map.items():
            if methods & method_bit:
                config_methods.append(method_name)
                
        return config_methods
        
    def _get_vendor_from_mac(self, mac: str) -> str:
        """Get vendor name from MAC address"""
        if not mac or ':' not in mac:
            return 'Unknown'
            
        oui = mac.replace(':', '').upper()[:6]
        return self.oui_db.get(oui, 'Unknown')
        
    def _load_oui_database(self) -> Dict[str, str]:
        """Load OUI database from file or create default"""
        oui_db = {
            '0001C8': 'Cisco',
            '0016B6': 'Apple',
            '0022F4': 'Dell',
            '001D0F': 'Belkin',
            '001E2A': 'TP-Link',
            '0022CF': 'Netgear',
            '001E40': 'D-Link',
            '001DE1': 'Samsung',
            '0013F7': 'Linksys',
            '001EE1': 'Asus',
            '000FB5': 'Buffalo',
            '001A2B': 'Huawei',
            '001D25': 'Intel',
            '0014A9': 'Broadcom',
            '00248C': 'Raspberry Pi',
            'F04DA2': 'Dahua',
            'A01828': 'Shenzhen',
            'D03311': 'Apple',
            'F0DCE2': 'Apple',
            'F4F5D8': 'Google',
            'DC415F': 'Google',
            '98D686': 'LG',
            'E89EB4': 'Honeywell',
            'C413E2': 'Hikvision',
            'B827EB': 'Raspberry Pi',
            'B8E856': 'Apple',
            'ACBC32': 'Apple',
            'A4D1D2': 'Apple',
            '9C207B': 'Apple',
            '885395': 'Apple',
            '847A88': 'Apple',
            '7C6D62': 'Apple',
            '70CD60': 'Apple',
            '5C9656': 'Apple',
            '4C8D79': 'Apple',
            '3C0754': 'Apple',
            '2CBE08': 'Apple',
            '1C5CF2': 'Apple',
            '00A0C9': 'Intel',
            '0013CE': 'Nokia',
            '00142D': 'Sony',
            '0016E6': 'Seagate',
            '0017F2': 'WD',
            '001B63': 'Roku',
            '001C43': 'Lenovo',
            '001D92': 'Vizio',
            '001F5B': 'Sagemcom',
            '0022CE': 'Roku',
            '002386': 'Sony',
            '002590': 'Liteon',
            '0026BB': 'Azurewave',
            '0026CE': 'Samsung',
            '002710': 'Ralink',
            '00276D': 'Quanta',
            '003065': 'Cisco',
            '0050F2': 'Microsoft',
            '0090D0': 'Silex',
            '00A0BF': 'D-Link',
            '00C0E7': 'Microchip',
            '00E091': 'Samsung',
            '080028': 'Xerox',
            '080069': 'Silicon Graphics',
            '080086': 'Sun Microsystems',
            '525400': 'Realtek'
        }
        
        # Try to load from system file
        oui_files = [
            '/usr/share/ieee-data/oui.txt',
            '/etc/oui.txt',
            '/var/lib/ieee-data/oui.txt'
        ]
        
        for oui_file in oui_files:
            if os.path.exists(oui_file):
                try:
                    with open(oui_file, 'r') as f:
                        for line in f:
                            if '(hex)' in line:
                                parts = line.split('(hex)')
                                if len(parts) == 2:
                                    oui = parts[0].strip().replace('-', '').upper()
                                    vendor = parts[1].strip()
                                    oui_db[oui] = vendor
                except Exception as e:
                    self.logger.debug(f"Error loading OUI file: {str(e)}")
                    
        return oui_db
        
    def _categorize_networks(self, networks: Dict[str, Any]) -> Dict[str, List]:
        """Categorize networks based on various criteria"""
        categories = {
            'by_encryption': defaultdict(list),
            'by_vendor': defaultdict(list),
            'by_security_level': defaultdict(list),
            'by_ssid_pattern': defaultdict(list)
        }
        
        for bssid, info in networks.items():
            # By encryption
            encryption = info.get('encryption', 'Unknown')
            categories['by_encryption'][encryption].append(bssid)
            
            # By vendor
            vendor = info.get('vendor', 'Unknown')
            categories['by_vendor'][vendor].append(bssid)
            
            # By security level
            security_level = self._determine_security_level(info)
            categories['by_security_level'][security_level].append(bssid)
            
            # By SSID pattern
            ssid = info.get('ssid', '')
            pattern = self._categorize_ssid(ssid)
            categories['by_ssid_pattern'][pattern].append(bssid)
            
        return categories
        
    def _determine_security_level(self, network_info: Dict[str, Any]) -> str:
        """Determine security level of network"""
        encryption = network_info.get('encryption', '').upper()
        security = network_info.get('security', [])
        
        if 'WPA3' in encryption or 'SAE' in str(security):
            return 'Excellent'
        elif 'WPA2' in encryption and 'CCMP' in str(security):
            return 'Good'
        elif 'WPA2' in encryption:
            return 'Fair'
        elif 'WPA' in encryption:
            return 'Weak'
        elif 'WEP' in encryption:
            return 'Very Weak'
        elif encryption == 'Open':
            return 'None'
        else:
            return 'Unknown'
            
    def _categorize_ssid(self, ssid: str) -> str:
        """Categorize SSID based on patterns"""
        ssid_lower = ssid.lower()
        
        for category, patterns in self.common_ssid_patterns.items():
            for pattern in patterns:
                if pattern and pattern.lower() in ssid_lower:
                    return category
                    
        # Check for specific patterns
        if any(char.isdigit() for char in ssid):
            if len(ssid) <= 8 and ssid.isdigit():
                return 'default_password'
                
        if '_' in ssid or '-' in ssid:
            return 'structured'
            
        if ssid.isprintable() and len(ssid) >= 8:
            return 'custom'
            
        return 'unknown'
        
    def _find_hidden_networks(self, beacons: List) -> List[Dict[str, Any]]:
        """Find hidden networks (SSID length 0)"""
        hidden = []
        
        for beacon in beacons:
            try:
                # Check if SSID is hidden
                if beacon.haslayer(Dot11Elt):
                    elt = beacon[Dot11Elt]
                    while isinstance(elt, Dot11Elt):
                        if elt.ID == 0:  # SSID
                            if len(elt.info) == 0:
                                # Extract BSSID
                                bssid = beacon.addr2 if hasattr(beacon, 'addr2') else 'Unknown'
                                hidden.append({
                                    'bssid': bssid,
                                    'signal': beacon.dBm_AntSignal if hasattr(beacon, 'dBm_AntSignal') else None
                                })
                            break
                        elt = elt.payload
            except:
                continue
                
        return hidden
        
    def _detect_rogue_aps(self, networks: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect potential rogue access points"""
        rogue_candidates = []
        
        # Check for duplicate SSIDs with different BSSIDs
        ssid_to_bssid = defaultdict(list)
        for bssid, info in networks.items():
            ssid = info.get('ssid')
            if ssid and ssid != '<Hidden>':
                ssid_to_bssid[ssid].append(bssid)
                
        # Find SSIDs with multiple BSSIDs
        for ssid, bssids in ssid_to_bssid.items():
            if len(bssids) > 1:
                # Check if any is an actual rogue
                for bssid in bssids:
                    network_info = networks.get(bssid, {})
                    
                    # Suspicious patterns
                    suspicious = False
                    reasons = []
                    
                    # Weak security
                    if network_info.get('encryption') == 'Open':
                        suspicious = True
                        reasons.append('Open network')
                        
                    # Default/common SSID
                    ssid_lower = ssid.lower()
                    if any(pattern in ssid_lower for pattern in self.common_ssid_patterns['default']):
                        suspicious = True
                        reasons.append('Default SSID')
                        
                    # Enterprise SSID in residential area (simplified)
                    if 'corp' in ssid_lower or 'office' in ssid_lower:
                        suspicious = True
                        reasons.append('Corporate SSID pattern')
                        
                    if suspicious:
                        rogue_candidates.append({
                            'bssid': bssid,
                            'ssid': ssid,
                            'reasons': reasons,
                            'encryption': network_info.get('encryption'),
                            'vendor': network_info.get('vendor')
                        })
                        
        return rogue_candidates
        
    def _analyze_security(self, packets: List) -> Dict[str, Any]:
        """Analyze security aspects of packets"""
        security_analysis = {
            'vulnerabilities': [],
            'weak_encryption': [],
            'exposed_information': [],
            'recommendations': []
        }
        
        # Find WEP networks
        wep_networks = []
        for packet in packets:
            if packet.haslayer(Dot11WEP):
                bssid = packet.addr2 if hasattr(packet, 'addr2') else None
                if bssid and bssid not in wep_networks:
                    wep_networks.append(bssid)
                    
        if wep_networks:
            security_analysis['vulnerabilities'].append({
                'type': 'WEP_encryption',
                'severity': 'High',
                'description': 'WEP encryption is broken and easily crackable',
                'affected_networks': wep_networks
            })
            
        # Find open networks
        open_networks = set()
        for packet in packets:
            if packet.haslayer(Dot11Beacon):
                # Check if it's open
                encryption = self._extract_network_info(packet).get('encryption')
                if encryption == 'Open':
                    bssid = packet.addr2 if hasattr(packet, 'addr2') else None
                    if bssid:
                        open_networks.add(bssid)
                        
        if open_networks:
            security_analysis['vulnerabilities'].append({
                'type': 'Open_network',
                'severity': 'High',
                'description': 'Network has no encryption',
                'affected_networks': list(open_networks)
            })
            
        # Find WPS enabled networks
        wps_networks = []
        for packet in packets:
            if packet.haslayer(Dot11Beacon):
                network_info = self._extract_network_info(packet)
                if network_info.get('wps'):
                    bssid = network_info.get('bssid')
                    if bssid and bssid not in wps_networks:
                        wps_info = network_info.get('wps_info', {})
                        wps_networks.append({
                            'bssid': bssid,
                            'ssid': network_info.get('ssid'),
                            'setup_locked': wps_info.get('setup_locked', False),
                            'config_methods': wps_info.get('config_methods', [])
                        })
                        
        if wps_networks:
            security_analysis['vulnerabilities'].append({
                'type': 'WPS_enabled',
                'severity': 'Medium',
                'description': 'WPS is vulnerable to brute-force attacks',
                'affected_networks': wps_networks
            })
            
        # Find management frames (potential for attack)
        mgmt_frames = Counter()
        for packet in packets:
            if packet.haslayer(Dot11):
                if packet.type == 0:  # Management frame
                    subtype = packet.subtype
                    mgmt_frames[subtype] += 1
                    
        security_analysis['management_frames'] = dict(mgmt_frames)
        
        # Generate recommendations
        recommendations = []
        if wep_networks:
            recommendations.append('Upgrade WEP networks to WPA2/WPA3')
        if open_networks:
            recommendations.append('Enable encryption on open networks')
        if wps_networks:
            recommendations.append('Disable WPS on affected networks')
            
        security_analysis['recommendations'] = recommendations
        
        return security_analysis
        
    def _analyze_clients(self, packets: List) -> Dict[str, Any]:
        """Analyze client devices from packets"""
        clients = {}
        client_aps = defaultdict(set)  # client -> set of APs
        
        for packet in packets:
            # Data packets
            if packet.haslayer(Dot11) and packet.type == 2:  # Data frame
                # Check addresses based on ToDS/FromDS flags
                to_ds = packet.FCfield & 0x1
                from_ds = packet.FCfield & 0x2
                
                if to_ds and not from_ds:  # Client to AP
                    client = packet.addr2
                    ap = packet.addr1
                    client_aps[client].add(ap)
                    
                elif not to_ds and from_ds:  # AP to client
                    client = packet.addr1
                    ap = packet.addr2
                    client_aps[client].add(ap)
                    
                elif not to_ds and not from_ds:  # Ad-hoc
                    pass
                elif to_ds and from_ds:  # WDS
                    pass
                    
            # Probe requests
            elif packet.haslayer(Dot11ProbeReq):
                client = packet.addr2 if hasattr(packet, 'addr2') else None
                if client:
                    # Extract SSID from probe request
                    ssid = None
                    if packet.haslayer(Dot11Elt):
                        elt = packet[Dot11Elt]
                        while isinstance(elt, Dot11Elt):
                            if elt.ID == 0:  # SSID
                                ssid_data = elt.info
                                if ssid_data:
                                    ssid = ssid_data.decode('utf-8', errors='ignore')
                                break
                            elt = elt.payload
                            
                    if client not in clients:
                        clients[client] = {
                            'mac': client,
                            'vendor': self._get_vendor_from_mac(client),
                            'probed_networks': set(),
                            'data_packets': 0,
                            'signal_strengths': []
                        }
                        
                    if ssid:
                        clients[client]['probed_networks'].add(ssid)
                        
        # Update client information
        for client, ap_set in client_aps.items():
            if client not in clients:
                clients[client] = {
                    'mac': client,
                    'vendor': self._get_vendor_from_mac(client),
                    'connected_aps': set(),
                    'data_packets': 0,
                    'signal_strengths': []
                }
                
            clients[client]['connected_aps'] = ap_set
            
        # Count data packets and collect signal strengths
        for packet in packets:
            if packet.haslayer(Dot11) and packet.type == 2:  # Data frame
                client = None
                if packet.FCfield & 0x1 and not packet.FCfield & 0x2:  # ToDS
                    client = packet.addr2
                elif not packet.FCfield & 0x1 and packet.FCfield & 0x2:  # FromDS
                    client = packet.addr1
                    
                if client and client in clients:
                    clients[client]['data_packets'] += 1
                    if hasattr(packet, 'dBm_AntSignal'):
                        clients[client]['signal_strengths'].append(packet.dBm_AntSignal)
                        
        # Convert sets to lists for JSON serialization
        for client in clients.values():
            if 'probed_networks' in client:
                client['probed_networks'] = list(client['probed_networks'])
            if 'connected_aps' in client:
                client['connected_aps'] = list(client['connected_aps'])
            if 'signal_strengths' in client:
                # Calculate average signal strength
                if client['signal_strengths']:
                    client['avg_signal'] = sum(client['signal_strengths']) / len(client['signal_strengths'])
                    
        client_analysis = {
            'total_clients': len(clients),
            'clients': clients,
            'client_statistics': {
                'clients_with_data': sum(1 for c in clients.values() if c['data_packets'] > 0),
                'clients_probing': sum(1 for c in clients.values() if c.get('probed_networks')),
                'unique_vendors': len(set(c['vendor'] for c in clients.values()))
            }
        }
        
        return client_analysis
        
    def _analyze_traffic(self, packets: List) -> Dict[str, Any]:
        """Analyze traffic patterns"""
        traffic_stats = {
            'total_packets': len(packets),
            'packet_types': Counter(),
            'protocols': Counter(),
            'timeline': defaultdict(int),
            'throughput_estimate': 0
        }
        
        total_bytes = 0
        
        for packet in packets:
            # Count by type
            if packet.haslayer(Dot11):
                if packet.type == 0:  # Management
                    traffic_stats['packet_types']['Management'] += 1
                elif packet.type == 1:  # Control
                    traffic_stats['packet_types']['Control'] += 1
                elif packet.type == 2:  # Data
                    traffic_stats['packet_types']['Data'] += 1
                    
            # Check for specific protocols in data packets
            if packet.haslayer(Raw):
                raw_data = bytes(packet[Raw])
                total_bytes += len(raw_data)
                
                # Simple protocol detection
                if len(raw_data) >= 20:
                    # Check for IP
                    if raw_data[0] >> 4 == 4:  # IPv4
                        protocol = raw_data[9]
                        if protocol == 6:  # TCP
                            traffic_stats['protocols']['TCP'] += 1
                        elif protocol == 17:  # UDP
                            traffic_stats['protocols']['UDP'] += 1
                        elif protocol == 1:  # ICMP
                            traffic_stats['protocols']['ICMP'] += 1
                            
            # Timeline (by second)
            if hasattr(packet, 'time'):
                time_sec = int(packet.time)
                traffic_stats['timeline'][time_sec] += 1
                
        # Calculate throughput (bytes per second)
        if packets and hasattr(packets[0], 'time') and hasattr(packets[-1], 'time'):
            duration = packets[-1].time - packets[0].time
            if duration > 0:
                traffic_stats['throughput_estimate'] = total_bytes / duration
                
        # Convert defaultdict to dict
        traffic_stats['timeline'] = dict(traffic_stats['timeline'])
        traffic_stats['packet_types'] = dict(traffic_stats['packet_types'])
        traffic_stats['protocols'] = dict(traffic_stats['protocols'])
        
        return traffic_stats
        
    def _analyze_handshakes(self, packets: List) -> Dict[str, Any]:
        """Analyze WPA handshakes in packets"""
        handshakes = defaultdict(list)
        eapol_packets = []
        
        for packet in packets:
            if packet.haslayer(EAPOL):
                eapol = packet[EAPOL]
                if eapol.type == 3:  # EAPOL-Key
                    bssid = packet.addr3 if hasattr(packet, 'addr3') else 'Unknown'
                    client = packet.addr1 if hasattr(packet, 'addr1') else 'Unknown'
                    
                    key_info = eapol.key_info
                    message_num = (key_info >> 5) & 0x3  # Message number
                    
                    handshake_info = {
                        'bssid': bssid,
                        'client': client,
                        'message_number': message_num,
                        'key_info': key_info,
                        'packet_num': len(eapol_packets),
                        'timestamp': packet.time if hasattr(packet, 'time') else None
                    }
                    
                    handshakes[f"{bssid}-{client}"].append(handshake_info)
                    eapol_packets.append(packet)
                    
        # Analyze handshake completeness
        complete_handshakes = []
        partial_handshakes = []
        
        for handshake_id, messages in handshakes.items():
            message_numbers = [m['message_number'] for m in messages]
            unique_messages = set(message_numbers)
            
            if len(unique_messages) >= 4:  # Complete 4-way handshake
                complete_handshakes.append({
                    'handshake_id': handshake_id,
                    'message_count': len(messages),
                    'unique_messages': list(unique_messages),
                    'bssid': messages[0]['bssid'] if messages else 'Unknown',
                    'client': messages[0]['client'] if messages else 'Unknown'
                })
            elif len(messages) > 0:
                partial_handshakes.append({
                    'handshake_id': handshake_id,
                    'message_count': len(messages),
                    'unique_messages': list(unique_messages)
                })
                
        handshake_analysis = {
            'total_eapol_packets': len(eapol_packets),
            'complete_handshakes': complete_handshakes,
            'partial_handshakes': partial_handshakes,
            'handshake_groups': len(handshakes),
            'handshake_details': handshakes
        }
        
        return handshake_analysis
        
    def export_analysis(self, output_format: str = 'json', filename: str = None) -> bool:
        """Export analysis results to file"""
        if not self.analysis_results:
            self.logger.error("No analysis results to export")
            return False
            
        if not filename:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analysis_{timestamp}.{output_format}"
            
        try:
            if output_format.lower() == 'json':
                with open(filename, 'w') as f:
                    json.dump(self.analysis_results, f, indent=2, default=str)
                    
            elif output_format.lower() == 'html':
                self._export_html(filename)
                
            elif output_format.lower() == 'txt':
                self._export_text(filename)
                
            else:
                self.logger.error(f"Unsupported format: {output_format}")
                return False
                
            self.logger.info(f"Analysis exported to {filename}")
            return True
            
        except Exception as e:
            self.logger.error(f"Export error: {str(e)}")
            return False
            
    def _export_html(self, filename: str):
        """Export analysis as HTML report"""
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>OWAIS-ROOT Packet Analysis Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                h1 { color: #333; }
                h2 { color: #666; margin-top: 30px; }
                .section { background: #f5f5f5; padding: 20px; margin: 20px 0; border-radius: 5px; }
                .network { background: white; padding: 10px; margin: 10px 0; border-left: 4px solid #4CAF50; }
                .vulnerability { background: #ffebee; padding: 10px; margin: 10px 0; border-left: 4px solid #f44336; }
                table { width: 100%; border-collapse: collapse; }
                th, td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }
                th { background-color: #4CAF50; color: white; }
                .stat { display: inline-block; background: #2196F3; color: white; padding: 5px 10px; margin: 5px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h1>📡 WiFi Packet Analysis Report</h1>
            <p>Generated: {timestamp}</p>
            
            <div class="section">
                <h2>📊 Statistics</h2>
                <div>
                    {statistics_html}
                </div>
            </div>
            
            <div class="section">
                <h2>📶 Networks Found ({network_count})</h2>
                {networks_html}
            </div>
            
            <div class="section">
                <h2>⚠️ Security Vulnerabilities</h2>
                {vulnerabilities_html}
            </div>
            
            <div class="section">
                <h2>👥 Client Devices ({client_count})</h2>
                {clients_html}
            </div>
            
            <div class="section">
                <h2>🤝 Handshake Analysis</h2>
                {handshakes_html}
            </div>
        </body>
        </html>
        """
        
        # Generate HTML content
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Statistics
        stats = self.analysis_results.get('statistics', {})
        statistics_html = f"""
        <div class="stat">Total Packets: {stats.get('total_packets', 0)}</div>
        <div class="stat">File Size: {stats.get('file_size', 0)} bytes</div>
        """
        
        # Networks
        network_analysis = self.analysis_results.get('network_analysis', {})
        network_count = network_analysis.get('total_networks', 0)
        networks_html = ""
        
        if 'networks' in network_analysis:
            for bssid, info in network_analysis['networks'].items():
                networks_html += f"""
                <div class="network">
                    <h3>{info.get('ssid', 'Unknown')} ({bssid})</h3>
                    <p><strong>Vendor:</strong> {info.get('vendor', 'Unknown')}</p>
                    <p><strong>Encryption:</strong> {info.get('encryption', 'Unknown')}</p>
                    <p><strong>Channel:</strong> {info.get('channel', 'Unknown')}</p>
                    <p><strong>Signal:</strong> {info.get('signal_strength', 'Unknown')} dBm</p>
                    <p><strong>Security:</strong> {', '.join(info.get('security', []))}</p>
                </div>
                """
                
        # Vulnerabilities
        security_analysis = self.analysis_results.get('security_analysis', {})
        vulnerabilities_html = ""
        
        for vuln in security_analysis.get('vulnerabilities', []):
            vulnerabilities_html += f"""
            <div class="vulnerability">
                <h3>{vuln.get('type', 'Unknown')} - {vuln.get('severity', 'Unknown')}</h3>
                <p>{vuln.get('description', '')}</p>
                <p><strong>Affected Networks:</strong> {', '.join(vuln.get('affected_networks', []))}</p>
            </div>
            """
            
        # Clients
        client_analysis = self.analysis_results.get('client_analysis', {})
        client_count = client_analysis.get('total_clients', 0)
        clients_html = ""
        
        if 'clients' in client_analysis:
            clients_html = "<table><tr><th>MAC</th><th>Vendor</th><th>Connected APs</th><th>Data Packets</th></tr>"
            for client_id, client in client_analysis['clients'].items():
                connected_aps = ', '.join(client.get('connected_aps', []))
                clients_html += f"""
                <tr>
                    <td>{client.get('mac', 'Unknown')}</td>
                    <td>{client.get('vendor', 'Unknown')}</td>
                    <td>{connected_aps}</td>
                    <td>{client.get('data_packets', 0)}</td>
                </tr>
                """
            clients_html += "</table>"
            
        # Handshakes
        handshake_analysis = self.analysis_results.get('handshake_analysis', {})
        handshakes_html = f"""
        <p>Complete Handshakes: {len(handshake_analysis.get('complete_handshakes', []))}</p>
        <p>Partial Handshakes: {len(handshake_analysis.get('partial_handshakes', []))}</p>
        <p>Total EAPOL Packets: {handshake_analysis.get('total_eapol_packets', 0)}</p>
        """
        
        # Fill template
        html_content = html_template.format(
            timestamp=timestamp,
            statistics_html=statistics_html,
            network_count=network_count,
            networks_html=networks_html,
            vulnerabilities_html=vulnerabilities_html,
            client_count=client_count,
            clients_html=clients_html,
            handshakes_html=handshakes_html
        )
        
        with open(filename, 'w') as f:
            f.write(html_content)
            
    def _export_text(self, filename: str):
        """Export analysis as text report"""
        with open(filename, 'w') as f:
            f.write("=" * 70 + "\n")
            f.write("OWAIS-ROOT WiFi Packet Analysis Report\n")
            f.write("=" * 70 + "\n\n")
            
            # Statistics
            stats = self.analysis_results.get('statistics', {})
            f.write(f"📊 STATISTICS\n")
            f.write(f"  Total Packets: {stats.get('total_packets', 0)}\n")
            f.write(f"  File Size: {stats.get('file_size', 0)} bytes\n")
            f.write(f"  Analysis Time: {stats.get('analysis_time', 'Unknown')}\n\n")
            
            # Networks
            network_analysis = self.analysis_results.get('network_analysis', {})
            f.write(f"📶 NETWORKS ({network_analysis.get('total_networks', 0)} found)\n")
            f.write("-" * 50 + "\n")
            
            if 'networks' in network_analysis:
                for bssid, info in network_analysis['networks'].items():
                    f.write(f"\n  SSID: {info.get('ssid', 'Unknown')}\n")
                    f.write(f"  BSSID: {bssid}\n")
                    f.write(f"  Vendor: {info.get('vendor', 'Unknown')}\n")
                    f.write(f"  Encryption: {info.get('encryption', 'Unknown')}\n")
                    f.write(f"  Channel: {info.get('channel', 'Unknown')}\n")
                    f.write(f"  Signal: {info.get('signal_strength', 'Unknown')} dBm\n")
                    f.write(f"  Security: {', '.join(info.get('security', []))}\n")
                    
            # Vulnerabilities
            security_analysis = self.analysis_results.get('security_analysis', {})
            f.write(f"\n\n⚠️ SECURITY VULNERABILITIES\n")
            f.write("-" * 50 + "\n")
            
            for vuln in security_analysis.get('vulnerabilities', []):
                f.write(f"\n  {vuln.get('type', 'Unknown')} [{vuln.get('severity', 'Unknown')}]\n")
                f.write(f"  Description: {vuln.get('description', '')}\n")
                f.write(f"  Affected: {', '.join(vuln.get('affected_networks', []))}\n")
                
            # Recommendations
            if security_analysis.get('recommendations'):
                f.write(f"\n  RECOMMENDATIONS:\n")
                for rec in security_analysis['recommendations']:
                    f.write(f"    • {rec}\n")
                    
    def get_summary(self) -> Dict[str, Any]:
        """Get analysis summary"""
        if not self.analysis_results:
            return {'error': 'No analysis performed'}
            
        summary = {
            'statistics': self.analysis_results.get('statistics', {}),
            'network_count': 0,
            'client_count': 0,
            'vulnerability_count': 0,
            'handshake_count': 0
        }
        
        # Network count
        network_analysis = self.analysis_results.get('network_analysis', {})
        summary['network_count'] = network_analysis.get('total_networks', 0)
        
        # Client count
        client_analysis = self.analysis_results.get('client_analysis', {})
        summary['client_count'] = client_analysis.get('total_clients', 0)
        
        # Vulnerability count
        security_analysis = self.analysis_results.get('security_analysis', {})
        summary['vulnerability_count'] = len(security_analysis.get('vulnerabilities', []))
        
        # Handshake count
        handshake_analysis = self.analysis_results.get('handshake_analysis', {})
        summary['handshake_count'] = len(handshake_analysis.get('complete_handshakes', []))
        
        return summary