# events.py

import logging
from typing import Callable, List
from models import ServerEvent
from config import LOG_FILE, ALERTS_LOG_FILE

class EventDispatcher:
    """Централен диспечер за събития (Observer pattern)."""
    def __init__(self):
        self._listeners: dict[str, List[Callable]] = {}

    def register(self, event_type: str, callback: Callable):
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(callback)

    def dispatch(self, event: ServerEvent):
        if event.event_type in self._listeners:
            for callback in self._listeners[event.event_type]:
                callback(event)

class AlertManager:
    """Слушател, който генерира аларми при опасни събития."""
    def __init__(self, alert_log_path: str = ALERTS_LOG_FILE):
        self.alert_log_path = alert_log_path

    def handle_event(self, event: ServerEvent):
        # Записваме алармата във файл и на конзолата
        with open(self.alert_log_path, 'a', encoding='utf-8') as f:
            f.write(f"[{event.timestamp}] {event.event_type}: {event.message}\n")
        print(f"🔔 АЛАРМА: {event.event_type} -> {event.message}")

class Logger:
    """Слушател, който записва всички събития в общ лог файл."""
    def __init__(self, log_path: str = LOG_FILE):
        self.log_path = log_path
        # Конфигурираме стандартния logging модул
        logging.basicConfig(
            filename=log_path,
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )

    def handle_event(self, event: ServerEvent):
        # Записваме в лог файла чрез logging
        logging.info(f"Event: {event.event_type} | Server {event.server_id} | {event.message}")
        # И на конзолата за демонстрация
        print(f"📝 LOG: {event.event_type} - {event.message}")