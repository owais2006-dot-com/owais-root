#!/bin/bash
# INSTALL_ALL_FEATURES.sh
# Install ALL required tools for COMPLETE OWAIS-ROOT framework

echo "Installing ALL features for OWAIS-ROOT Framework..."
echo "This will install ALL required penetration testing tools"
echo ""

# Update system
sudo apt update
sudo apt upgrade -y

# Install WiFi hacking tools
echo "Installing WiFi hacking tools..."
sudo apt install -y aircrack-ng
sudo apt install -y hcxdumptool hcxtools
sudo apt install -y reaver bully
sudo apt install -y mdk4
sudo apt install -y wifi-honey

# Install password cracking tools
echo "Installing password cracking tools..."
sudo apt install -y hashcat
sudo apt install -y john
sudo apt install -y hydra
sudo apt install -y crunch
sudo apt install -y cewl

# Install network pentesting tools
echo "Installing network pentesting tools..."
sudo apt install -y nmap
sudo apt install -y masscan
sudo apt install -y netdiscover
sudo apt install -y wireshark
sudo apt install -y tshark

# Install web pentesting tools
echo "Installing web pentesting tools..."
sudo apt install -y sqlmap
sudo apt install -y nikto
sudo apt install -y dirb
sudo apt install -y gobuster

# Install Python dependencies
echo "Installing Python dependencies..."
sudo apt install -y python3-pip python3-venv python3-dev
sudo apt install -y python3-scapy python3-psutil python3-netifaces

# Create virtual environment
echo "Creating Python virtual environment..."
cd ~/Desktop/owais-root
python3 -m venv venv
source venv/bin/activate

# Install Python packages
echo "Installing Python packages..."
pip install --upgrade pip
pip install flask flask-socketio flask-cors flask-login
pip install scapy psutil netifaces pyyaml colorlog tabulate
pip install pyshark pillow qrcode requests beautifulsoup4

echo ""
echo "================================================"
echo "INSTALLATION COMPLETE!"
echo "================================================"
echo ""
echo "ALL features are now available:"
echo "1. Advanced WiFi Attacks ✓"
echo "2. Password Cracking ✓"
echo "3. Network Pentesting ✓"
echo "4. Web Pentesting ✓"
echo "5. Real-time Attacks ✓"
echo "6. Database Logging ✓"
echo ""
echo "To start the framework:"
echo "cd ~/Desktop/owais-root"
echo "source venv/bin/activate"
echo "sudo venv/bin/python src/main.py --web"
echo ""
echo "Access at: http://127.0.0.1:8080"
