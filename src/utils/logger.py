"""
Logger utility for OWAIS-ROOT Framework
"""

import logging
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any

def setup_logger(name: str, config: Dict[str, Any] = None) -> logging.Logger:
    """Setup and configure logger"""
    logger = logging.getLogger(name)
    
    if config is None:
        config = {}
    
    # Get log level (default: INFO)
    log_level_str = config.get('level', 'INFO')
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)
    
    # Get log file path (default: logs/owais-root.log)
    log_file = config.get('file', 'logs/owais-root.log')
    
    # Ensure log_file is a string
    if not isinstance(log_file, str):
        log_file = 'logs/owais-root.log'
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    
    # Set log level
    logger.setLevel(log_level)
    
    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler (if log file is specified)
    if log_file:
        try:
            file_handler = logging.FileHandler(log_file)
            file_format = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_format)
            logger.addHandler(file_handler)
        except Exception as e:
            print(f"Warning: Could not create file handler: {e}")
    
    return logger

def get_logger(name: str) -> logging.Logger:
    """Get logger instance"""
    return logging.getLogger(name)

# Simple logger for testing
class SimpleLogger:
    """Simple logger for fallback"""
    
    def __init__(self, name):
        self.name = name
    
    def info(self, msg):
        print(f"[INFO] {self.name}: {msg}")
    
    def warning(self, msg):
        print(f"[WARNING] {self.name}: {msg}")
    
    def error(self, msg):
        print(f"[ERROR] {self.name}: {msg}")
    
    def debug(self, msg):
        print(f"[DEBUG] {self.name}: {msg}")
    
    def critical(self, msg):
        print(f"[CRITICAL] {self.name}: {msg}")
