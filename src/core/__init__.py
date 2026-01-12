"""
OWAIS-ROOT Core Module
Educational WiFi Pentesting Framework
"""

__version__ = "1.0.0"
__author__ = "OWAIS-ROOT Security Team"
__license__ = "MIT - Educational Use Only"

from .wifi_scanner import WiFiScanner
from .monitor_mode import MonitorModeManager
from .handshake_capture import HandshakeCaptureManager
from .handshake_cracker import HandshakeCracker
from .packet_analyzer import PacketAnalyzer
from .adapter_manager import AdapterManager
from .system_checks import SystemChecks
from .advance_wifi_hack import AdvancedWiFiHack
from .advance_crack import AdvancedCracker
from .advance_pentesting import AdvancedPentesting

__all__ = [
    'WiFiScanner',
    'MonitorModeManager',
    'HandshakeCaptureManager',
    'HandshakeCracker',
    'PacketAnalyzer',
    'AdapterManager',
    'SystemChecks',
    'AdvancedWiFiHack',
    'AdvancedCracker',
    'AdvancedPentesting',
]

# Educational warning
print("\n" + "=" * 70)
print("OWAIS-ROOT WiFi Pentesting Framework - EDUCATIONAL USE ONLY")
print("=" * 70)
print("WARNING: This tool is for educational and authorized testing only.")
print("Unauthorized network access is illegal in most jurisdictions.")
print("=" * 70 + "\n")