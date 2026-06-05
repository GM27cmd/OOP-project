# monitoring.py

from datetime import datetime
from models import ServerMetric, ServerEvent, RiskLevel, Prediction
from ai import PredictionModel
from database import DatabaseManager
from events import EventDispatcher
from exceptions import DataValidationError, ModelError

class MonitoringService:
    """Координира събирането на метрики, извиква AI модела и диспечира събития."""
    def __init__(self, db: DatabaseManager, model: PredictionModel, dispatcher: EventDispatcher):
        self.db = db
        self.model = model
        self.dispatcher = dispatcher

    def validate_metric(self, metric: ServerMetric):
        """Проверява дали метриките са в допустими граници (0-100)."""
        if not (0 <= metric.cpu <= 100 and 0 <= metric.ram <= 100 and 0 <= metric.disk <= 100):
            raise DataValidationError(f"Invalid metric values: cpu={metric.cpu}, ram={metric.ram}, disk={metric.disk}")

    def process_metric(self, metric: ServerMetric):
        """Обработва една метрика: валидация, прогноза, съхранение, събития."""
        self.validate_metric(metric)

        # 1. Запис на метриката в БД
        self.db.add_metric(metric)

        # 2. AI прогноза
        try:
            risk, message = self.model.predict(metric)
        except Exception as e:
            raise ModelError(f"Prediction failed: {str(e)}")

        # 3. Запис на прогнозата в БД
        prediction = Prediction(server_id=metric.server_id, risk_level=risk, timestamp=datetime.now())
        self.db.add_prediction(prediction)

        # 4. Генериране на събития според риска
        if risk == RiskLevel.CRITICAL:
            event = ServerEvent("on_failure_risk", metric.server_id,
                                f"CRITICAL risk: {message}", metric)
            self.dispatcher.dispatch(event)
            # Допълнително специфични събития
            if metric.cpu > self.model.thresholds['cpu_critical']:
                cpu_event = ServerEvent("on_high_cpu_predicted", metric.server_id,
                                        f"High CPU: {metric.cpu}%", metric)
                self.dispatcher.dispatch(cpu_event)
        elif risk == RiskLevel.WARNING:
            if metric.ram > self.model.thresholds['ram_warning']:
                mem_event = ServerEvent("on_memory_issue", metric.server_id,
                                        f"Memory warning: {metric.ram}%", metric)
                self.dispatcher.dispatch(mem_event)
        else:
            # Нормално състояние – може да се логва, но не е задължително
            normal_event = ServerEvent("on_normal_state", metric.server_id,
                                       f"Server is normal: {message}", metric)
            self.dispatcher.dispatch(normal_event)

        return risk, message