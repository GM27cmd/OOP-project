# database.py

import sqlite3
from datetime import datetime
from typing import List, Optional
from models import Server, ServerMetric, RiskLevel, Prediction
from exceptions import DatabaseError

class DatabaseManager:
    def __init__(self, db_path: str = "monitoring.db"):
        self.db_path = db_path
        self._create_tables()

    def _create_tables(self):
        """Създава таблиците: servers, metrics, predictions, alerts."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS servers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    ip TEXT NOT NULL UNIQUE
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    server_id INTEGER NOT NULL,
                    cpu REAL NOT NULL,
                    ram REAL NOT NULL,
                    disk REAL NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (server_id) REFERENCES servers(id)
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    server_id INTEGER NOT NULL,
                    risk_level TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (server_id) REFERENCES servers(id)
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            ''')
            conn.commit()

    # ---------- CRUD за сървъри ----------
    def add_server(self, name: str, ip: str) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO servers (name, ip) VALUES (?, ?)", (name, ip))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                raise DatabaseError(f"Server with IP {ip} already exists")

    def get_server(self, server_id: int) -> Optional[Server]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, ip FROM servers WHERE id = ?", (server_id,))
            row = cursor.fetchone()
            if row:
                return Server(id=row[0], name=row[1], ip=row[2])
            return None

    def get_all_servers(self) -> List[Server]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, ip FROM servers")
            return [Server(id=r[0], name=r[1], ip=r[2]) for r in cursor.fetchall()]

    # ---------- CRUD за метрики ----------
    def add_metric(self, metric: ServerMetric):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO metrics (server_id, cpu, ram, disk, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (metric.server_id, metric.cpu, metric.ram, metric.disk, metric.timestamp.isoformat()))
            conn.commit()

    def get_metrics_by_server(self, server_id: int, limit: int = 100) -> List[ServerMetric]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT server_id, cpu, ram, disk, timestamp FROM metrics
                WHERE server_id = ? ORDER BY timestamp DESC LIMIT ?
            ''', (server_id, limit))
            rows = cursor.fetchall()
            metrics = []
            for r in rows:
                metrics.append(ServerMetric(
                    server_id=r[0], cpu=r[1], ram=r[2], disk=r[3],
                    timestamp=datetime.fromisoformat(r[4])
                ))
            return metrics

    # ---------- CRUD за прогнози ----------
    def add_prediction(self, prediction: Prediction):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO predictions (server_id, risk_level, timestamp)
                VALUES (?, ?, ?)
            ''', (prediction.server_id, prediction.risk_level.value, prediction.timestamp.isoformat()))
            conn.commit()

    def get_predictions_by_server(self, server_id: int) -> List[Prediction]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT server_id, risk_level, timestamp FROM predictions
                WHERE server_id = ? ORDER BY timestamp DESC
            ''', (server_id,))
            rows = cursor.fetchall()
            return [Prediction(server_id=r[0], risk_level=RiskLevel(r[1]), timestamp=datetime.fromisoformat(r[2])) for r in rows]

    # ---------- Аларми ----------
    def add_alert(self, alert_type: str, message: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO alerts (type, message, timestamp) VALUES (?, ?, ?)
            ''', (alert_type, message, datetime.now().isoformat()))
            conn.commit()