"""
WiFi Scanner Module for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import time
import json
import threading
import subprocess
from collections import defaultdict
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import socket
import struct

try:
    from scapy.all import *
    from scapy.layers.dot11 import Dot11, Dot11Beacon, Dot11ProbeResp, Dot11Elt, RadioTap
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False
    print("Warning: Scapy not available. Some features may be limited.")

from utils.logger import get_logger
from utils.shell import run_command, CommandResult

class WiFiScanner:
    """Advanced WiFi network scanner with passive and active scanning capabilities"""
    
    def __init__(self, config: Dict[str, Any], adapter_manager=None, db_manager=None):
        """Initialize WiFi scanner"""
        self.config = config
        self.adapter_manager = adapter_manager
        self.db_manager = db_manager
        self.logger = get_logger(__name__)
        
        # Scanning state
        self.scanning = False
        self.current_scan = None
        self.networks = {}
        self.clients = defaultdict(list)
        
        # Statistics
        self.stats = {
            'total_scans': 0,
            'total_networks': 0,
            'total_clients': 0,
            'start_time': None,
            'last_scan': None
        }
        
        # Configuration
        self.scan_duration = config.get('scan_duration', 10)
        self.channel_hop_interval = config.get('channel_hop_interval', 0.5)
        self.max_scan_time = config.get('max_scan_time', 300)
        
        # Supported channels
        self.channels = {
            '2.4GHz': list(range(1, 14)),
            '5GHz': [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 116, 120, 124, 128, 132, 136, 140, 144,
                    149, 153, 157, 161, 165, 169, 173, 177]
        }
        
        self.logger.info("WiFi Scanner initialized")
        
    def scan_networks(self, adapter: str = None, duration: int = None, 
                     channels: List[int] = None, passive: bool = False) -> List[Dict[str, Any]]:
        """
        Scan for WiFi networks
        
        Args:
            adapter: Wireless adapter interface
            duration: Scan duration in seconds
            channels: Specific channels to scan
            passive: Use passive scanning only
            
        Returns:
            List of discovered networks
        """
        if not adapter:
            adapter = self.config.get('default_adapter', 'wlan0')
            
        if not duration:
            duration = self.scan_duration
            
        self.logger.info(f"Starting network scan on {adapter} for {duration} seconds")
        
        # Set scanning state
        self.scanning = True
        self.current_scan = {
            'adapter': adapter,
            'start_time': datetime.now(),
            'duration': duration,
            'channels': channels,
            'passive': passive
        }
        
        # Discover networks
        networks = []
        
        try:
            # Method 1: Using iw dev scan (modern)
            networks.extend(self._scan_iw(adapter, passive))
            
            # Method 2: Using nmcli (NetworkManager)
            networks.extend(self._scan_nmcli(adapter))
            
            # Method 3: Using scapy for detailed analysis
            if SCAPY_AVAILABLE and not passive:
                networks.extend(self._scan_scapy(adapter, duration, channels))
                
            # Remove duplicates based on BSSID
            networks = self._deduplicate_networks(networks)
            
            # Update network information
            for network in networks:
                self._update_network_info(network)
                
            # Sort by signal strength (descending)
            networks.sort(key=lambda x: x.get('signal', -100), reverse=True)
            
            # Update statistics
            self.stats['total_scans'] += 1
            self.stats['total_networks'] += len(networks)
            self.stats['last_scan'] = datetime.now()
            
            self.logger.info(f"Scan completed. Found {len(networks)} network(s)")
            
            # Save to database if available
            if self.db_manager:
                scan_data = {
                    'timestamp': datetime.now().isoformat(),
                    'adapter': adapter,
                    'duration': duration,
                    'networks_found': len(networks),
                    'networks': networks
                }
                self.db_manager.save_scan(scan_data)
                
        except Exception as e:
            self.logger.error(f"Scan error: {str(e)}")
            networks = []
            
        finally:
            self.scanning = False
            self.current_scan['end_time'] = datetime.now()
            self.current_scan['networks_found'] = len(networks)
            
        return networks
        
    def _scan_iw(self, adapter: str, passive: bool = False) -> List[Dict[str, Any]]:
        """Scan using iw command"""
        networks = []
        
        try:
            cmd = f"iw dev {adapter} scan"
            if passive:
                cmd += " passive"
                
            result = run_command(cmd, timeout=30)
            
            if result.returncode == 0:
                networks = self._parse_iw_scan_output(result.stdout)
                
        except Exception as e:
            self.logger.debug(f"iw scan failed: {str(e)}")
            
        return networks
        
    def _parse_iw_scan_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse iw scan output"""
        networks = []
        current_network = {}
        parsing_bss = False
        
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # New BSS section
            if line.startswith('BSS'):
                # Save previous network if exists
                if current_network and 'bssid' in current_network:
                    networks.append(current_network.copy())
                
                # Start new network
                current_network = {'scan_method': 'iw'}
                parts = line.split()
                if len(parts) > 1:
                    current_network['bssid'] = parts[1].replace('(', '').replace(')', '')
                parsing_bss = True
            
            # End of BSS section
            elif line.startswith('---') or (line.startswith('scan') and 'complete' in line):
                if current_network and 'bssid' in current_network:
                    networks.append(current_network.copy())
                    current_network = {}
                parsing_bss = False
            
            # Parse network properties
            elif parsing_bss:
                if 'signal:' in line:
                    try:
                        parts = line.split('signal:')
                        if len(parts) > 1:
                            signal_str = parts[1].strip().split()[0]
                            # Convert to dBm if needed
                            if 'dBm' in signal_str:
                                current_network['signal'] = float(signal_str.replace('dBm', '').strip())
                            else:
                                current_network['signal'] = float(signal_str)
                    except:
                        pass
                
                elif 'freq:' in line:
                    try:
                        parts = line.split('freq:')
                        if len(parts) > 1:
                            freq = int(parts[1].strip())
                            current_network['frequency'] = freq
                            
                            # Determine channel and band
                            if 2412 <= freq <= 2484:
                                current_network['band'] = '2.4GHz'
                                current_network['channel'] = (freq - 2412) // 5 + 1
                            elif 5180 <= freq <= 5825:
                                current_network['band'] = '5GHz'
                                if freq <= 5240:
                                    current_network['channel'] = (freq - 5180) // 5 + 36
                                elif freq <= 5320:
                                    current_network['channel'] = (freq - 5260) // 5 + 52
                                elif freq <= 5700:
                                    current_network['channel'] = (freq - 5500) // 5 + 100
                                else:
                                    current_network['channel'] = (freq - 5745) // 5 + 149
                    except:
                        pass
                
                elif 'SSID:' in line:
                    try:
                        parts = line.split('SSID:')
                        if len(parts) > 1:
                            ssid = parts[1].strip()
                            current_network['ssid'] = ssid if ssid else '<Hidden>'
                    except:
                        pass
                
                elif 'primary channel:' in line:
                    try:
                        parts = line.split('primary channel:')
                        if len(parts) > 1:
                            channel = int(parts[1].strip())
                            current_network['channel'] = channel
                    except:
                        pass
        
        # Add last network if exists
        if current_network and 'bssid' in current_network:
            networks.append(current_network)
        
        # Add missing SSIDs from AP names
        for network in networks:
            if 'ssid' not in network or network['ssid'] == '<Hidden>':
                network['ssid'] = self._get_ap_name(network.get('bssid', ''))
        
        return networks
        
    def _scan_nmcli(self, adapter: str) -> List[Dict[str, Any]]:
        """Scan using nmcli"""
        networks = []
        
        try:
            cmd = f"nmcli -t -f SSID,BSSID,FREQ,SIGNAL,SECURITY dev wifi list ifname {adapter}"
            result = run_command(cmd, timeout=20)
            
            if result.returncode == 0:
                networks = self._parse_nmcli_output(result.stdout)
                
        except Exception as e:
            self.logger.debug(f"nmcli scan failed: {str(e)}")
            
        return networks
        
    def _parse_nmcli_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse nmcli output"""
        networks = []
        
        for line in output.split('\n'):
            if line.strip():
                parts = line.split(':')
                if len(parts) >= 5:
                    try:
                        network = {
                            'scan_method': 'nmcli',
                            'ssid': parts[0] if parts[0] else '<Hidden>',
                            'bssid': parts[1].upper(),
                            'frequency': int(parts[2]),
                            'signal': int(parts[3].replace('%', '')),
                            'encryption': parts[4] if len(parts) > 4 else 'Unknown'
                        }
                        
                        # Convert signal percentage to dBm approximation
                        if 'signal' in network:
                            percentage = network['signal']
                            # Approximate conversion: 100% = -20dBm, 0% = -100dBm
                            network['signal'] = -100 + (percentage * 0.8)
                        
                        # Determine channel and band
                        freq = network.get('frequency', 0)
                        if 2412 <= freq <= 2484:
                            network['band'] = '2.4GHz'
                            network['channel'] = (freq - 2412) // 5 + 1
                        elif 5180 <= freq <= 5825:
                            network['band'] = '5GHz'
                            network['channel'] = (freq - 5180) // 5 + 36
                        
                        networks.append(network)
                    except:
                        continue
        
        return networks
        
    def _scan_scapy(self, adapter: str, duration: int, channels: List[int] = None) -> List[Dict[str, Any]]:
        """Scan using Scapy for detailed packet analysis"""
        if not SCAPY_AVAILABLE:
            return []
            
        networks = []
        discovered_bssids = set()
        
        def packet_handler(pkt):
            """Handle captured packets"""
            try:
                # Check if it's a beacon or probe response
                if pkt.haslayer(Dot11Beacon) or pkt.haslayer(Dot11ProbeResp):
                    # Get BSSID
                    if pkt.addr2:
                        bssid = pkt.addr2
                        
                        # Skip if already processed
                        if bssid in discovered_bssids:
                            return
                            
                        discovered_bssids.add(bssid)
                        
                        # Extract network info
                        network = self._extract_network_info_from_packet(pkt)
                        if network:
                            networks.append(network)
                            
            except Exception as e:
                self.logger.debug(f"Packet handler error: {str(e)}")
                
        try:
            # Set monitor mode if needed
            if not self._is_monitor_mode(adapter):
                self.logger.warning(f"{adapter} not in monitor mode. Some features limited.")
                
            # Start sniffing
            self.logger.debug(f"Starting scapy sniff on {adapter} for {duration} seconds")
            
            # Channel hopping if channels specified
            if channels:
                # Create channel hopping thread
                hop_thread = threading.Thread(
                    target=self._channel_hopper,
                    args=(adapter, channels, duration),
                    daemon=True
                )
                hop_thread.start()
                
            # Sniff packets
            sniff(
                iface=adapter,
                prn=packet_handler,
                timeout=duration,
                store=0
            )
            
        except Exception as e:
            self.logger.error(f"Scapy scan error: {str(e)}")
            
        return networks
        
    def _extract_network_info_from_packet(self, pkt) -> Optional[Dict[str, Any]]:
        """Extract network information from packet"""
        try:
            # Basic info
            bssid = pkt.addr2
            ssid = None
            channel = None
            signal = pkt.dBm_AntSignal if hasattr(pkt, 'dBm_AntSignal') else None
            encryption = "Open"
            
            # Extract SSID from beacon frame
            if pkt.haslayer(Dot11Elt):
                elt = pkt[Dot11Elt]
                while isinstance(elt, Dot11Elt):
                    if elt.ID == 0:  # SSID
                        if elt.info:
                            try:
                                ssid = elt.info.decode('utf-8', errors='ignore')
                            except:
                                ssid = str(elt.info)
                    elif elt.ID == 3:  # Channel
                        channel = ord(elt.info)
                    elif elt.ID == 48:  # RSN (WPA2)
                        encryption = "WPA2"
                    elif elt.ID == 221:  # Vendor Specific
                        # Check for WPA
                        if elt.info.startswith(b'\x00P\xf2\x01'):
                            encryption = "WPA"
                    elt = elt.payload
            
            # If no SSID found
            if not ssid:
                ssid = '<Hidden>'
            
            network = {
                'bssid': bssid,
                'ssid': ssid,
                'channel': channel,
                'signal': signal,
                'encryption': encryption,
                'scan_method': 'scapy',
                'timestamp': datetime.now().isoformat()
            }
            
            # Determine band
            if channel:
                if 1 <= channel <= 14:
                    network['band'] = '2.4GHz'
                elif 36 <= channel <= 165:
                    network['band'] = '5GHz'
            
            return network
            
        except Exception as e:
            self.logger.debug(f"Error extracting network info: {str(e)}")
            return None
            
    def _channel_hopper(self, adapter: str, channels: List[int], duration: int):
        """Hop between channels during scan"""
        start_time = time.time()
        
        while time.time() - start_time < duration:
            for channel in channels:
                if not self.scanning:
                    break
                    
                try:
                    cmd = f"iw dev {adapter} set channel {channel}"
                    run_command(cmd)
                    time.sleep(self.channel_hop_interval)
                    
                except Exception as e:
                    self.logger.debug(f"Channel hop error: {str(e)}")
                    
    def _is_monitor_mode(self, adapter: str) -> bool:
        """Check if adapter is in monitor mode"""
        try:
            cmd = f"iw dev {adapter} info"
            result = run_command(cmd)
            return 'type monitor' in result.stdout.lower()
        except:
            return False
            
    def _deduplicate_networks(self, networks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate networks based on BSSID"""
        unique_networks = {}
        
        for network in networks:
            bssid = network.get('bssid')
            if bssid:
                # If we already have this BSSID, merge information
                if bssid in unique_networks:
                    existing = unique_networks[bssid]
                    # Update with new information if available
                    for key, value in network.items():
                        if value and not existing.get(key):
                            existing[key] = value
                else:
                    unique_networks[bssid] = network
                    
        return list(unique_networks.values())
        
    def _update_network_info(self, network: Dict[str, Any]):
        """Update network with additional information"""
        bssid = network.get('bssid')
        
        if not bssid:
            return
            
        # Get AP manufacturer from BSSID
        network['manufacturer'] = self._get_ap_manufacturer(bssid)
        
        # Get AP name if not already present
        if 'ssid' not in network or network['ssid'] == '<Hidden>':
            network['ssid'] = self._get_ap_name(bssid)
        
        # Calculate approximate distance based on signal strength
        signal = network.get('signal')
        if signal:
            if signal >= -30:
                network['distance_approx'] = '< 1m'
            elif signal >= -50:
                network['distance_approx'] = '1-5m'
            elif signal >= -60:
                network['distance_approx'] = '5-10m'
            elif signal >= -70:
                network['distance_approx'] = '10-20m'
            elif signal >= -80:
                network['distance_approx'] = '20-30m'
            else:
                network['distance_approx'] = '> 30m'
                
        # Determine security level
        encryption = network.get('encryption', '').upper()
        if 'WPA3' in encryption:
            network['security_level'] = 'High'
        elif 'WPA2' in encryption:
            network['security_level'] = 'Medium'
        elif 'WPA' in encryption:
            network['security_level'] = 'Low'
        elif 'WEP' in encryption:
            network['security_level'] = 'Very Low'
        else:
            network['security_level'] = 'None'
            
        # Add timestamps
        if 'first_seen' not in network:
            network['first_seen'] = datetime.now().isoformat()
            
        network['last_seen'] = datetime.now().isoformat()
        
    def _get_ap_name(self, bssid: str) -> str:
        """Get AP name from BSSID using OUI lookup"""
        try:
            # First 3 bytes (6 characters) are OUI
            oui = bssid.replace(':', '')[:6].upper()
            
            # Common OUI prefixes
            oui_map = {
                '001FC9': 'Ubiquiti',
                '000E8E': 'Aruba',
                '000B86': 'Cisco',
                '0016C8': 'Netgear',
                '001E2A': 'Motorola',
                '001F33': 'Buffalo',
                '0022F7': 'TP-Link',
                '002722': 'D-Link',
                '004096': 'Apple',
                '0050F2': 'Microsoft',
                '00A0C9': 'Intel',
                '00E075': 'ASUS',
                '00E0FC': 'Belkin',
                '00E091': 'Hewlett-Packard',
                '0018E7': 'Dell',
                '001EC2': 'Samsung',
                '0024BE': 'Linksys',
                '001DE1': 'Sony',
                '0014A4': 'Google'
            }
            
            return oui_map.get(oui, 'Unknown')
        except:
            return 'Unknown'
        
    def _get_ap_manufacturer(self, bssid: str) -> str:
        """Get AP manufacturer from BSSID"""
        return self._get_ap_name(bssid)
        
    def scan_clients(self, adapter: str, bssid: str = None, 
                    channel: int = None, duration: int = 30) -> List[Dict[str, Any]]:
        """
        Scan for clients on a network
        
        Args:
            adapter: Wireless adapter interface
            bssid: Specific BSSID to monitor (optional)
            channel: Channel to listen on
            duration: Scan duration in seconds
            
        Returns:
            List of discovered clients
        """
        clients = []
        
        if not SCAPY_AVAILABLE:
            self.logger.error("Scapy required for client scanning")
            return clients
            
        try:
            # Set channel if specified
            if channel:
                cmd = f"iw dev {adapter} set channel {channel}"
                run_command(cmd)
                
            def client_packet_handler(pkt):
                """Handle client discovery packets"""
                try:
                    # Check for data packets
                    if pkt.haslayer(Dot11):
                        # Client to AP (ToDS = 1, FromDS = 0)
                        if pkt.FCfield & 0x1 and not pkt.FCfield & 0x2:
                            client_mac = pkt.addr2
                            ap_mac = pkt.addr1
                            
                            # Filter by BSSID if specified
                            if bssid and ap_mac != bssid:
                                return
                                
                            # AP to client (ToDS = 0, FromDS = 1)
                        elif not pkt.FCfield & 0x1 and pkt.FCfield & 0x2:
                            client_mac = pkt.addr1
                            ap_mac = pkt.addr2
                            
                            # Filter by BSSID if specified
                            if bssid and ap_mac != bssid:
                                return
                                
                        else:
                            return
                            
                        # Check if client already in list
                        existing_client = next((c for c in clients if c['mac'] == client_mac), None)
                        
                        if existing_client:
                            existing_client['last_seen'] = datetime.now().isoformat()
                            existing_client['packet_count'] = existing_client.get('packet_count', 0) + 1
                        else:
                            client_info = {
                                'mac': client_mac,
                                'ap_mac': ap_mac,
                                'first_seen': datetime.now().isoformat(),
                                'last_seen': datetime.now().isoformat(),
                                'packet_count': 1,
                                'signal': pkt.dBm_AntSignal if hasattr(pkt, 'dBm_AntSignal') else None
                            }
                            clients.append(client_info)
                            
                except Exception as e:
                    self.logger.debug(f"Client packet handler error: {str(e)}")
                    
            # Start sniffing
            sniff(
                iface=adapter,
                prn=client_packet_handler,
                timeout=duration,
                store=0
            )
            
            self.logger.info(f"Client scan completed. Found {len(clients)} client(s)")
            
        except Exception as e:
            self.logger.error(f"Client scan error: {str(e)}")
            
        return clients
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get scanning statistics"""
        stats = self.stats.copy()
        stats['current_networks'] = len(self.networks)
        stats['current_clients'] = sum(len(clients) for clients in self.clients.values())
        stats['scanning'] = self.scanning
        
        if self.current_scan:
            stats['current_scan'] = self.current_scan
            
        return stats
        
    def stop(self):
        """Stop scanning"""
        self.scanning = False
        self.logger.info("WiFi Scanner stopped")
        
    def __del__(self):
        """Cleanup"""
        self.stop()
