# exceptions.py

class MonitoringError(Exception):
    """Базово изключение за системата."""
    pass

class DataValidationError(MonitoringError):
    """Грешка при валидация на данни (напр. невалидни метрики)."""
    pass

class ModelError(MonitoringError):
    """Грешка, свързана с AI модела."""
    pass

class DatabaseError(MonitoringError):
    """Грешка при работа с базата данни."""
    pass