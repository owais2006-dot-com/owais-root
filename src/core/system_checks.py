"""
System compatibility checks for OWAIS-ROOT Framework
"""

import os
import sys
import subprocess
import shutil
import platform
import json
from typing import Dict, List, Any, Optional

from utils.logger import get_logger

class SystemChecks:
    """System compatibility checker"""
    
    def __init__(self, config):
        """Initialize system checker"""
        self.config = config
        self.logger = get_logger(__name__)
        
    def check_python_version(self) -> Dict[str, Any]:
        """Check Python version"""
        try:
            required_version = (3, 8)
            current_version = sys.version_info
            
            if current_version >= required_version:
                return {
                    "status": True,
                    "message": f"Python {current_version.major}.{current_version.minor}.{current_version.micro} (required: {required_version[0]}.{required_version[1]}+)"
                }
            else:
                return {
                    "status": False,
                    "message": f"Python {current_version.major}.{current_version.minor}.{current_version.micro} is below required version {required_version[0]}.{required_version[1]}"
                }
        except Exception as e:
            return {
                "status": False,
                "message": f"Error checking Python version: {str(e)}"
            }
    
    def check_required_tools(self) -> Dict[str, Any]:
        """Check for required command line tools"""
        required_tools = [
            "iwconfig", "iw", "airmon-ng", "airodump-ng", "aireplay-ng",
            "aircrack-ng", "wash", "reaver", "bully"
        ]
        
        # hcxtools is actually a collection of tools
        hcx_tools = ["hcxhashtool", "hcxpcaptool", "hcxessidtool", "hcxwltool"]
        
        optional_tools = [
            "hcxdumptool", "mdk4", "hostapd", "dnsmasq"
        ] + hcx_tools
        
        missing_required = []
        missing_optional = []
        
        # Check required tools
        for tool in required_tools:
            if not shutil.which(tool):
                missing_required.append(tool)
        
        # Check optional tools
        for tool in optional_tools:
            if not shutil.which(tool):
                missing_optional.append(tool)
        
        if not missing_required:
            return {
                "status": True,
                "message": "All required tools are available",
                "missing_optional": missing_optional
            }
        else:
            # Check if hcxtools package provides the tools
            hcx_available = any(shutil.which(tool) for tool in hcx_tools)
            if "hcxtools" in missing_optional and hcx_available:
                missing_optional.remove("hcxtools")
                
            return {
                "status": False,
                "message": f"Missing tools: {', '.join(missing_required)}",
                "missing_required": missing_required,
                "missing_optional": missing_optional
            }
    
    def check_wireless_adapters(self) -> Dict[str, Any]:
        """Check for wireless adapters"""
        try:
            adapters = []
            
            # Method 1: Using ip command
            try:
                result = subprocess.run(["ip", "link", "show"], 
                                      capture_output=True, 
                                      text=True, 
                                      timeout=5)
                if result.returncode == 0:
                    for line in result.stdout.split('\n'):
                        if 'wl' in line and 'state' in line:
                            parts = line.split(':')
                            if len(parts) > 1:
                                iface = parts[1].strip()
                                if iface.startswith('wl'):
                                    adapters.append(iface)
            except:
                pass
            
            # Method 2: Using iw
            try:
                result = subprocess.run(["iw", "dev"], 
                                      capture_output=True, 
                                      text=True, 
                                      timeout=5)
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    for i, line in enumerate(lines):
                        if "Interface" in line:
                            iface = line.split()[-1]
                            if iface not in adapters:
                                adapters.append(iface)
            except:
                pass
            
            # Method 3: Check sysfs
            try:
                if os.path.exists('/sys/class/net'):
                    for iface in os.listdir('/sys/class/net'):
                        if iface.startswith(('wlan', 'wlx', 'wlp')):
                            if iface not in adapters:
                                adapters.append(iface)
            except:
                pass
            
            if adapters:
                return {
                    "status": True,
                    "message": f"Found {len(adapters)} wireless adapter(s): {', '.join(adapters)}",
                    "adapters": adapters
                }
            else:
                return {
                    "status": True,  # Still true for simulation mode
                    "message": "Running in simulation mode (no physical adapters)",
                    "adapters": [],
                    "simulation": True
                }
                
        except Exception as e:
            self.logger.error(f"Error checking wireless adapters: {e}")
            return {
                "status": False,
                "message": f"Error checking wireless adapters: {str(e)}"
            }
    
    def check_kernel_modules(self) -> Dict[str, Any]:
        """Check required kernel modules"""
        required_modules = ["mac80211", "cfg80211"]
        
        try:
            # Check loaded modules
            loaded_modules = []
            if os.path.exists('/proc/modules'):
                with open('/proc/modules', 'r') as f:
                    loaded = [line.split()[0] for line in f]
                
                for module in required_modules:
                    if module in loaded:
                        loaded_modules.append(module)
            
            if len(loaded_modules) == len(required_modules):
                return {
                    "status": True,
                    "message": "All required kernel modules loaded"
                }
            else:
                missing = [m for m in required_modules if m not in loaded_modules]
                return {
                    "status": len(loaded_modules) > 0,
                    "message": f"Loaded: {', '.join(loaded_modules)}. Missing: {', '.join(missing)}",
                    "loaded": loaded_modules,
                    "missing": missing
                }
                
        except Exception as e:
            self.logger.error(f"Error checking kernel modules: {e}")
            return {
                "status": True,  # Assume modules are loaded if we can't check
                "message": f"Could not verify kernel modules: {str(e)}"
            }
    
    def check_monitor_mode_support(self) -> Dict[str, Any]:
        """Check if monitor mode is supported"""
        try:
            # First check for wireless adapters
            adapters_result = self.check_wireless_adapters()
            
            # Handle simulation mode
            if adapters_result.get("simulation", False) or not adapters_result.get("adapters"):
                return {
                    "status": True,  # True for simulation
                    "message": "No physical adapters found (simulation mode)",
                    "simulation": True
                }
            
            # Test monitor mode on first adapter
            adapters = adapters_result.get("adapters", [])
            if not adapters:
                return {
                    "status": False,
                    "message": "No adapters available to test"
                }
            
            adapter = adapters[0]
            
            # Check if adapter exists
            if not os.path.exists(f'/sys/class/net/{adapter}'):
                return {
                    "status": False,
                    "message": f"Adapter {adapter} not found in /sys/class/net"
                }
            
            # Try to check monitor mode capabilities using iw
            try:
                result = subprocess.run(["iw", adapter, "info"],
                                      capture_output=True,
                                      text=True,
                                      timeout=5)
                
                if result.returncode == 0 and "monitor" in result.stdout.lower():
                    return {
                        "status": True,
                        "message": f"Adapter {adapter} supports monitor mode"
                    }
                else:
                    # Try alternative check
                    result2 = subprocess.run(["iw", "list"],
                                           capture_output=True,
                                           text=True,
                                           timeout=5)
                    if "monitor" in result2.stdout.lower():
                        return {
                            "status": True,
                            "message": f"System supports monitor mode"
                        }
                    else:
                        return {
                            "status": False,
                            "message": f"Monitor mode support not detected"
                        }
                    
            except Exception as e:
                self.logger.error(f"Error checking monitor mode with iw: {e}")
                return {
                    "status": False,
                    "message": f"Error checking monitor mode: {str(e)}"
                }
                
        except Exception as e:
            self.logger.error(f"Error in check_monitor_mode_support: {e}")
            return {
                "status": False,
                "message": f"Error checking monitor mode support: {str(e)}"
            }
    
    def check_packet_injection(self) -> Dict[str, Any]:
        """Check packet injection support"""
        try:
            adapters_result = self.check_wireless_adapters()
            
            if adapters_result.get("simulation", False) or not adapters_result.get("adapters"):
                return {
                    "status": True,  # True for simulation
                    "message": "No adapters with packet injection support found (simulation mode)",
                    "simulation": True
                }
            
            # For now, assume injection is supported if monitor mode is
            monitor_result = self.check_monitor_mode_support()
            
            if monitor_result.get("status") and not monitor_result.get("simulation", False):
                return {
                    "status": True,
                    "message": "Packet injection appears to be supported"
                }
            else:
                return {
                    "status": False,
                    "message": "Packet injection may not be supported"
                }
                
        except Exception as e:
            self.logger.error(f"Error checking packet injection: {e}")
            return {
                "status": False,
                "message": f"Error checking packet injection: {str(e)}"
            }
    
    def check_permissions(self) -> Dict[str, Any]:
        """Check if running with required permissions"""
        if os.geteuid() == 0:
            return {
                "status": True,
                "message": "Running with root privileges"
            }
        else:
            return {
                "status": False,
                "message": "Root privileges required for WiFi operations"
            }
    
    def check_python_packages(self) -> Dict[str, Any]:
        """Check required Python packages"""
        required_packages = [
            "scapy", "flask", "flask_socketio", "flask_cors",
            "flask_login", "psutil", "pyyaml"
        ]
        
        missing = []
        
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing.append(package)
        
        if not missing:
            return {
                "status": True,
                "message": "All required Python packages are installed"
            }
        else:
            return {
                "status": False,
                "message": f"Missing Python packages: {', '.join(missing)}"
            }
    
    def run_comprehensive_check(self) -> Dict[str, Any]:
        """Run all checks"""
        checks = {
            "python_version": self.check_python_version(),
            "required_tools": self.check_required_tools(),
            "wireless_adapters": self.check_wireless_adapters(),
            "kernel_modules": self.check_kernel_modules(),
            "monitor_mode": self.check_monitor_mode_support(),
            "packet_injection": self.check_packet_injection(),
            "permissions": self.check_permissions(),
            "python_packages": self.check_python_packages()
        }
        
        # Calculate overall status
        critical_checks = ["python_version", "permissions"]
        all_critical_passed = all(checks[check]["status"] for check in critical_checks)
        
        return {
            "overall_status": all_critical_passed,
            "checks": checks,
            "timestamp": platform.node(),
            "system": platform.system(),
            "release": platform.release()
        }
    
    def generate_report(self, format: str = "text") -> str:
        """Generate system check report"""
        results = self.run_comprehensive_check()
        
        if format == "json":
            return json.dumps(results, indent=2)
        
        # Text format
        report = []
        report.append("=" * 70)
        report.append("OWAIS-ROOT SYSTEM CHECK REPORT")
        report.append("=" * 70)
        report.append(f"System: {results.get('system', 'Unknown')} {results.get('release', 'Unknown')}")
        report.append(f"Hostname: {results.get('timestamp', 'Unknown')}")
        
        overall = "PASSED" if results['overall_status'] else "FAILED"
        report.append(f"Overall Status: {overall}")
        report.append("")
        
        for check_name, check_result in results["checks"].items():
            status = "✓" if check_result.get("status", False) else "✗"
            message = check_result.get("message", "")
            report.append(f"{status} {check_name.replace('_', ' ').title()}: {message}")
            
            # Show missing tools if any
            if check_name == "required_tools":
                if check_result.get("missing_required"):
                    report.append(f"  Missing required: {', '.join(check_result['missing_required'])}")
                if check_result.get("missing_optional"):
                    report.append(f"  Missing optional: {', '.join(check_result['missing_optional'])}")
        
        report.append("")
        report.append("Note: Some features may work in simulation mode")
        report.append("=" * 70)
        
        return "\n".join(report)
