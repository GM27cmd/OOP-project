# models.py

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

class RiskLevel(Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

@dataclass
class Server:
    id: int
    name: str
    ip: str

@dataclass
class ServerMetric:
    server_id: int
    cpu: float      # 0-100
    ram: float      # 0-100
    disk: float     # 0-100
    timestamp: datetime

@dataclass
class Prediction:
    server_id: int
    risk_level: RiskLevel
    timestamp: datetime

# Custom Event Args (Observer pattern)
class ServerEvent:
    def __init__(self, event_type: str, server_id: int, message: str, metric: ServerMetric = None):
        self.event_type = event_type
        self.server_id = server_id
        self.message = message
        self.metric = metric
        self.timestamp = datetime.now()