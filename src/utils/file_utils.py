# utils/file_utils.py
"""
File utilities for OWAIS-ROOT Framework
"""
import os
import shutil
import hashlib
import json
import csv
import pickle
import zipfile
import tarfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, BinaryIO

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove directory components
    filename = os.path.basename(filename)
    
    # Remove potentially dangerous characters
    dangerous_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|', ';', '&', '$', '`']
    for char in dangerous_chars:
        filename = filename.replace(char, '_')
        
    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255 - len(ext)] + ext
        
    return filename

def ensure_directory(directory: str) -> bool:
    """
    Ensure directory exists
    
    Args:
        directory: Directory path
        
    Returns:
        True if directory exists or was created
    """
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception:
        return False
        
def read_file(filepath: str, mode: str = 'r', encoding: str = 'utf-8') -> Union[str, bytes]:
    """
    Read file content
    
    Args:
        filepath: Path to file
        mode: Read mode ('r' for text, 'rb' for binary)
        encoding: File encoding
        
    Returns:
        File content
    """
    try:
        with open(filepath, mode, encoding=encoding if 'b' not in mode else None) as f:
            return f.read()
    except Exception as e:
        raise IOError(f"Failed to read file {filepath}: {str(e)}")
        
def write_file(filepath: str, content: Union[str, bytes], 
               mode: str = 'w', encoding: str = 'utf-8') -> bool:
    """
    Write content to file
    
    Args:
        filepath: Path to file
        content: Content to write
        mode: Write mode ('w' for text, 'wb' for binary)
        encoding: File encoding
        
    Returns:
        True if successful
    """
    try:
        # Create directory if it doesn't exist
        directory = os.path.dirname(filepath)
        if directory:
            os.makedirs(directory, exist_ok=True)
            
        with open(filepath, mode, encoding=encoding if 'b' not in mode else None) as f:
            f.write(content)
        return True
    except Exception:
        return False
        
def get_file_hash(filepath: str, algorithm: str = 'sha256') -> str:
    """
    Calculate file hash
    
    Args:
        filepath: Path to file
        algorithm: Hash algorithm (md5, sha1, sha256)
        
    Returns:
        File hash
    """
    hash_func = getattr(hashlib, algorithm, hashlib.sha256)
    
    try:
        with open(filepath, 'rb') as f:
            file_hash = hash_func()
            chunk = f.read(8192)
            while chunk:
                file_hash.update(chunk)
                chunk = f.read(8192)
        return file_hash.hexdigest()
    except Exception:
        return ''
        
def list_files(directory: str, pattern: str = '*', 
               recursive: bool = False) -> List[str]:
    """
    List files in directory
    
    Args:
        directory: Directory path
        pattern: File pattern
        recursive: Whether to search recursively
        
    Returns:
        List of file paths
    """
    files = []
    
    try:
        if recursive:
            for root, _, filenames in os.walk(directory):
                for filename in filenames:
                    if pattern == '*' or filename.endswith(pattern):
                        files.append(os.path.join(root, filename))
        else:
            if os.path.exists(directory):
                for filename in os.listdir(directory):
                    filepath = os.path.join(directory, filename)
                    if os.path.isfile(filepath) and (pattern == '*' or filename.endswith(pattern)):
                        files.append(filepath)
    except Exception:
        pass
        
    return sorted(files)

def get_file_info(filepath: str) -> Dict[str, Any]:
    """
    Get file information
    
    Args:
        filepath: Path to file
        
    Returns:
        File information dictionary
    """
    try:
        stat = os.stat(filepath)
        
        return {
            'path': filepath,
            'name': os.path.basename(filepath),
            'size': stat.st_size,
            'size_human': human_readable_size(stat.st_size),
            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'accessed': datetime.fromtimestamp(stat.st_atime).isoformat(),
            'is_file': os.path.isfile(filepath),
            'is_dir': os.path.isdir(filepath),
            'permissions': oct(stat.st_mode)[-3:],
            'hash_md5': get_file_hash(filepath, 'md5'),
            'hash_sha256': get_file_hash(filepath, 'sha256'),
        }
    except Exception:
        return {}
        
def human_readable_size(size: int) -> str:
    """
    Convert bytes to human readable format
    
    Args:
        size: Size in bytes
        
    Returns:
        Human readable size
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"
    
def backup_file(filepath: str, backup_dir: str = 'backups') -> Optional[str]:
    """
    Backup file
    
    Args:
        filepath: Path to file
        backup_dir: Backup directory
        
    Returns:
        Path to backup file or None
    """
    try:
        if not os.path.exists(filepath):
            return None
            
        ensure_directory(backup_dir)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.basename(filepath)
        backup_name = f"{filename}.{timestamp}.bak"
        backup_path = os.path.join(backup_dir, backup_name)
        
        shutil.copy2(filepath, backup_path)
        return backup_path
    except Exception:
        return None
        
def compress_files(files: List[str], output_path: str, 
                   compression: str = 'zip') -> bool:
    """
    Compress files
    
    Args:
        files: List of file paths
        output_path: Output archive path
        compression: Compression type (zip, tar, tar.gz)
        
    Returns:
        True if successful
    """
    try:
        if compression == 'zip':
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in files:
                    if os.path.exists(file):
                        arcname = os.path.basename(file)
                        zipf.write(file, arcname)
                        
        elif compression in ['tar', 'tar.gz']:
            mode = 'w:gz' if compression == 'tar.gz' else 'w'
            with tarfile.open(output_path, mode) as tarf:
                for file in files:
                    if os.path.exists(file):
                        tarf.add(file, arcname=os.path.basename(file))
                        
        else:
            return False
            
        return True
    except Exception:
        return False
        
def read_json(filepath: str) -> Optional[Dict]:
    """
    Read JSON file
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Parsed JSON data or None
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None
        
def write_json(filepath: str, data: Dict, indent: int = 2) -> bool:
    """
    Write data to JSON file
    
    Args:
        filepath: Path to JSON file
        data: Data to write
        indent: JSON indentation
        
    Returns:
        True if successful
    """
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False, default=str)
        return True
    except Exception:
        return False
        
def read_csv(filepath: str, delimiter: str = ',') -> List[List[str]]:
    """
    Read CSV file
    
    Args:
        filepath: Path to CSV file
        delimiter: CSV delimiter
        
    Returns:
        List of rows
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter=delimiter)
            return list(reader)
    except Exception:
        return []
        
def write_csv(filepath: str, data: List[List[str]], 
              headers: List[str] = None, delimiter: str = ',') -> bool:
    """
    Write data to CSV file
    
    Args:
        filepath: Path to CSV file
        data: Data to write
        headers: Column headers
        delimiter: CSV delimiter
        
    Returns:
        True if successful
    """
    try:
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, delimiter=delimiter)
            if headers:
                writer.writerow(headers)
            writer.writerows(data)
        return True
    except Exception:
        return False