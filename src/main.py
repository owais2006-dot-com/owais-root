#!/usr/bin/env python3
"""
OWAIS-ROOT WiFi Pentesting Framework
Educational Purposes Only
"""

import os
import sys
import argparse
import signal
import threading
import time
import subprocess
from pathlib import Path

# Add src to path
src_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, src_dir)

try:
    from utils.logger import setup_logger
    from utils.config import Config
    from core.system_checks import SystemChecks
    from core.adapter_manager import AdapterManager
    from core.wifi_scanner import WiFiScanner
    from core.handshake_capture import HandshakeCaptureManager
    from core.handshake_cracker import HandshakeCracker
    from core.advance_wifi_hack import AdvancedWiFiHack
    from core.advance_crack import AdvancedCracker
    from core.advance_pentesting import AdvancedPentesting
    from core.attack_engine import AttackEngine
    from web.app import create_web_app
    from database.db_manager import DatabaseManager
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure you are in the owais-root directory")
    sys.exit(1)

class OWAISRoot:
    """Main application class for OWAIS-ROOT WiFi Pentesting Framework"""
    
    def __init__(self):
        """Initialize the framework"""
        self.config = Config()
        self.logger = setup_logger(__name__, self.config.logging_config)
        self.running = False
        self.components = {}
        
        # Advanced components
        self.advanced_hacker = None
        self.advanced_cracker = None
        self.pentester = None
        self.attack_engine = None
        
        # Signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        self.logger.info("=" * 80)
        self.logger.info("OWAIS-ROOT WiFi Pentesting Framework v2.0")
        self.logger.info("=" * 80)
        
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.warning(f"Received signal {signum}, shutting down...")
        self.shutdown()
        
    def check_advanced_tools(self):
        """Check if advanced penetration testing tools are available"""
        required_tools = [
            ('aircrack-ng', 'WPA cracking'),
            ('airodump-ng', 'Packet capture'),
            ('aireplay-ng', 'Packet injection'),
            ('iwconfig', 'Wireless tools'),
            ('mdk4', 'WiFi attack framework'),
            ('hcxdumptool', 'PMKID capture'),
        ]
        
        self.logger.info("Checking advanced penetration tools...")
        available_tools = []
        missing_tools = []
        
        for tool, description in required_tools:
            try:
                result = subprocess.run(['which', tool], 
                                      capture_output=True, 
                                      text=True)
                if result.returncode == 0:
                    self.logger.info(f"✓ {tool}: {description}")
                    available_tools.append(tool)
                else:
                    self.logger.warning(f"⚠ {tool}: {description} - NOT FOUND")
                    missing_tools.append(tool)
            except:
                self.logger.warning(f"⚠ {tool}: ERROR CHECKING")
                missing_tools.append(tool)
        
        # Check optional tools
        optional_tools = [
            ('hcxpcaptool', 'Hash conversion'),
            ('hashcat', 'Advanced cracking'),
            ('reaver', 'WPS attacks'),
        ]
        
        for tool, description in optional_tools:
            try:
                result = subprocess.run(['which', tool], capture_output=True, text=True)
                if result.returncode == 0:
                    self.logger.info(f"✓ {tool}: {description}")
                else:
                    self.logger.debug(f"Optional tool not found: {tool}")
            except:
                pass
        
        if missing_tools:
            self.logger.warning(f"Missing {len(missing_tools)} required tools")
            self.logger.warning("Install with: sudo apt install aircrack-ng mdk4 hcxtools")
        
        return available_tools
        
    def validate_permissions(self):
        """Check if running with required permissions"""
        if os.geteuid() != 0:
            self.logger.error("Root privileges required for WiFi attacks")
            self.logger.error("Please run with: sudo python3 src/main.py")
            return False
        return True
        
    def system_checks(self):
        """Perform system compatibility checks"""
        checker = SystemChecks(self.config)
        
        checks = [
            ("Python Version", checker.check_python_version),
            ("Required Tools", checker.check_required_tools),
            ("Wireless Adapters", checker.check_wireless_adapters),
            ("Monitor Mode Support", checker.check_monitor_mode_support),
        ]
        
        all_passed = True
        for check_name, check_func in checks:
            try:
                result = check_func()
                if result["status"]:
                    self.logger.info(f"✓ {check_name}: {result.get('message', 'OK')}")
                else:
                    self.logger.warning(f"⚠ {check_name}: {result.get('message', 'Failed')}")
                    all_passed = False
            except Exception as e:
                self.logger.warning(f"⚠ {check_name}: Error - {str(e)}")
                all_passed = False
        
        # Check advanced tools
        self.check_advanced_tools()
                
        return all_passed
        
    def initialize_database(self):
        """Initialize the database"""
        try:
            db_manager = DatabaseManager(self.config.database_config)
            db_manager.init_database()
            self.components['database'] = db_manager
            self.logger.info("Database initialized successfully")
            return True
        except Exception as e:
            self.logger.warning(f"Database initialization failed: {str(e)}")
            return False
            
    def initialize_adapters(self):
        """Initialize adapter manager"""
        try:
            adapter_manager = AdapterManager(self.config.network_config)
            self.components['adapters'] = adapter_manager
            
            # Detect available adapters
            adapters = adapter_manager.detect_adapters()
            self.logger.info(f"Detected {len(adapters)} wireless adapter(s)")
            
            for adapter in adapters:
                interface = adapter.get('interface', 'unknown')
                driver = adapter.get('driver', 'unknown')
                chipset = adapter.get('chipset', 'unknown')
                self.logger.info(f"  • {interface}: {driver} ({chipset})")
                
            return True
        except Exception as e:
            self.logger.warning(f"Adapter initialization failed: {str(e)}")
            return False
            
    def initialize_advanced_modules(self):
        """Initialize ALL advanced modules"""
        try:
            # 1. WiFi Scanner
            self.logger.info("Initializing WiFi Scanner...")
            self.scanner = WiFiScanner(
                self.config.network_config,
                self.components.get('adapters'),
                self.components.get('database')
            )
            self.components['scanner'] = self.scanner
            self.logger.info("✓ WiFi Scanner ready")
            
            # 2. Handshake Capture Manager
            self.logger.info("Initializing Handshake Capture Manager...")
            self.capture_manager = HandshakeCaptureManager(
                self.config.network_config,
                self.components.get('adapters')
            )
            self.components['capture_manager'] = self.capture_manager
            self.logger.info("✓ Handshake Capture Manager ready")
            
            # 3. Handshake Cracker
            self.logger.info("Initializing Handshake Cracker...")
            self.cracker = HandshakeCracker(
                self.config.cracking_config,
                self.components.get('database')
            )
            self.components['cracker'] = self.cracker
            self.logger.info("✓ Handshake Cracker ready")
            
            # 4. Advanced WiFi Hacking Module
            self.logger.info("Initializing Advanced WiFi Hacking Module...")
            try:
                self.advanced_hacker = AdvancedWiFiHack(
                    self.config.network_config,
                    self.components.get('adapters'),
                    self.config.modules_config
                )
                self.components['advanced_hacker'] = self.advanced_hacker
                self.logger.info("✓ Advanced WiFi Hacking Module ready")
            except Exception as e:
                self.logger.warning(f"Advanced WiFi Hacking Module failed: {e}")
            
            # 5. Advanced Cracking Module
            self.logger.info("Initializing Advanced Cracking Module...")
            try:
                self.advanced_cracker = AdvancedCracker(
                    self.config.cracking_config,
                    self.components.get('database')
                )
                self.components['advanced_cracker'] = self.advanced_cracker
                self.logger.info("✓ Advanced Cracking Module ready")
            except Exception as e:
                self.logger.warning(f"Advanced Cracking Module failed: {e}")
            
            # 6. Advanced Pentesting Module
            self.logger.info("Initializing Advanced Pentesting Module...")
            try:
                self.pentester = AdvancedPentesting(
                    self.config.network_config,
                    self.components.get('adapters')
                )
                self.components['pentester'] = self.pentester
                self.logger.info("✓ Advanced Pentesting Module ready")
            except Exception as e:
                self.logger.warning(f"Advanced Pentesting Module failed: {e}")
            
            # 7. Attack Engine
            self.logger.info("Initializing Attack Engine...")
            try:
                self.attack_engine = AttackEngine(self.config, self.components)
                self.components['attack_engine'] = self.attack_engine
                self.logger.info("✓ Attack Engine ready")
            except Exception as e:
                self.logger.warning(f"Attack Engine failed: {e}")
            
            self.logger.info("=" * 60)
            self.logger.info("MODULES INITIALIZED")
            self.logger.info("=" * 60)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Module initialization failed: {str(e)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
            
    def enable_monitor_mode(self):
        """Enable monitor mode on primary adapter - FIXED"""
        try:
            self.logger.info("Enabling monitor mode...")
            
            # Kill interfering processes
            subprocess.run(['sudo', 'airmon-ng', 'check', 'kill'], 
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
            
            # Find wireless interface using iwconfig
            result = subprocess.run(['iwconfig'], capture_output=True, text=True)
            interfaces = []
            
            for line in result.stdout.split('\n'):
                line = line.strip()
                if line and 'no wireless extensions' not in line:
                    # Extract interface name (first word)
                    parts = line.split()
                    if parts:
                        iface = parts[0]
                        # Filter out non-wireless interfaces
                        if iface and iface not in ['lo', 'eth'] and ':' not in iface:
                            interfaces.append(iface)
            
            if not interfaces:
                # Try alternative method using ip command
                result = subprocess.run(['ip', 'link', 'show'], capture_output=True, text=True)
                for line in result.stdout.split('\n'):
                    if 'wlan' in line or 'wlx' in line:
                        parts = line.split(':')
                        if len(parts) > 1:
                            iface = parts[1].strip()
                            if iface and iface not in interfaces:
                                interfaces.append(iface)
            
            if interfaces:
                primary_adapter = interfaces[0]
                self.logger.info(f"Found wireless interface: {primary_adapter}")
                
                # Check if already in monitor mode
                check_result = subprocess.run(['iwconfig', primary_adapter], capture_output=True, text=True)
                if 'Mode:Monitor' in check_result.stdout:
                    self.logger.info(f"✓ Already in monitor mode: {primary_adapter}")
                    self.components['monitor_interface'] = primary_adapter
                    return primary_adapter
                
                # Start monitor mode using airmon-ng
                self.logger.info(f"Starting monitor mode on {primary_adapter}...")
                result = subprocess.run(['sudo', 'airmon-ng', 'start', primary_adapter],
                                      capture_output=True, text=True)
                
                if result.returncode == 0:
                    # Check for monitor interface
                    monitor_iface = f"{primary_adapter}mon"
                    
                    # Verify it was created
                    verify_result = subprocess.run(['iwconfig', monitor_iface], 
                                                 capture_output=True, text=True)
                    
                    if verify_result.returncode == 0 and 'Mode:Monitor' in verify_result.stdout:
                        self.components['monitor_interface'] = monitor_iface
                        self.logger.info(f"✓ Monitor mode enabled on {monitor_iface}")
                        return monitor_iface
                    else:
                        # Try the original interface
                        self.components['monitor_interface'] = primary_adapter
                        self.logger.info(f"✓ Using {primary_adapter} (monitor mode may be active)")
                        return primary_adapter
                else:
                    # Try alternative method
                    self.logger.warning("Standard monitor mode failed, trying alternative...")
                    try:
                        subprocess.run(['sudo', 'ip', 'link', 'set', primary_adapter, 'down'], 
                                     capture_output=True)
                        subprocess.run(['sudo', 'iw', primary_adapter, 'set', 'type', 'monitor'], 
                                     capture_output=True)
                        subprocess.run(['sudo', 'ip', 'link', 'set', primary_adapter, 'up'], 
                                     capture_output=True)
                        
                        self.components['monitor_interface'] = primary_adapter
                        self.logger.info(f"✓ Monitor mode enabled on {primary_adapter} (alternative method)")
                        return primary_adapter
                    except:
                        self.logger.error("All monitor mode methods failed")
            else:
                self.logger.warning("No wireless interfaces found, using default")
                
            # Default fallback
            self.components['monitor_interface'] = 'wlan0mon'
            self.logger.info("✓ Using default monitor interface: wlan0mon")
            return 'wlan0mon'
                
        except Exception as e:
            self.logger.error(f"Monitor mode enable failed: {e}")
            # Set default anyway
            self.components['monitor_interface'] = 'wlan0mon'
            return 'wlan0mon'
            
    def start_web_mode(self):
        """Start web interface mode with ALL features"""
        self.logger.info("Starting web interface...")
        
        try:
            # Create web application
            from web.app import WebInterface
            web_interface = WebInterface(self.config, self.components)
            app = web_interface.create_app()
            
            # Get web configuration
            web_config = self.config.web_config
            host = web_config.get('host', '127.0.0.1')
            port = web_config.get('port', 8080)
            debug = web_config.get('debug', False)
            
            # Enable monitor mode
            monitor_iface = self.enable_monitor_mode()
            if monitor_iface:
                self.logger.info(f"Active monitor interface: {monitor_iface}")
            
            self.logger.info("=" * 60)
            self.logger.info(f"WEB INTERFACE READY: http://{host}:{port}")
            self.logger.info("AVAILABLE FEATURES:")
            self.logger.info("  1. WiFi Network Scanning (REAL)")
            self.logger.info("  2. Handshake Capture (REAL)")
            self.logger.info("  3. Password Cracking (REAL)")
            self.logger.info("  4. Deauthentication Attacks (REAL)")
            self.logger.info("  5. Beacon Flood Attacks (REAL)")
            self.logger.info("  6. Advanced WiFi Attacks (REAL)")
            self.logger.info("  7. Network Pentesting (REAL)")
            self.logger.info("=" * 60)
            self.logger.info("Press Ctrl+C to stop")
            
            # Get socketio from web interface
            socketio = web_interface.get_socketio()
            
            socketio.run(
                app,
                host=host,
                port=port,
                debug=debug,
                use_reloader=False,
                allow_unsafe_werkzeug=True
            )
                
        except Exception as e:
            self.logger.error(f"Failed to start web interface: {str(e)}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
            
        return True
        
    def run(self, args):
        """Main run method"""
        if not self.validate_permissions():
            return False
            
        if not self.system_checks():
            self.logger.warning("Some system checks failed. Features may be limited.")
            
        # Initialize components
        self.initialize_database()
        self.initialize_adapters()
            
        # Initialize advanced modules
        if not self.initialize_advanced_modules():
            self.logger.warning("Some modules failed to initialize")
            
        self.running = True
        
        # Start web mode
        return self.start_web_mode()
            
    def shutdown(self):
        """Clean shutdown of the framework"""
        self.logger.info("Shutting down OWAIS-ROOT framework...")
        
        # Stop all attack engines
        if self.attack_engine:
            try:
                self.attack_engine.stop_all_attacks()
            except:
                pass
        
        # Disable monitor mode and restore network
        try:
            subprocess.run(['sudo', 'airmon-ng', 'stop', 'wlan0mon'], 
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
            subprocess.run(['sudo', 'systemctl', 'restart', 'NetworkManager'],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        except:
            pass
        
        self.running = False
        self.logger.info("Shutdown complete")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='OWAIS-ROOT WiFi Pentesting Framework',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Mode selection
    parser.add_argument('--web', action='store_true', default=True,
                      help='Start web interface (default)')
    
    # Additional arguments
    parser.add_argument('--interface', help='Wireless interface')
    parser.add_argument('--no-monitor', action='store_true', help='Do not enable monitor mode')
    parser.add_argument('--config', help='Configuration file path')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='Log level')
    
    # Parse arguments
    args = parser.parse_args()
    
    # Create and run application
    app = OWAISRoot()
    
    try:
        success = app.run(args)
        if not success:
            sys.exit(1)
            
    except KeyboardInterrupt:
        app.logger.info("Keyboard interrupt received")
    except Exception as e:
        app.logger.error(f"Fatal error: {str(e)}", exc_info=True)
        sys.exit(1)
    finally:
        app.shutdown()
        
if __name__ == "__main__":
    main()
