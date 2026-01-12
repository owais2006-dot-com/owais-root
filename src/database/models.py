# database/models.py
"""
Data models for OWAIS-ROOT Framework
"""
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Dict, List, Any, Optional
import json

@dataclass
class ScanResult:
    """Scan result model"""
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    adapter: str = ""
    duration: int = 0
    networks_found: int = 0
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['data'] = json.dumps(result['data']) if isinstance(result['data'], dict) else result['data']
        return result
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ScanResult':
        """Create from dictionary"""
        if 'data' in data and isinstance(data['data'], str):
            try:
                data['data'] = json.loads(data['data'])
            except:
                data['data'] = {}
        return cls(**data)

@dataclass
class HandshakeResult:
    """Handshake capture result model"""
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    bssid: str = ""
    essid: Optional[str] = None
    channel: Optional[int] = None
    file_path: str = ""
    file_size: int = 0
    hash: Optional[str] = None
    valid: bool = False
    captured_by: str = "system"
    capture_duration: int = 0
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['data'] = json.dumps(result['data']) if isinstance(result['data'], dict) else result['data']
        return result
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HandshakeResult':
        """Create from dictionary"""
        if 'data' in data and isinstance(data['data'], str):
            try:
                data['data'] = json.loads(data['data'])
            except:
                data['data'] = {}
        return cls(**data)

@dataclass
class CrackResult:
    """Crack result model"""
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    handshake_id: Optional[int] = None
    wordlist: str = ""
    attack_mode: str = "dictionary"
    password: Optional[str] = None
    attempts: int = 0
    time_taken: float = 0.0
    success: bool = False
    error: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['data'] = json.dumps(result['data']) if isinstance(result['data'], dict) else result['data']
        return result
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CrackResult':
        """Create from dictionary"""
        if 'data' in data and isinstance(data['data'], str):
            try:
                data['data'] = json.loads(data['data'])
            except:
                data['data'] = {}
        return cls(**data)

@dataclass
class AttackResult:
    """Attack result model"""
    id: Optional[int] = None
    attack_id: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    attack_type: str = ""
    target: Optional[str] = None
    adapter: Optional[str] = None
    status: str = "pending"
    result: Dict[str, Any] = field(default_factory=dict)
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = asdict(self)
        result['result'] = json.dumps(result['result']) if isinstance(result['result'], dict) else result['result']
        result['data'] = json.dumps(result['data']) if isinstance(result['data'], dict) else result['data']
        return result
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AttackResult':
        """Create from dictionary"""
        for field in ['result', 'data']:
            if field in data and isinstance(data[field], str):
                try:
                    data[field] = json.loads(data[field])
                except:
                    data[field] = {}
        return cls(**data)

@dataclass
class LogEntry:
    """Log entry model"""
    id: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    level: str = "INFO"
    module: Optional[str] = None
    function: Optional[str] = None
    line: Optional[int] = None
    message: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LogEntry':
        """Create from dictionary"""
        return cls(**data)