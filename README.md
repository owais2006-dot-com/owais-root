# OWAIS-ROOT WiFi Pentesting Framework

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.8%2B-green)
![License](https://img.shields.io/badge/license-MIT-orange)
![Educational](https://img.shields.io/badge/educational-purposes%20only-red)

**Warning: This tool is for educational purposes only. Use only on networks you own or have explicit permission to test.**

## 📋 Overview

OWAIS-ROOT is a comprehensive WiFi pentesting framework designed for educational purposes. It provides a complete suite of tools for wireless network assessment, security testing, and vulnerability analysis in a controlled environment.

## ⚠️ Legal Disclaimer

**IMPORTANT**: Unauthorized access to computer networks is illegal in most jurisdictions. This tool is intended for:
- Security education and research
- Testing your own networks
- Authorized penetration testing
- CTF competitions
- Security training labs

The developers assume no liability and are not responsible for any misuse or damage caused by this program.

## ✨ Features

### Core Features
- **Adapter Management**: Detect, configure, and manage wireless adapters
- **WiFi Scanning**: Passive and active scanning with channel hopping
- **Monitor Mode**: Enable/disable monitor mode for packet capture
- **Handshake Capture**: Capture WPA/WPA2 handshakes
- **Handshake Cracking**: Dictionary and brute-force attacks
- **Packet Analysis**: Deep packet inspection and analysis
- **Web Interface**: Modern, real-time web UI
- **REST API**: Full REST API for automation
- **Real-time Updates**: WebSocket-based real-time updates

### Advanced Features
- **WPA3 Attack Simulation**: PMKID capture and analysis
- **Evil Twin**: Rogue access point creation
- **KRACK Attack**: Key Reinstallation Attack simulation
- **WPS Attacks**: Pixie dust and brute-force attacks
- **Client Isolation**: Detection and exploitation
- **Beacon Flood**: Network disruption simulation
- **Deauthentication**: Targeted deauth attacks
- **MAC Spoofing**: MAC address manipulation

## 🚀 Quick Start

### Prerequisites
- Linux (Kali, Parrot, Ubuntu recommended)
- Python 3.8+
- Root privileges
- Wireless adapter with monitor mode support

### Installation

```bash
# Clone the repository
git clone https://github.com/owais-root/owais-root-wifi-pentest.git
cd owais-root-wifi-pentest

# Run installation script (requires root)
sudo ./install.sh

# Or manual installation
sudo apt-get update
sudo apt-get install python3 python3-pip wireless-tools aircrack-ng hashcat
pip install -r requirements.txt