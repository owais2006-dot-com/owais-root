"""
Monitor Mode Manager for OWAIS-ROOT Framework
Educational Purposes Only
"""

import os
import sys
import time
import subprocess
import threading
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

from utils.logger import get_logger
from utils.shell import run_command, CommandResult

class MonitorModeManager:
    """Manager for monitor mode operations on wireless adapters"""
    
    def __init__(self, config: Dict[str, Any], adapter_manager=None):
        """Initialize monitor mode manager"""
        self.config = config
        self.adapter_manager = adapter_manager
        self.logger = get_logger(__name__)
        
        # Monitor mode state
        self.monitor_adapters = {}  # interface -> monitor interface
        self.original_states = {}   # interface -> original mode
        
        # Supported drivers with monitor mode capabilities
        self.supported_drivers = [
            'ath9k', 'ath9k_htc', 'ath10k_pci', 'ath10k_usb',
            'rtl8187', 'rtl8192cu', 'rtl8192ce', 'rtl8192de',
            'rtl8812au', 'rtl8814au', 'rtl88x2bu', 'rtl88x2cu',
            'iwlwifi', 'brcmfmac', 'brcmsmac', 'b43', 'b43legacy',
            'mt7601u', 'mt7610u', 'mt7612u', 'rt2800usb', 'rt2800pci',
            'zd1211rw', 'hostap', 'mac80211_hwsim'  # simulation
        ]
        
        self.logger.info("Monitor Mode Manager initialized")
        
    def enable_monitor_mode(self, interface: str, monitor_interface: str = None) -> Tuple[bool, str]:
        """
        Enable monitor mode on wireless adapter
        
        Args:
            interface: Wireless adapter interface (e.g., wlan0)
            monitor_interface: Desired monitor interface name (optional)
            
        Returns:
            Tuple of (success, monitor_interface_name)
        """
        self.logger.info(f"Enabling monitor mode on {interface}")
        
        # Check if already in monitor mode
        if self.is_monitor_mode(interface):
            self.logger.info(f"{interface} is already in monitor mode")
            return True, interface
            
        # Save original state
        original_mode = self.get_interface_mode(interface)
        if original_mode:
            self.original_states[interface] = original_mode
            
        # Try different methods to enable monitor mode
        methods = [
            self._enable_via_iw,
            self._enable_via_iwconfig,
            self._enable_via_airmon_ng,
            self._enable_via_macchanger,
        ]
        
        success = False
        monitor_iface = None
        
        for method in methods:
            try:
                self.logger.debug(f"Trying method: {method.__name__}")
                success, monitor_iface = method(interface, monitor_interface)
                if success:
                    break
            except Exception as e:
                self.logger.debug(f"Method {method.__name__} failed: {str(e)}")
                continue
                
        if success and monitor_iface:
            self.monitor_adapters[interface] = monitor_iface
            self.logger.info(f"Monitor mode enabled: {interface} -> {monitor_iface}")
            
            # Verify monitor mode
            if self.verify_monitor_mode(monitor_iface):
                self.logger.info(f"Verified monitor mode on {monitor_iface}")
            else:
                self.logger.warning(f"Monitor mode verification failed for {monitor_iface}")
                success = False
                
        else:
            self.logger.error(f"Failed to enable monitor mode on {interface}")
            # Restore original state if we saved it
            if interface in self.original_states:
                self._restore_original_mode(interface)
                
        return success, monitor_iface
        
    def _enable_via_iw(self, interface: str, monitor_interface: str = None) -> Tuple[bool, str]:
        """Enable monitor mode using iw command"""
        try:
            # Bring interface down
            run_command(f"ip link set {interface} down")
            
            # Set monitor mode
            cmd = f"iw dev {interface} set type monitor"
            result = run_command(cmd)
            
            if result.returncode != 0:
                return False, None
                
            # Bring interface up
            run_command(f"ip link set {interface} up")
            
            # Set channel to avoid errors
            run_command(f"iw dev {interface} set channel 1")
            
            return True, interface
            
        except Exception as e:
            self.logger.debug(f"iw method failed: {str(e)}")
            return False, None
            
    def _enable_via_iwconfig(self, interface: str, monitor_interface: str = None) -> Tuple[bool, str]:
        """Enable monitor mode using iwconfig command"""
        try:
            # Bring interface down
            run_command(f"ifconfig {interface} down")
            
            # Set monitor mode
            cmd = f"iwconfig {interface} mode monitor"
            result = run_command(cmd)
            
            if result.returncode != 0:
                return False, None
                
            # Bring interface up
            run_command(f"ifconfig {interface} up")
            
            return True, interface
            
        except Exception as e:
            self.logger.debug(f"iwconfig method failed: {str(e)}")
            return False, None
            
    def _enable_via_airmon_ng(self, interface: str, monitor_interface: str = None) -> Tuple[bool, str]:
        """Enable monitor mode using airmon-ng"""
        try:
            # Kill interfering processes
            run_command("airmon-ng check kill")
            
            # Start monitor mode
            cmd = f"airmon-ng start {interface}"
            if monitor_interface:
                cmd += f" -m {monitor_interface}"
                
            result = run_command(cmd)
            
            if result.returncode != 0:
                return False, None
                
            # Parse output to find monitor interface
            output = result.stdout
            monitor_iface = None
            
            for line in output.split('\n'):
                if 'monitor mode enabled on' in line.lower():
                    parts = line.split()
                    for part in parts:
                        if 'mon' in part.lower() and (part.startswith('wlan') or part.startswith('wlx') or part.startswith('mon')):
                            monitor_iface = part.strip(')').strip('(').strip()
                            break
                            
            if not monitor_iface:
                # Try to find it by checking interfaces
                cmd = "iwconfig 2>/dev/null | grep -E '^(mon|wl|wlan)' | grep 'Mode:Monitor' | awk '{print $1}'"
                result = run_command(cmd)
                if result.stdout:
                    monitor_iface = result.stdout.strip()
                    
            return bool(monitor_iface), monitor_iface
            
        except Exception as e:
            self.logger.debug(f"airmon-ng method failed: {str(e)}")
            return False, None
            
    def _enable_via_macchanger(self, interface: str, monitor_interface: str = None) -> Tuple[bool, str]:
        """Alternative method using macchanger"""
        try:
            # Bring interface down
            run_command(f"ifconfig {interface} down")
            
            # Change MAC address (sometimes helps with driver issues)
            run_command(f"macchanger -r {interface}")
            
            # Set monitor mode
            run_command(f"iwconfig {interface} mode monitor")
            
            # Bring interface up
            run_command(f"ifconfig {interface} up")
            
            return True, interface
            
        except Exception as e:
            self.logger.debug(f"macchanger method failed: {str(e)}")
            return False, None
            
    def disable_monitor_mode(self, interface: str) -> bool:
        """
        Disable monitor mode and restore original state
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            Success status
        """
        self.logger.info(f"Disabling monitor mode on {interface}")
        
        # Check if we have a monitor interface mapping
        monitor_iface = None
        original_iface = None
        
        for orig, mon in self.monitor_adapters.items():
            if mon == interface:
                monitor_iface = interface
                original_iface = orig
                break
            elif orig == interface:
                monitor_iface = self.monitor_adapters.get(interface)
                original_iface = interface
                break
                
        if not monitor_iface:
            monitor_iface = interface
            original_iface = interface
            
        try:
            # Bring interface down
            run_command(f"ip link set {monitor_iface} down")
            
            # Restore original mode if known
            if original_iface in self.original_states:
                original_mode = self.original_states[original_iface]
                self.logger.debug(f"Restoring original mode: {original_mode}")
                
                if original_mode == 'managed':
                    # Set managed mode
                    cmd = f"iw dev {monitor_iface} set type managed"
                    run_command(cmd)
                    
                # If using airmon-ng, stop it
                if 'mon' in monitor_iface:
                    cmd = f"airmon-ng stop {monitor_iface}"
                    run_command(cmd)
                    
            else:
                # Default to managed mode
                cmd = f"iw dev {monitor_iface} set type managed"
                run_command(cmd)
                
            # Bring interface up
            run_command(f"ip link set {original_iface} up" if original_iface != monitor_iface else 
                       f"ip link set {monitor_iface} up")
            
            # Clean up state
            if original_iface in self.monitor_adapters:
                del self.monitor_adapters[original_iface]
            if original_iface in self.original_states:
                del self.original_states[original_iface]
                
            self.logger.info(f"Monitor mode disabled on {monitor_iface}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to disable monitor mode: {str(e)}")
            return False
            
    def get_interface_mode(self, interface: str) -> Optional[str]:
        """
        Get current mode of wireless interface
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            Interface mode (monitor, managed, etc.) or None
        """
        try:
            # Try iw first
            cmd = f"iw dev {interface} info 2>/dev/null"
            result = run_command(cmd)
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'type' in line.lower():
                        parts = line.split()
                        if len(parts) > 1:
                            return parts[1].strip()
                            
            # Try iwconfig as fallback
            cmd = f"iwconfig {interface} 2>/dev/null | grep -i mode"
            result = run_command(cmd)
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'mode:' in line.lower():
                        parts = line.split(':')
                        if len(parts) > 1:
                            return parts[1].strip().split()[0]
                            
        except Exception as e:
            self.logger.debug(f"Error getting interface mode: {str(e)}")
            
        return None
        
    def is_monitor_mode(self, interface: str) -> bool:
        """
        Check if interface is in monitor mode
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            True if in monitor mode
        """
        mode = self.get_interface_mode(interface)
        return mode and 'monitor' in mode.lower()
        
    def verify_monitor_mode(self, interface: str) -> bool:
        """
        Verify monitor mode is working
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            True if monitor mode is verified
        """
        if not self.is_monitor_mode(interface):
            return False
            
        # Additional verification: check if we can set channel
        try:
            # Try to set channel 1
            cmd = f"iw dev {interface} set channel 1"
            result = run_command(cmd)
            
            if result.returncode != 0:
                return False
                
            # Check packet injection capability
            return self.check_packet_injection(interface)
            
        except Exception as e:
            self.logger.debug(f"Monitor mode verification error: {str(e)}")
            return False
            
    def check_packet_injection(self, interface: str) -> bool:
        """
        Check if packet injection is supported
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            True if packet injection is supported
        """
        try:
            # Try to send a test packet using aireplay-ng
            cmd = f"aireplay-ng --test {interface} 2>&1"
            result = run_command(cmd, timeout=5)
            
            if 'Injection is working!' in result.stdout:
                return True
                
            # Alternative check using mdk4
            cmd = f"mdk4 {interface} d 2>&1 | head -20"
            result = run_command(cmd, timeout=3)
            
            if 'starting' in result.stdout.lower() and 'attack' in result.stdout.lower():
                return True
                
        except Exception as e:
            self.logger.debug(f"Packet injection check error: {str(e)}")
            
        return False
        
    def get_available_channels(self, interface: str) -> Dict[str, List[int]]:
        """
        Get available channels for interface
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            Dictionary of bands and available channels
        """
        channels = {
            '2.4GHz': [],
            '5GHz': [],
            '6GHz': []
        }
        
        try:
            cmd = f"iwlist {interface} frequency 2>/dev/null"
            result = run_command(cmd)
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    line = line.strip()
                    if 'Channel' in line and 'Frequency' in line:
                        try:
                            # Parse channel number
                            parts = line.split()
                            for part in parts:
                                if part.startswith('Channel'):
                                    chan_str = part.split(':')[1]
                                    channel = int(chan_str)
                                    
                                    # Determine band
                                    if 1 <= channel <= 14:
                                        channels['2.4GHz'].append(channel)
                                    elif 36 <= channel <= 165:
                                        channels['5GHz'].append(channel)
                                    elif 1 <= channel <= 93:  # Wi-Fi 6E
                                        channels['6GHz'].append(channel)
                                        
                        except (ValueError, IndexError):
                            continue
                            
            # If no channels found, provide defaults
            if not any(channels.values()):
                channels['2.4GHz'] = list(range(1, 14))
                channels['5GHz'] = [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 116, 120, 
                                   124, 128, 132, 136, 140, 144, 149, 153, 157, 161, 165]
                
        except Exception as e:
            self.logger.error(f"Error getting channels: {str(e)}")
            
        return channels
        
    def set_channel(self, interface: str, channel: int) -> bool:
        """
        Set channel for monitor interface
        
        Args:
            interface: Wireless adapter interface
            channel: Channel number
            
        Returns:
            Success status
        """
        try:
            cmd = f"iw dev {interface} set channel {channel}"
            result = run_command(cmd)
            
            if result.returncode == 0:
                self.logger.debug(f"Channel set to {channel} on {interface}")
                return True
            else:
                # Try alternative method
                cmd = f"iwconfig {interface} channel {channel}"
                result = run_command(cmd)
                return result.returncode == 0
                
        except Exception as e:
            self.logger.error(f"Error setting channel: {str(e)}")
            return False
            
    def channel_hop(self, interface: str, channels: List[int], interval: float = 0.5):
        """
        Automatically hop between channels
        
        Args:
            interface: Wireless adapter interface
            channels: List of channels to hop through
            interval: Time to spend on each channel
        """
        self.logger.info(f"Starting channel hopping on {interface}")
        
        def hop_loop():
            while getattr(self, '_hopping', False):
                for channel in channels:
                    if not getattr(self, '_hopping', False):
                        break
                        
                    self.set_channel(interface, channel)
                    time.sleep(interval)
                    
        # Start hopping thread
        self._hopping = True
        self._hop_thread = threading.Thread(target=hop_loop, daemon=True)
        self._hop_thread.start()
        
    def stop_channel_hop(self):
        """Stop channel hopping"""
        self._hopping = False
        if hasattr(self, '_hop_thread'):
            self._hop_thread.join(timeout=2)
            
    def get_adapter_info(self, interface: str) -> Dict[str, Any]:
        """
        Get detailed information about wireless adapter
        
        Args:
            interface: Wireless adapter interface
            
        Returns:
            Dictionary with adapter information
        """
        info = {
            'interface': interface,
            'mode': None,
            'driver': None,
            'chipset': None,
            'mac_address': None,
            'supported_modes': [],
            'channels': [],
            'tx_power': None,
            'monitor_capable': False,
            'injection_capable': False
        }
        
        try:
            # Get mode
            info['mode'] = self.get_interface_mode(interface)
            
            # Get MAC address
            cmd = f"cat /sys/class/net/{interface}/address 2>/dev/null"
            result = run_command(cmd)
            if result.stdout:
                info['mac_address'] = result.stdout.strip()
                
            # Get driver info
            cmd = f"ethtool -i {interface} 2>/dev/null"
            result = run_command(cmd)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'driver:' in line:
                        info['driver'] = line.split(':')[1].strip()
                    elif 'bus-info:' in line:
                        info['chipset'] = line.split(':')[1].strip()
                        
            # Get supported modes
            cmd = f"iw list 2>/dev/null | grep -A 10 'Supported interface modes'"
            result = run_command(cmd)
            if result.returncode == 0:
                modes = []
                for line in result.stdout.split('\n'):
                    if '* ' in line:
                        mode = line.split('* ')[1].strip()
                        modes.append(mode)
                info['supported_modes'] = modes
                
            # Get channels
            info['channels'] = self.get_available_channels(interface)
            
            # Get TX power
            cmd = f"iwconfig {interface} 2>/dev/null | grep -i 'tx-power'"
            result = run_command(cmd)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'Tx-Power' in line:
                        parts = line.split('=')
                        if len(parts) > 1:
                            info['tx_power'] = parts[1].strip().split()[0]
                            
            # Check monitor capability
            info['monitor_capable'] = 'monitor' in str(info['supported_modes']).lower()
            
            # Check injection capability
            info['injection_capable'] = self.check_packet_injection(interface)
            
        except Exception as e:
            self.logger.error(f"Error getting adapter info: {str(e)}")
            
        return info
        
    def _restore_original_mode(self, interface: str):
        """Restore interface to original mode"""
        if interface in self.original_states:
            original_mode = self.original_states[interface]
            
            try:
                # Bring interface down
                run_command(f"ip link set {interface} down")
                
                # Set original mode
                if original_mode == 'managed':
                    cmd = f"iw dev {interface} set type managed"
                elif original_mode == 'monitor':
                    cmd = f"iw dev {interface} set type monitor"
                else:
                    cmd = f"iw dev {interface} set type {original_mode}"
                    
                run_command(cmd)
                
                # Bring interface up
                run_command(f"ip link set {interface} up")
                
                self.logger.info(f"Restored {interface} to {original_mode} mode")
                
            except Exception as e:
                self.logger.error(f"Failed to restore original mode: {str(e)}")
                
    def get_monitor_interfaces(self) -> List[str]:
        """Get list of interfaces in monitor mode"""
        monitor_interfaces = []
        
        try:
            # Check all network interfaces
            cmd = "iwconfig 2>/dev/null | grep -E '^(wl|wlan|mon|ath|ra)' | grep -i 'mode:monitor' | awk '{print $1}'"
            result = run_command(cmd)
            
            if result.stdout:
                monitor_interfaces = [iface.strip() for iface in result.stdout.split('\n') if iface.strip()]
                
        except Exception as e:
            self.logger.debug(f"Error getting monitor interfaces: {str(e)}")
            
        return monitor_interfaces
        
    def cleanup(self):
        """Cleanup all monitor interfaces"""
        self.logger.info("Cleaning up monitor interfaces...")
        
        # Stop channel hopping if active
        if hasattr(self, '_hopping') and self._hopping:
            self.stop_channel_hop()
            
        # Disable monitor mode on all interfaces we enabled
        interfaces_to_cleanup = list(self.monitor_adapters.keys()) + list(self.monitor_adapters.values())
        
        for interface in set(interfaces_to_cleanup):
            if interface:
                try:
                    self.disable_monitor_mode(interface)
                except Exception as e:
                    self.logger.debug(f"Error cleaning up {interface}: {str(e)}")
                    
        # Clear state
        self.monitor_adapters.clear()
        self.original_states.clear()
        
        self.logger.info("Cleanup completed")
        
    def __del__(self):
        """Destructor - cleanup on exit"""
        self.cleanup()