# utils/validators.py
"""
Validators for OWAIS-ROOT Framework
"""
import re
import ipaddress
import socket
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlparse

# Regular expressions
MAC_REGEX = re.compile(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$')
BSSID_REGEX = re.compile(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$')
SSID_REGEX = re.compile(r'^[ -~]{1,32}$')  # Printable ASCII, 1-32 chars
IPV4_REGEX = re.compile(r'^(\d{1,3}\.){3}\d{1,3}$')
CIDR_REGEX = re.compile(r'^(\d{1,3}\.){3}\d{1,3}/\d{1,2}$')
CHANNEL_REGEX = re.compile(r'^\d{1,3}$')
PORT_REGEX = re.compile(r'^\d{1,5}$')
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
URL_REGEX = re.compile(
    r'^(https?|ftp)://'  # protocol
    r'(([A-Z0-9]([A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
    r'localhost|'  # localhost
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
    r'(?::\d+)?'  # port
    r'(?:/?|[/?]\S+)$', re.IGNORECASE
)

def validate_mac(mac: str) -> Tuple[bool, str]:
    """
    Validate MAC address
    
    Args:
        mac: MAC address string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not mac:
        return False, "MAC address is required"
        
    mac = mac.strip().upper()
    
    if not MAC_REGEX.match(mac):
        return False, "Invalid MAC address format. Expected format: XX:XX:XX:XX:XX:XX or XX-XX-XX-XX-XX-XX"
        
    # Validate octets
    if ':' in mac:
        parts = mac.split(':')
    else:
        parts = mac.split('-')
        
    for part in parts:
        if int(part, 16) > 255:
            return False, f"Invalid octet value: {part}"
            
    return True, ""

def validate_bssid(bssid: str) -> Tuple[bool, str]:
    """
    Validate BSSID (MAC address of access point)
    
    Args:
        bssid: BSSID string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    return validate_mac(bssid)  # Same validation as MAC
    
def validate_ssid(ssid: str) -> Tuple[bool, str]:
    """
    Validate SSID
    
    Args:
        ssid: SSID string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not ssid:
        return True, ""  # Empty SSID is valid (hidden network)
        
    if len(ssid) > 32:
        return False, "SSID must be 32 characters or less"
        
    # Check for valid characters
    try:
        ssid.encode('ascii')
    except UnicodeEncodeError:
        return False, "SSID must contain only ASCII characters"
        
    # Check for control characters
    for char in ssid:
        if ord(char) < 32 or ord(char) == 127:
            return False, f"SSID contains invalid control character: {repr(char)}"
            
    return True, ""

def validate_ip(ip: str) -> Tuple[bool, str]:
    """
    Validate IP address
    
    Args:
        ip: IP address string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not ip:
        return False, "IP address is required"
        
    try:
        ipaddress.ip_address(ip)
        return True, ""
    except ValueError:
        return False, f"Invalid IP address: {ip}"
        
def validate_cidr(cidr: str) -> Tuple[bool, str]:
    """
    Validate CIDR notation
    
    Args:
        cidr: CIDR string (e.g., 192.168.1.0/24)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not cidr:
        return False, "CIDR notation is required"
        
    try:
        ipaddress.ip_network(cidr, strict=False)
        return True, ""
    except ValueError as e:
        return False, f"Invalid CIDR notation: {str(e)}"
        
def validate_channel(channel: str, band: str = '2.4GHz') -> Tuple[bool, str]:
    """
    Validate WiFi channel
    
    Args:
        channel: Channel number
        band: Frequency band
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not channel:
        return False, "Channel is required"
        
    if not CHANNEL_REGEX.match(str(channel)):
        return False, "Invalid channel number"
        
    channel_num = int(channel)
    
    if band == '2.4GHz':
        if not (1 <= channel_num <= 14):
            return False, "2.4GHz channel must be between 1 and 14"
    elif band == '5GHz':
        valid_channels = [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 
                         116, 120, 124, 128, 132, 136, 140, 144, 149, 153, 
                         157, 161, 165]
        if channel_num not in valid_channels:
            return False, f"Invalid 5GHz channel. Valid channels: {valid_channels}"
    elif band == '6GHz':
        if not (1 <= channel_num <= 93):
            return False, "6GHz channel must be between 1 and 93"
    else:
        if not (1 <= channel_num <= 165):
            return False, "Channel must be between 1 and 165"
            
    return True, ""

def validate_port(port: str) -> Tuple[bool, str]:
    """
    Validate port number
    
    Args:
        port: Port number
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not port:
        return False, "Port is required"
        
    if not PORT_REGEX.match(str(port)):
        return False, "Invalid port number"
        
    port_num = int(port)
    
    if not (1 <= port_num <= 65535):
        return False, "Port must be between 1 and 65535"
        
    return True, ""

def validate_url(url: str) -> Tuple[bool, str]:
    """
    Validate URL
    
    Args:
        url: URL string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not url:
        return False, "URL is required"
        
    try:
        result = urlparse(url)
        if not all([result.scheme, result.netloc]):
            return False, "Invalid URL format"
        return True, ""
    except:
        return False, "Invalid URL"

def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validate email address
    
    Args:
        email: Email address
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not email:
        return False, "Email is required"
        
    if not EMAIL_REGEX.match(email):
        return False, "Invalid email address format"
        
    return True, ""

def validate_filename(filename: str) -> Tuple[bool, str]:
    """
    Validate filename
    
    Args:
        filename: Filename
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not filename:
        return False, "Filename is required"
        
    # Check for dangerous characters
    dangerous_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
    for char in dangerous_chars:
        if char in filename:
            return False, f"Filename contains invalid character: {char}"
            
    # Check length
    if len(filename) > 255:
        return False, "Filename too long (max 255 characters)"
        
    # Check for reserved names
    reserved_names = ['CON', 'PRN', 'AUX', 'NUL', 'COM1', 'COM2', 'COM3', 
                     'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9', 'LPT1',
                     'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9']
    
    name_without_ext = os.path.splitext(filename)[0].upper()
    if name_without_ext in reserved_names:
        return False, f"Filename is a reserved system name: {name_without_ext}"
        
    return True, ""

def validate_file_path(filepath: str, check_exists: bool = False) -> Tuple[bool, str]:
    """
    Validate file path
    
    Args:
        filepath: File path
        check_exists: Whether to check if file exists
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not filepath:
        return False, "File path is required"
        
    # Check for path traversal attempts
    if '..' in filepath or filepath.startswith('/'):
        return False, "Invalid file path"
        
    # Check if file exists
    if check_exists and not os.path.exists(filepath):
        return False, f"File does not exist: {filepath}"
        
    return True, ""

def validate_range(value: Any, min_val: Optional[Any] = None, 
                   max_val: Optional[Any] = None) -> Tuple[bool, str]:
    """
    Validate value is within range
    
    Args:
        value: Value to validate
        min_val: Minimum value
        max_val: Maximum value
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if min_val is not None and value < min_val:
        return False, f"Value must be at least {min_val}"
        
    if max_val is not None and value > max_val:
        return False, f"Value must be at most {max_val}"
        
    return True, ""

def validate_enum(value: Any, valid_values: list) -> Tuple[bool, str]:
    """
    Validate value is in list of valid values
    
    Args:
        value: Value to validate
        valid_values: List of valid values
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if value not in valid_values:
        return False, f"Value must be one of: {', '.join(map(str, valid_values))}"
        
    return True, ""

def validate_hex_string(hex_str: str, length: Optional[int] = None) -> Tuple[bool, str]:
    """
    Validate hex string
    
    Args:
        hex_str: Hex string
        length: Expected length in bytes
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not hex_str:
        return False, "Hex string is required"
        
    # Check if it's valid hex
    try:
        int(hex_str, 16)
    except ValueError:
        return False, "Invalid hex string"
        
    # Check length if specified
    if length is not None:
        expected_chars = length * 2
        if len(hex_str) != expected_chars:
            return False, f"Hex string must be {expected_chars} characters long"
            
    return True, ""

# Convenience functions
def is_valid_mac(mac: str) -> bool:
    """Check if MAC is valid"""
    return validate_mac(mac)[0]
    
def is_valid_bssid(bssid: str) -> bool:
    """Check if BSSID is valid"""
    return validate_bssid(bssid)[0]
    
def is_valid_ssid(ssid: str) -> bool:
    """Check if SSID is valid"""
    return validate_ssid(ssid)[0]
    
def is_valid_ip(ip: str) -> bool:
    """Check if IP is valid"""
    return validate_ip(ip)[0]
    
def sanitize_and_validate(data: Dict[str, Any], 
                         validation_rules: Dict[str, Dict]) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """
    Sanitize and validate data
    
    Args:
        data: Data to validate
        validation_rules: Validation rules
        
    Returns:
        Tuple of (sanitized_data, errors)
    """
    sanitized = {}
    errors = {}
    
    for field, rules in validation_rules.items():
        value = data.get(field)
        
        # Check if required
        if rules.get('required', False) and (value is None or value == ''):
            errors[field] = f"{field} is required"
            continue
            
        # Skip validation if value is None or empty
        if value is None or value == '':
            sanitized[field] = value
            continue
            
        # Apply sanitization
        if 'sanitize' in rules:
            if rules['sanitize'] == 'str':
                value = str(value).strip()
            elif rules['sanitize'] == 'int':
                try:
                    value = int(value)
                except ValueError:
                    errors[field] = f"{field} must be an integer"
                    continue
            elif rules['sanitize'] == 'float':
                try:
                    value = float(value)
                except ValueError:
                    errors[field] = f"{field} must be a number"
                    continue
            elif rules['sanitize'] == 'bool':
                if isinstance(value, str):
                    value = value.lower() in ['true', '1', 'yes', 'y', 'on']
                else:
                    value = bool(value)
                    
        # Apply validation
        if 'validate' in rules:
            validator_name = rules['validate']
            validator_args = rules.get('validate_args', {})
            
            if validator_name == 'mac':
                valid, error = validate_mac(value)
            elif validator_name == 'bssid':
                valid, error = validate_bssid(value)
            elif validator_name == 'ssid':
                valid, error = validate_ssid(value)
            elif validator_name == 'ip':
                valid, error = validate_ip(value)
            elif validator_name == 'cidr':
                valid, error = validate_cidr(value)
            elif validator_name == 'channel':
                valid, error = validate_channel(value, **validator_args)
            elif validator_name == 'port':
                valid, error = validate_port(value)
            elif validator_name == 'url':
                valid, error = validate_url(value)
            elif validator_name == 'email':
                valid, error = validate_email(value)
            elif validator_name == 'filename':
                valid, error = validate_filename(value)
            elif validator_name == 'file_path':
                valid, error = validate_file_path(value, **validator_args)
            elif validator_name == 'range':
                valid, error = validate_range(value, **validator_args)
            elif validator_name == 'enum':
                valid, error = validate_enum(value, **validator_args)
            elif validator_name == 'hex':
                valid, error = validate_hex_string(value, **validator_args)
            else:
                valid, error = True, ""
                
            if not valid:
                errors[field] = error
                continue
                
        sanitized[field] = value
        
    return sanitized, errors