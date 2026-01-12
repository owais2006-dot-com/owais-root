"""
Adapter manager for OWAIS-ROOT Framework
"""

import os
import subprocess
from typing import Dict, List, Any, Optional
from enum import Enum

from utils.logger import get_logger

class AdapterMode(Enum):
    """Adapter modes"""
    MANAGED = "managed"
    MONITOR = "monitor"
    AP = "ap"
    ADHOC = "adhoc"

class AdapterState(Enum):
    """Adapter states"""
    UP = "up"
    DOWN = "down"
    UNKNOWN = "unknown"

class AdapterManager:
    """Manager for wireless adapters"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize adapter manager"""
        self.config = config
        self.logger = get_logger(__name__)
        self.adapters = {}
        self.simulation_mode = True  # Default to simulation
        
    def detect_adapters(self) -> List[Dict[str, Any]]:
        """Detect available wireless adapters"""
        adapters = []
        
        try:
            # Try to detect real adapters first
            # Method 1: Using iw
            try:
                result = subprocess.run(["iw", "dev"], 
                                      capture_output=True, 
                                      text=True, 
                                      timeout=5)
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    current_adapter = None
                    
                    for line in lines:
                        if "Interface" in line:
                            iface = line.split()[-1]
                            current_adapter = {
                                "interface": iface,
                                "driver": self._get_driver(iface),
                                "chipset": "Unknown",
                                "mac_address": self._get_mac(iface),
                                "mode": "managed",
                                "state": "up" if self._is_up(iface) else "down",
                                "monitor_capable": True,
                                "injection_capable": True,
                                "bands": ["2.4GHz", "5GHz"],
                                "capabilities": ["monitor", "injection"]
                            }
                            adapters.append(current_adapter)
                            self.simulation_mode = False
            except:
                pass
            
            # Method 2: Check sysfs
            try:
                if os.path.exists('/sys/class/net'):
                    for iface in os.listdir('/sys/class/net'):
                        if iface.startswith(('wlan', 'wlx', 'wlp')):
                            # Check if not already added
                            if not any(a.get("interface") == iface for a in adapters):
                                adapter = {
                                    "interface": iface,
                                    "driver": self._get_driver(iface),
                                    "chipset": "Unknown",
                                    "mac_address": self._get_mac(iface),
                                    "mode": "managed",
                                    "state": "up" if self._is_up(iface) else "down",
                                    "monitor_capable": True,
                                    "injection_capable": True,
                                    "bands": ["2.4GHz"],
                                    "capabilities": ["monitor"]
                                }
                                adapters.append(adapter)
                                self.simulation_mode = False
            except:
                pass
            
            # If no real adapters found, create simulation adapter
            if not adapters:
                self.logger.info("No physical adapters found, using simulation mode")
                adapters.append({
                    "interface": "wlan0",
                    "driver": "simulation",
                    "chipset": "Virtual WiFi Adapter",
                    "mac_address": "00:11:22:33:44:55",
                    "mode": "managed",
                    "state": "up",
                    "monitor_capable": True,
                    "injection_capable": True,
                    "bands": ["2.4GHz", "5GHz"],
                    "capabilities": ["monitor", "injection", "simulation"]
                })
                self.simulation_mode = True
            
            # Store adapters
            for adapter in adapters:
                self.adapters[adapter["interface"]] = adapter
            
            return adapters
            
        except Exception as e:
            self.logger.error(f"Error detecting adapters: {e}")
            # Return simulation adapter on error
            return [{
                "interface": "wlan0",
                "driver": "simulation",
                "chipset": "Virtual WiFi Adapter",
                "mac_address": "00:11:22:33:44:55",
                "mode": "managed",
                "state": "up",
                "monitor_capable": True,
                "injection_capable": True,
                "bands": ["2.4GHz", "5GHz"],
                "capabilities": ["monitor", "injection", "simulation"]
            }]
    
    def _get_driver(self, interface: str) -> str:
        """Get driver for interface"""
        try:
            driver_path = f"/sys/class/net/{interface}/device/driver"
            if os.path.exists(driver_path):
                return os.path.basename(os.readlink(driver_path))
        except:
            pass
        return "Unknown"
    
    def _get_mac(self, interface: str) -> str:
        """Get MAC address for interface"""
        try:
            with open(f"/sys/class/net/{interface}/address", 'r') as f:
                return f.read().strip()
        except:
            return "00:00:00:00:00:00"
    
    def _is_up(self, interface: str) -> bool:
        """Check if interface is up"""
        try:
            with open(f"/sys/class/net/{interface}/operstate", 'r') as f:
                return f.read().strip() == "up"
        except:
            return False
    
    def get_adapter(self, interface: str) -> Optional[Dict[str, Any]]:
        """Get adapter by interface"""
        return self.adapters.get(interface)
    
    def set_adapter_mode(self, interface: str, mode: AdapterMode) -> bool:
        """Set adapter mode"""
        if interface in self.adapters:
            if self.simulation_mode:
                self.adapters[interface]["mode"] = mode.value
                self.logger.info(f"Simulation: Set {interface} to {mode.value} mode")
                return True
            else:
                # Real implementation would use iw or airmon-ng
                try:
                    if mode == AdapterMode.MONITOR:
                        result = subprocess.run(["airmon-ng", "start", interface],
                                              capture_output=True, text=True)
                    elif mode == AdapterMode.MANAGED:
                        result = subprocess.run(["airmon-ng", "stop", interface],
                                              capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        self.adapters[interface]["mode"] = mode.value
                        return True
                except:
                    pass
        return False
    
    def set_channel(self, interface: str, channel: int) -> bool:
        """Set adapter channel"""
        if interface in self.adapters:
            if self.simulation_mode:
                self.adapters[interface]["channel"] = channel
                self.logger.info(f"Simulation: Set {interface} to channel {channel}")
                return True
            else:
                try:
                    result = subprocess.run(["iw", "dev", interface, "set", "channel", str(channel)],
                                          capture_output=True, text=True)
                    return result.returncode == 0
                except:
                    pass
        return False
    
    def is_monitor_mode(self, interface: str) -> bool:
        """Check if adapter is in monitor mode"""
        adapter = self.get_adapter(interface)
        if adapter:
            return adapter.get("mode") == "monitor"
        return False
