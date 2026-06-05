# ai.py

from typing import Tuple
from models import ServerMetric, RiskLevel
from exceptions import ModelError
from config import CPU_CRITICAL, RAM_WARNING, DISK_CRITICAL

class PredictionModel:
    """Rule-based AI модел, който предсказва риска от претоварване.
       Може лесно да бъде заменен с ML модел (напр. LogisticRegression)."""
    
    def __init__(self):
        # Праговете могат да се променят динамично
        self.thresholds = {
            'cpu_critical': CPU_CRITICAL,
            'ram_warning': RAM_WARNING,
            'disk_critical': DISK_CRITICAL
        }

    def predict(self, metric: ServerMetric) -> Tuple[RiskLevel, str]:
        """
        Връща (RiskLevel, подробно съобщение) въз основа на метриките.
        Правила:
        - CPU > critical -> CRITICAL
        - Disk > critical -> CRITICAL
        - RAM > warning -> WARNING
        - иначе NORMAL
        """
        reasons = []
        risk = RiskLevel.NORMAL

        cpu = metric.cpu
        ram = metric.ram
        disk = metric.disk

        if cpu > self.thresholds['cpu_critical']:
            risk = RiskLevel.CRITICAL
            reasons.append(f"CPU {cpu:.1f}% > {self.thresholds['cpu_critical']}%")
        if disk > self.thresholds['disk_critical']:
            risk = RiskLevel.CRITICAL
            reasons.append(f"Disk {disk:.1f}% > {self.thresholds['disk_critical']}%")
        if ram > self.thresholds['ram_warning'] and risk != RiskLevel.CRITICAL:
            # Ако вече е CRITICAL, остава CRITICAL
            risk = RiskLevel.WARNING
            reasons.append(f"RAM {ram:.1f}% > {self.thresholds['ram_warning']}%")
        
        if not reasons:
            reasons.append("All metrics within safe bounds")
        
        message = f"Risk {risk.value}: " + "; ".join(reasons)
        return risk, message

    def update_threshold(self, name: str, value: float):
        """Позволява промяна на правилата (live при защита)."""
        if name in self.thresholds:
            self.thresholds[name] = value
        else:
            raise ModelError(f"Unknown threshold: {name}")