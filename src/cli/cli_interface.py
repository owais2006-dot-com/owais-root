# cli/cli_interface.py
"""
Command Line Interface for OWAIS-ROOT Framework
"""
import os
import sys
import cmd
import shlex
import json
from typing import Dict, List, Any, Optional
from tabulate import tabulate
from datetime import datetime

from utils.logger import get_logger
from utils.config import Config
from core.wifi_scanner import WiFiScanner
from core.monitor_mode import MonitorModeManager
from core.handshake_capture import HandshakeCaptureManager
from core.handshake_cracker import HandshakeCracker
from core.advance_wifi_hack import AdvancedWiFiHack
from core.adapter_manager import AdapterManager

class CLIInterface(cmd.Cmd):
    """Interactive command line interface for OWAIS-ROOT"""
    
    intro = """
    ╔═══════════════════════════════════════════════════════════════╗
    ║           OWAIS-ROOT WiFi Pentesting Framework               ║
    ║                Educational Purposes Only                     ║
    ║             Type 'help' or '?' for commands                  ║
    ╚═══════════════════════════════════════════════════════════════╝
    
    """
    prompt = 'owais-root> '
    
    def __init__(self, config: Config, components: Dict[str, Any]):
        """Initialize CLI interface"""
        super().__init__()
        self.config = config
        self.components = components
        self.logger = get_logger(__name__)
        
        # Initialize managers
        self.adapter_manager = components.get('adapter_manager') or AdapterManager(config.network_config)
        self.wifi_scanner = None
        self.monitor_manager = None
        self.capture_manager = None
        self.cracker = None
        self.advanced_hacker = None
        
        self.logger.info("CLI interface initialized")
        
    def do_scan(self, arg):
        """
        Scan for WiFi networks
        
        Usage: scan [options]
        Options:
          -a, --adapter ADAPTER    Wireless adapter (default: wlan0)
          -d, --duration SECONDS   Scan duration (default: 10)
          -c, --channels CHANNELS  Comma-separated channels
          -p, --passive            Passive scan only
          -o, --output FILE        Output file
          -f, --format FORMAT      Output format (json, csv, table)
        """
        args = self._parse_args(arg)
        
        adapter = args.get('adapter', args.get('a')) or self.config.network_config.get('default_adapter', 'wlan0')
        duration = int(args.get('duration', args.get('d', 10)))
        channels = args.get('channels', args.get('c'))
        passive = 'passive' in args or 'p' in args
        output_file = args.get('output', args.get('o'))
        output_format = args.get('format', args.get('f', 'table'))
        
        if channels:
            channels = [int(c.strip()) for c in channels.split(',')]
            
        # Initialize scanner
        if not self.wifi_scanner:
            self.wifi_scanner = WiFiScanner(
                self.config.network_config,
                self.adapter_manager,
                self.components.get('database')
            )
            
        print(f"[*] Starting scan on {adapter} for {duration} seconds...")
        
        networks = self.wifi_scanner.scan_networks(
            adapter=adapter,
            duration=duration,
            channels=channels,
            passive=passive
        )
        
        print(f"[+] Scan completed. Found {len(networks)} network(s)")
        
        if networks:
            if output_file:
                success = self.wifi_scanner.export_networks(
                    networks,
                    format=output_format,
                    filename=output_file
                )
                if success:
                    print(f"[+] Results saved to {output_file}")
            else:
                self.wifi_scanner.display_networks(networks, detailed=False)
                
    def do_monitor(self, arg):
        """
        Monitor mode operations
        
        Usage: monitor <command> [options]
        Commands:
          start    - Enable monitor mode
          stop     - Disable monitor mode
          status   - Check monitor mode status
          
        Options:
          -a, --adapter ADAPTER    Wireless adapter
          -i, --interface NAME     Monitor interface name
        """
        args = self._parse_args(arg)
        
        if not args:
            print("[!] Command required: start, stop, or status")
            return
            
        command = list(args.keys())[0]
        
        if command not in ['start', 'stop', 'status']:
            print("[!] Invalid command. Use: start, stop, or status")
            return
            
        adapter = args.get('adapter', args.get('a')) or self.config.network_config.get('default_adapter', 'wlan0')
        monitor_interface = args.get('interface', args.get('i'))
        
        # Initialize monitor manager
        if not self.monitor_manager:
            self.monitor_manager = MonitorModeManager(
                self.config.network_config,
                self.adapter_manager
            )
            
        if command == 'start':
            print(f"[*] Enabling monitor mode on {adapter}...")
            success, iface = self.monitor_manager.enable_monitor_mode(adapter, monitor_interface)
            if success:
                print(f"[+] Monitor mode enabled on {iface}")
            else:
                print("[!] Failed to enable monitor mode")
                
        elif command == 'stop':
            print(f"[*] Disabling monitor mode on {adapter}...")
            success = self.monitor_manager.disable_monitor_mode(adapter)
            if success:
                print("[+] Monitor mode disabled")
            else:
                print("[!] Failed to disable monitor mode")
                
        elif command == 'status':
            is_monitor = self.monitor_manager.is_monitor_mode(adapter)
            status = "enabled" if is_monitor else "disabled"
            print(f"[*] Monitor mode on {adapter}: {status}")
            
    def do_capture(self, arg):
        """
        Capture handshake
        
        Usage: capture [options]
        Options:
          -a, --adapter ADAPTER    Wireless adapter
          -b, --bssid BSSID        Target BSSID (required)
          -c, --channel CHANNEL    Target channel (required)
          -o, --output FILE        Output file
          -d, --deauth COUNT       Deauth packets (default: 10)
          -t, --timeout SECONDS    Capture timeout (default: 120)
          -m, --method METHOD      Capture method (airodump, scapy, auto)
        """
        args = self._parse_args(arg)
        
        adapter = args.get('adapter', args.get('a')) or self.config.network_config.get('default_adapter', 'wlan0')
        bssid = args.get('bssid', args.get('b'))
        channel = args.get('channel', args.get('c'))
        output_file = args.get('output', args.get('o'))
        deauth_packets = int(args.get('deauth', args.get('d', 10)))
        timeout = int(args.get('timeout', args.get('t', 120)))
        method = args.get('method', args.get('m', 'auto'))
        
        if not bssid:
            print("[!] BSSID is required (-b or --bssid)")
            return
            
        if not channel:
            print("[!] Channel is required (-c or --channel)")
            return
            
        # Initialize capture manager
        if not self.capture_manager:
            self.capture_manager = HandshakeCaptureManager(
                self.config.network_config,
                self.adapter_manager
            )
            
        print(f"[*] Capturing handshake for {bssid} on channel {channel}...")
        print("[*] This may take a few minutes...")
        
        success, capture_file = self.capture_manager.capture_handshake(
            adapter=adapter,
            bssid=bssid,
            channel=int(channel),
            output_file=output_file,
            deauth_packets=deauth_packets,
            timeout=timeout,
            method=method
        )
        
        if success:
            print(f"[+] Handshake captured: {capture_file}")
            
            # Verify handshake
            if self.capture_manager.verify_handshake(capture_file, bssid):
                print("[+] Handshake verified (contains valid 4-way handshake)")
            else:
                print("[!] Handshake may not contain valid 4-way handshake")
        else:
            print("[!] Failed to capture handshake")
            
    def do_crack(self, arg):
        """
        Crack handshake
        
        Usage: crack [options]
        Options:
          -f, --file FILE          Handshake file (required)
          -w, --wordlist FILE      Wordlist file (required)
          -b, --bssid BSSID        Target BSSID
          -e, --essid ESSID        Target ESSID
          -m, --mode MODE          Attack mode (dictionary, brute)
          -o, --output FILE        Output file
          -t, --timeout SECONDS    Timeout (default: 3600)
        """
        args = self._parse_args(arg)
        
        handshake_file = args.get('file', args.get('f'))
        wordlist = args.get('wordlist', args.get('w'))
        bssid = args.get('bssid', args.get('b'))
        essid = args.get('essid', args.get('e'))
        attack_mode = args.get('mode', args.get('m', 'dictionary'))
        output_file = args.get('output', args.get('o'))
        timeout = int(args.get('timeout', args.get('t', 3600)))
        
        if not handshake_file:
            print("[!] Handshake file is required (-f or --file)")
            return
            
        if not wordlist:
            print("[!] Wordlist is required (-w or --wordlist)")
            return
            
        # Initialize cracker
        if not self.cracker:
            self.cracker = HandshakeCracker(
                self.config.cracking_config,
                self.components.get('database')
            )
            
        print(f"[*] Cracking handshake: {handshake_file}")
        print(f"[*] Using wordlist: {wordlist}")
        print("[*] This may take a while...")
        
        result = self.cracker.crack_handshake(
            handshake_file=handshake_file,
            wordlist=wordlist,
            bssid=bssid,
            essid=essid,
            attack_mode=attack_mode,
            output_file=output_file,
            max_time=timeout
        )
        
        if result['success']:
            if result['password']:
                print(f"[+] Password found: {result['password']}")
                print(f"[+] Time taken: {result['time_taken']:.2f} seconds")
                print(f"[+] Attempts: {result['attempts']}")
            else:
                print("[!] Password not found in wordlist")
        else:
            print(f"[!] Cracking failed: {result.get('error', 'Unknown error')}")
            
    def do_attack(self, arg):
        """
        Advanced attacks
        
        Usage: attack <type> [options]
        
        Attack types:
          pmkid       - PMKID attack
          evil_twin   - Evil Twin attack
          wps         - WPS attack
          krack       - KRACK attack simulation
          deauth      - Deauthentication attack
          beacon      - Beacon flood attack
          
        Type 'attack <type> --help' for specific options
        """
        args = self._parse_args(arg)
        
        if not args:
            print("[!] Attack type required")
            print("Available types: pmkid, evil_twin, wps, krack, deauth, beacon")
            return
            
        attack_type = list(args.keys())[0]
        
        if attack_type == 'pmkid':
            self._attack_pmkid(args[attack_type])
        elif attack_type == 'evil_twin':
            self._attack_evil_twin(args[attack_type])
        elif attack_type == 'wps':
            self._attack_wps(args[attack_type])
        elif attack_type == 'krack':
            self._attack_krack(args[attack_type])
        elif attack_type == 'deauth':
            self._attack_deauth(args[attack_type])
        elif attack_type == 'beacon':
            self._attack_beacon(args[attack_type])
        else:
            print(f"[!] Unknown attack type: {attack_type}")
            
    def _attack_pmkid(self, args):
        """PMKID attack"""
        adapter = args.get('adapter', args.get('a')) or self.config.network_config.get('default_adapter', 'wlan0')
        bssid = args.get('bssid', args.get('b'))
        channel = args.get('channel', args.get('c'))
        output_file = args.get('output', args.get('o'))
        timeout = int(args.get('timeout', args.get('t', 300)))
        
        if not bssid:
            print("[!] BSSID is required (-b or --bssid)")
            return
            
        if not channel:
            print("[!] Channel is required (-c or --channel)")
            return
            
        # Initialize advanced hacker
        if not self.advanced_hacker:
            self.advanced_hacker = AdvancedWiFiHack(
                self.config.network_config,
                self.adapter_manager,
                self.config.modules_config
            )
            
        print(f"[*] Starting PMKID attack on {bssid}...")
        
        result = self.advanced_hacker.pmkid_attack(
            adapter=adapter,
            bssid=bssid,
            channel=int(channel),
            output_file=output_file,
            timeout=timeout
        )
        
        self._display_attack_result(result)
        
    def _attack_evil_twin(self, args):
        """Evil Twin attack"""
        adapter = args.get('adapter', args.get('a')) or self.config.network_config.get('default_adapter', 'wlan0')
        ssid = args.get('ssid', args.get('s'))
        channel = args.get('channel', args.get('c'))
        portal_file = args.get('portal', args.get('p'))
        interface = args.get('interface', args.get('i', 'eth0'))
        
        if not ssid:
            print("[!] SSID is required (-s or --ssid)")
            return
            
        # Initialize advanced hacker
        if not self.advanced_hacker:
            self.advanced_hacker = AdvancedWiFiHack(
                self.config.network_config,
                self.adapter_manager,
                self.config.modules_config
            )
            
        print(f"[*] Starting Evil Twin attack for SSID: {ssid}...")
        
        result = self.advanced_hacker.evil_twin_attack(
            adapter=adapter,
            target_ssid=ssid,
            target_channel=channel,
            portal_file=portal_file,
            interface=interface
        )
        
        self._display_attack_result(result)
        
    def _display_attack_result(self, result):
        """Display attack result"""
        if result.get('success'):
            print(f"[+] Attack completed: {result.get('message', 'Success')}")
            if 'password' in result and result['password']:
                print(f"[+] Password: {result['password']}")
            if 'pin' in result and result['pin']:
                print(f"[+] WPS PIN: {result['pin']}")
        else:
            print(f"[!] Attack failed: {result.get('message', 'Unknown error')}")
            if 'error' in result:
                print(f"[!] Error: {result['error']}")
                
    def do_adapters(self, arg):
        """
        List wireless adapters
        
        Usage: adapters [options]
        Options:
          -d, --detailed    Show detailed information
          -j, --json        Output in JSON format
        """
        args = self._parse_args(arg)
        
        detailed = 'detailed' in args or 'd' in args
        json_output = 'json' in args or 'j' in args
        
        adapters = self.adapter_manager.detect_adapters()
        
        if json_output:
            print(json.dumps(adapters, indent=2, default=str))
        else:
            if not adapters:
                print("[!] No wireless adapters found")
                return
                
            print(f"[*] Found {len(adapters)} wireless adapter(s)")
            print()
            
            for i, adapter in enumerate(adapters, 1):
                print(f"Adapter {i}: {adapter['interface']}")
                print(f"  Driver: {adapter['driver']}")
                print(f"  Chipset: {adapter['chipset']}")
                print(f"  MAC: {adapter['mac_address']}")
                print(f"  Mode: {adapter['mode']}")
                print(f"  State: {adapter['state']}")
                
                if detailed:
                    print(f"  Monitor capable: {adapter['monitor_capable']}")
                    print(f"  Injection capable: {adapter['injection_capable']}")
                    print(f"  Bands: {', '.join(adapter['bands'])}")
                    print(f"  Capabilities: {', '.join(adapter['capabilities'])}")
                    
                print()
                
    def do_system(self, arg):
        """
        System information and operations
        
        Usage: system <command> [options]
        Commands:
          info      - Show system information
          status    - Show system status
          logs      - View logs
          cleanup   - Cleanup old data
          
        Type 'system <command> --help' for specific options
        """
        args = self._parse_args(arg)
        
        if not args:
            print("[!] Command required: info, status, logs, or cleanup")
            return
            
        command = list(args.keys())[0]
        
        if command == 'info':
            self._system_info()
        elif command == 'status':
            self._system_status()
        elif command == 'logs':
            self._system_logs(args[command])
        elif command == 'cleanup':
            self._system_cleanup(args[command])
        else:
            print(f"[!] Unknown command: {command}")
            
    def _system_info(self):
        """Display system information"""
        import platform
        import psutil
        
        print("[*] System Information")
        print("=" * 50)
        
        # OS information
        print(f"OS: {platform.system()} {platform.release()}")
        print(f"Version: {platform.version()}")
        print(f"Architecture: {platform.machine()}")
        print(f"Processor: {platform.processor()}")
        
        # Python information
        print(f"Python: {platform.python_version()}")
        
        # Memory information
        memory = psutil.virtual_memory()
        print(f"Memory: {memory.total / (1024**3):.2f} GB total, "
              f"{memory.available / (1024**3):.2f} GB available")
        
        # Disk information
        disk = psutil.disk_usage('.')
        print(f"Disk: {disk.total / (1024**3):.2f} GB total, "
              f"{disk.free / (1024**3):.2f} GB free")
        
        # CPU information
        print(f"CPU Cores: {psutil.cpu_count()} physical, "
              f"{psutil.cpu_count(logical=True)} logical")
              
    def do_exit(self, arg):
        """
        Exit the CLI
        
        Usage: exit
        """
        print("[*] Exiting OWAIS-ROOT CLI...")
        return True
        
    def do_quit(self, arg):
        """Exit the CLI (alias for exit)"""
        return self.do_exit(arg)
        
    def do_EOF(self, arg):
        """Handle Ctrl+D"""
        print()
        return self.do_exit(arg)
        
    def _parse_args(self, arg_string: str) -> Dict[str, Any]:
        """
        Parse command line arguments
        
        Args:
            arg_string: Argument string
            
        Returns:
            Dictionary of arguments
        """
        if not arg_string:
            return {}
            
        args = {}
        parts = shlex.split(arg_string)
        i = 0
        
        while i < len(parts):
            part = parts[i]
            
            if part.startswith('--'):
                key = part[2:]
                if i + 1 < len(parts) and not parts[i + 1].startswith('-'):
                    args[key] = parts[i + 1]
                    i += 2
                else:
                    args[key] = True
                    i += 1
            elif part.startswith('-'):
                key = part[1:]
                if i + 1 < len(parts) and not parts[i + 1].startswith('-'):
                    args[key] = parts[i + 1]
                    i += 2
                else:
                    args[key] = True
                    i += 1
            else:
                # Positional argument
                args[part] = True
                i += 1
                
        return args
        
    def run(self, args):
        """
        Run CLI interface
        
        Args:
            args: Command line arguments
        """
        # If specific command provided, execute it and exit
        if hasattr(args, 'command') and args.command:
            # Map command to appropriate method
            if args.command == 'scan':
                self.do_scan(self._args_to_string(args))
            elif args.command == 'monitor':
                self.do_monitor(f"{args.action} {self._args_to_string(args)}")
            elif args.command == 'capture':
                self.do_capture(self._args_to_string(args))
            elif args.command == 'crack':
                self.do_crack(self._args_to_string(args))
            elif args.command == 'attack':
                self.do_attack(f"{args.attack_type} {self._args_to_string(args)}")
            elif args.command == 'adapters':
                self.do_adapters(self._args_to_string(args))
            elif args.command == 'system':
                self.do_system(f"info {self._args_to_string(args)}")
        else:
            # Interactive mode
            self.cmdloop()
            
    def _args_to_string(self, args) -> str:
        """Convert argparse Namespace to argument string"""
        arg_dict = vars(args)
        arg_string = []
        
        for key, value in arg_dict.items():
            if value and key not in ['command', 'mode', 'action', 'attack_type']:
                if isinstance(value, bool) and value:
                    arg_string.append(f"--{key}")
                elif not isinstance(value, bool):
                    arg_string.append(f"--{key} {value}")
                    
        return ' '.join(arg_string)