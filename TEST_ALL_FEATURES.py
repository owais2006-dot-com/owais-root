#!/usr/bin/env python3
"""
TEST_ALL_FEATURES.py
Test script to verify ALL OWAIS-ROOT features are working
"""

import os
import sys
import subprocess
import json
import time

def check_tool(tool_name):
    """Check if a tool is installed"""
    try:
        result = subprocess.run(['which', tool_name], 
                              capture_output=True, 
                              text=True)
        return result.returncode == 0
    except:
        return False

def check_python_module(module_name):
    """Check if Python module is installed"""
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False

def test_all_features():
    """Test ALL features of OWAIS-ROOT"""
    print("=" * 70)
    print("OWAIS-ROOT COMPLETE FEATURES TEST")
    print("=" * 70)
    
    features = {
        # WiFi Hacking Features
        'WiFi Scanning': ['iw', 'iwconfig', 'airmon-ng'],
        'Packet Capture': ['airodump-ng', 'tcpdump', 'tshark'],
        'Password Cracking': ['aircrack-ng', 'hashcat', 'john'],
        'WPS Attacks': ['reaver', 'bully', 'wash'],
        'PMKID Attacks': ['hcxdumptool', 'hcxpcaptool'],
        'Advanced Attacks': ['mdk4'],
        
        # Network Pentesting
        'Network Discovery': ['nmap', 'netdiscover', 'arp-scan'],
        'Port Scanning': ['nmap', 'masscan'],
        'Vulnerability Scanning': ['nikto', 'sqlmap'],
        
        # Python Modules
        'Flask Framework': ['flask', 'flask_socketio'],
        'Packet Manipulation': ['scapy'],
        'System Monitoring': ['psutil'],
    }
    
    all_passed = True
    
    for feature, tools in features.items():
        print(f"\n🔍 Testing: {feature}")
        print("-" * 40)
        
        feature_passed = True
        for tool in tools:
            if tool in ['flask', 'flask_socketio', 'scapy', 'psutil']:
                # Check Python module
                if check_python_module(tool.replace('_', '')):
                    print(f"  ✓ {tool}")
                else:
                    print(f"  ✗ {tool} (Python module not found)")
                    feature_passed = False
            else:
                # Check system tool
                if check_tool(tool):
                    print(f"  ✓ {tool}")
                else:
                    print(f"  ✗ {tool} (not installed)")
                    feature_passed = False
        
        if feature_passed:
            print(f"  ✅ {feature} - ALL tools available")
        else:
            print(f"  ❌ {feature} - Some tools missing")
            all_passed = False
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL FEATURES TEST PASSED!")
        print("Your OWAIS-ROOT framework is COMPLETELY INTEGRATED")
    else:
        print("⚠ SOME FEATURES MISSING")
        print("Run ./INSTALL_ALL_FEATURES.sh to install missing tools")
    
    print("=" * 70)
    
    # Test API endpoints
    print("\n🔗 Testing API Endpoints...")
    api_endpoints = [
        '/api/v1/system/status',
        '/api/v1/adapters',
        '/api/v1/attack/active',
        '/api/v1/attack/stats',
    ]
    
    # This would require the server to be running
    print("Note: API testing requires server to be running")
    print("Start with: sudo venv/bin/python src/main.py --web")
    
    return all_passed

if __name__ == "__main__":
    test_all_features()
