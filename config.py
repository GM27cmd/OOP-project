# config.py

import os

# Прагове за AI модела
CPU_CRITICAL = 85.0   # ако CPU > 85% -> CRITICAL
RAM_WARNING = 80.0    # ако RAM > 80% -> WARNING (освен ако вече е CRITICAL)
DISK_CRITICAL = 90.0  # ако Disk > 90% -> CRITICAL

# Пътища към файлове
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

LOG_FILE = os.path.join(DATA_DIR, "logs.txt")
ALERTS_LOG_FILE = os.path.join(DATA_DIR, "alerts.log")
METRICS_JSON_FILE = os.path.join(DATA_DIR, "metrics.json")

# База данни
DB_FILE = os.path.join(BASE_DIR, "monitoring.db")