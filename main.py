# main.py

import random
import json
from datetime import datetime, timedelta
from functools import reduce
from itertools import groupby
from collections import defaultdict

from config import METRICS_JSON_FILE
from exceptions import DataValidationError, ModelError, DatabaseError
from models import ServerMetric, RiskLevel
from database import DatabaseManager
from ai import PredictionModel
from events import EventDispatcher, AlertManager, Logger
from monitoring import MonitoringService

def generate_synthetic_servers(db: DatabaseManager):
    """Създава 3 примерни сървъра."""
    servers_data = [
        ("WebServer-01", "192.168.1.10"),
        ("DBServer-01", "192.168.1.20"),
        ("FileServer-01", "192.168.1.30")
    ]
    for name, ip in servers_data:
        try:
            db.add_server(name, ip)
        except DatabaseError:
            pass  # ако вече съществува, продължаваме

def generate_metrics_for_server(server_id: int, count: int = 35) -> list:
    """Генерира произволни метрики за даден сървър (минимум 30 записа)."""
    metrics = []
    base_time = datetime.now() - timedelta(days=1)
    for i in range(count):
        # Смес от нормални, натоварени и критични стойности
        if i < 10:
            cpu = random.uniform(20, 50)      # нормални
            ram = random.uniform(30, 60)
            disk = random.uniform(40, 70)
        elif i < 20:
            cpu = random.uniform(70, 84)      # високи, но не критични
            ram = random.uniform(75, 85)
            disk = random.uniform(80, 89)
        else:
            cpu = random.uniform(86, 98)      # критични
            ram = random.uniform(70, 90)
            disk = random.uniform(91, 99)

        timestamp = base_time + timedelta(hours=i)
        metrics.append(ServerMetric(server_id, cpu, ram, disk, timestamp))
    return metrics

def export_metrics_to_json(metrics_list: list, filepath: str):
    """Експортира метрики във JSON файл."""
    data = []
    for m in metrics_list:
        data.append({
            "server_id": m.server_id,
            "cpu": m.cpu,
            "ram": m.ram,
            "disk": m.disk,
            "timestamp": m.timestamp.isoformat()
        })
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(f"✅ Метриките са записани в {filepath}")

def load_metrics_from_json(filepath: str) -> list:
    """Зарежда метрики от JSON файл (за демонстрация)."""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    metrics = []
    for item in data:
        metrics.append(ServerMetric(
            server_id=item["server_id"],
            cpu=item["cpu"],
            ram=item["ram"],
            disk=item["disk"],
            timestamp=datetime.fromisoformat(item["timestamp"])
        ))
    return metrics

def linq_analysis(db: DatabaseManager):
    """Python еквивалент на LINQ: филтриране, сортиране, групиране, агрегации."""
    print("\n" + "="*60)
    print("📊 АНАЛИЗ НА ДАННИ С LINQ-ПОДОБНИ ОПЕРАЦИИ (list comprehensions, map, reduce, groupby)")
    
    # Взимаме всички метрики от БД (просто за пример – последните 50)
    servers = db.get_all_servers()
    all_metrics = []
    for s in servers:
        all_metrics.extend(db.get_metrics_by_server(s.id, limit=30))
    
    if not all_metrics:
        print("Няма метрики за анализ.")
        return

    # 1. Филтриране: само метрики с CPU > 85%
    high_cpu = [m for m in all_metrics if m.cpu > 85]
    print(f"\n🔹 Филтриране (CPU > 85%): {len(high_cpu)} записа")

    # 2. Сортиране по риск (въз основа на RAM + CPU) – custom ключ
    def risk_score(m):
        score = 0
        if m.cpu > 85: score += 10
        if m.ram > 80: score += 5
        if m.disk > 90: score += 8
        return score
    sorted_metrics = sorted(all_metrics, key=risk_score, reverse=True)
    print("🔹 Топ 3 най-рискови метрики:")
    for m in sorted_metrics[:3]:
        print(f"   Server {m.server_id}: CPU={m.cpu}%, RAM={m.ram}%, Disk={m.disk}% -> risk score {risk_score(m)}")

    # 3. Групиране по risk level (чрез groupby, като първо трябва да сортираме по risk level)
    # Ще дефинираме функция за risk level на metric
    def get_risk_level(m):
        if m.cpu > 85 or m.disk > 90:
            return "CRITICAL"
        elif m.ram > 80:
            return "WARNING"
        else:
            return "NORMAL"
    metrics_with_risk = [(m, get_risk_level(m)) for m in all_metrics]
    # Сортиране по риска преди groupby
    metrics_with_risk.sort(key=lambda x: x[1])
    print("🔹 Групиране по риск:")
    for risk, group in groupby(metrics_with_risk, key=lambda x: x[1]):
        count = len(list(group))
        print(f"   {risk}: {count} записа")

    # 4. map + reduce: среден CPU процент за всички метрики
    cpu_values = list(map(lambda m: m.cpu, all_metrics))
    avg_cpu = reduce(lambda a, b: a + b, cpu_values, 0) / len(cpu_values)
    print(f"🔹 Среден CPU (reduce+map): {avg_cpu:.2f}%")

    # 5. Статистика по сървъри (с помощта на defaultdict)
    server_stats = defaultdict(lambda: {"cpu_sum": 0, "count": 0, "max_cpu": 0})
    for m in all_metrics:
        stats = server_stats[m.server_id]
        stats["cpu_sum"] += m.cpu
        stats["count"] += 1
        if m.cpu > stats["max_cpu"]:
            stats["max_cpu"] = m.cpu
    print("🔹 Статистика по сървъри:")
    for sid, stats in server_stats.items():
        avg = stats["cpu_sum"] / stats["count"]
        print(f"   Server {sid}: среден CPU {avg:.1f}%, максимален CPU {stats['max_cpu']:.1f}%")

def demo_prediction_and_events(db, monitoring, dispatcher):
    """Демонстрира обработка на метрики, събития и логове."""
    print("\n" + "="*60)
    print("🤖 ДЕМО НА AI ПРОГНОЗИ И СЪБИТИЯ")
    # Генерираме няколко тестови метрики за сървър 1 (ако съществува)
    servers = db.get_all_servers()
    if not servers:
        print("Няма сървъри. Първо генерирайте данни.")
        return
    server_id = servers[0].id
    test_metrics = [
        ServerMetric(server_id, 30, 40, 50, datetime.now()),          # нормална
        ServerMetric(server_id, 82, 85, 70, datetime.now()),          # warning (RAM)
        ServerMetric(server_id, 95, 70, 88, datetime.now()),          # critical (CPU)
        ServerMetric(server_id, 60, 60, 95, datetime.now())           # critical (Disk)
    ]
    for metric in test_metrics:
        try:
            risk, msg = monitoring.process_metric(metric)
            print(f"📈 Прогноза за метрика CPU={metric.cpu} RAM={metric.ram} Disk={metric.disk} -> {risk.value}: {msg}")
        except (DataValidationError, ModelError) as e:
            print(f"❌ Грешка: {e}")

def main():
    print("🚀 СТАРТИРАНЕ НА AI СИСТЕМА ЗА МОНИТОРИНГ НА СЪРВЪР")
    # 1. Инициализация на компонентите
    db = DatabaseManager()
    model = PredictionModel()
    dispatcher = EventDispatcher()
    alert_mgr = AlertManager()
    logger = Logger()
    
    # Регистрираме слушателите за събитията, които ни интересуват
    events_to_listen = ["on_failure_risk", "on_high_cpu_predicted", "on_memory_issue", "on_normal_state"]
    for ev in events_to_listen:
        dispatcher.register(ev, alert_mgr.handle_event)
        dispatcher.register(ev, logger.handle_event)
    
    monitoring = MonitoringService(db, model, dispatcher)
    
    # 2. Подготовка на данни (30+ записа)
    generate_synthetic_servers(db)
    servers = db.get_all_servers()
    all_metrics_for_export = []
    for server in servers:
        metrics = generate_metrics_for_server(server.id, count=35)   # 35 записа на сървър -> общо 105+
        for m in metrics:
            try:
                monitoring.process_metric(m)
                all_metrics_for_export.append(m)
            except Exception as e:
                print(f"Грешка при обработка на метрика: {e}")
    
    print(f"\n✅ Добавени са общо {len(all_metrics_for_export)} метрики в базата данни.")
    
    # 3. Експорт към JSON и обратно четене (демонстрация на файлова работа)
    export_metrics_to_json(all_metrics_for_export, METRICS_JSON_FILE)
    loaded_metrics = load_metrics_from_json(METRICS_JSON_FILE)
    print(f"📂 Заредени {len(loaded_metrics)} метрики от JSON файла.")
    
    # 4. LINQ-подобен анализ
    linq_analysis(db)
    
    # 5. Демонстрация на конкретни събития и прогнози
    demo_prediction_and_events(db, monitoring, dispatcher)
    
    # 6. Извеждане на няколко записа от БД за проверка
    print("\n" + "="*60)
    print("📋 ПРИМЕРНИ ЗАПИСИ ОТ БАЗАТА ДАННИ")
    for server in servers:
        predictions = db.get_predictions_by_server(server.id)
        print(f"Сървър {server.name} (id={server.id}) - {len(predictions)} прогнози")
        if predictions:
            last = predictions[0]
            print(f"  Последна прогноза: {last.risk_level.value} на {last.timestamp}")
    
    print("\n✨ Демонстрацията завърши. Вижте файловете в папка 'data' за логове и аларми.")
    
def interactive_mode(monitoring: MonitoringService, db: DatabaseManager):
    """Интерактивен режим – потребителят въвежда метрики на ръка."""
    print("\n🖥️ ИНТЕРАКТИВЕН РЕЖИМ – Въвеждане на метрики")
    print("Команди: 'metric' - въвеждане на нова метрика")
    print("         'threshold' - промяна на прага за CPU (live)")
    print("         'quit' - изход\n")
    
    # Показваме наличните сървъри
    servers = db.get_all_servers()
    if not servers:
        print("Няма сървъри в базата данни. Първо стартирайте демо режим или добавете сървър ръчно.")
        return
    
    print("Налични сървъри:")
    for s in servers:
        print(f"  {s.id}: {s.name} ({s.ip})")
    
    try:
        server_id = int(input("Изберете ID на сървър: "))
        server = db.get_server(server_id)
        if not server:
            print(f"Сървър с ID {server_id} не съществува.")
            return
    except ValueError:
        print("Невалидно ID.")
        return

    while True:
        cmd = input("\nВъведете команда (metric / threshold / quit): ").strip().lower()
        if cmd == 'quit':
            break
        elif cmd == 'metric':
            try:
                cpu = float(input("CPU (%): "))
                ram = float(input("RAM (%): "))
                disk = float(input("Disk (%): "))
            except ValueError:
                print("Грешка: Въведете числа!")
                continue
            
            metric = ServerMetric(server_id=server_id, cpu=cpu, ram=ram, disk=disk, timestamp=datetime.now())
            try:
                risk, message = monitoring.process_metric(metric)
                print(f"\n🤖 AI Прогноза: {risk.value}")
                print(f"📝 Съобщение: {message}")
                print("✅ Метриката е записана в базата данни и файловете.")
            except DataValidationError as e:
                print(f"❌ Грешка при валидация: {e}")
            except ModelError as e:
                print(f"❌ Грешка в AI модела: {e}")
            except DatabaseError as e:
                print(f"❌ Грешка в базата данни: {e}")
        
        elif cmd == 'threshold':      # НОВО – промяна на прага на живо
            print("\n📊 Текущи прагове на AI модела:")
            model = monitoring.model   # взимаме модела от MonitoringService
            print(f"   cpu_critical = {model.thresholds['cpu_critical']}")
            print(f"   ram_warning  = {model.thresholds['ram_warning']}")
            print(f"   disk_critical = {model.thresholds['disk_critical']}")
            try:
                new_cpu = float(input("Въведете нова стойност за cpu_critical (или 0 за да пропуснете): "))
                if new_cpu > 0:
                    model.update_threshold('cpu_critical', new_cpu)
                    print(f"✅ Прагът cpu_critical е променен на {new_cpu}")
                # Можеш да добавиш и промяна на другите прагове по същия начин
            except ValueError:
                print("Грешка: въведете число.")
            except ModelError as e:
                print(f"❌ {e}")
        else:
            print("Неразпозната команда. Използвайте 'metric', 'threshold' или 'quit'.")

def main():
    print("🚀 AI СИСТЕМА ЗА МОНИТОРИНГ НА СЪРВЪР")
    print("=" * 50)
    print("Изберете режим:")
    print("1. Демо режим (генериране на 100+ метрики, LINQ анализ)")
    print("2. Интерактивен режим (ръчно въвеждане на метрики)")
    print("3. Изход")
    
    choice = input("Вашият избор (1/2/3): ").strip()
    if choice == '3':
        print("Довиждане!")
        return
    
    # Инициализация на компонентите (обща за двата режима)
    db = DatabaseManager()
    model = PredictionModel()
    dispatcher = EventDispatcher()
    alert_mgr = AlertManager()
    logger = Logger()
    
    # Регистриране на слушатели
    events_to_listen = ["on_failure_risk", "on_high_cpu_predicted", "on_memory_issue", "on_normal_state"]
    for ev in events_to_listen:
        dispatcher.register(ev, alert_mgr.handle_event)
        dispatcher.register(ev, logger.handle_event)
    
    monitoring = MonitoringService(db, model, dispatcher)
    
    if choice == '1':
        # Демо режим (съществуващата логика)
        generate_synthetic_servers(db)
        servers = db.get_all_servers()
        all_metrics_for_export = []
        for server in servers:
            metrics = generate_metrics_for_server(server.id, count=35)
            for m in metrics:
                try:
                    monitoring.process_metric(m)
                    all_metrics_for_export.append(m)
                except Exception as e:
                    print(f"Грешка при обработка на метрика: {e}")
        print(f"\n✅ Добавени са общо {len(all_metrics_for_export)} метрики в базата данни.")
        export_metrics_to_json(all_metrics_for_export, METRICS_JSON_FILE)
        loaded_metrics = load_metrics_from_json(METRICS_JSON_FILE)
        print(f"📂 Заредени {len(loaded_metrics)} метрики от JSON файла.")
        linq_analysis(db)
        demo_prediction_and_events(db, monitoring, dispatcher)
        print("\n✨ Демо режимът завърши.")
    elif choice == '2':
        # Увери се, че има поне един сървър в базата
        if not db.get_all_servers():
            print("Базата данни е празна. Добавяне на примерен сървър 'LocalServer'...")
            db.add_server("LocalServer", "127.0.0.1")
        interactive_mode(monitoring, db)
    else:
        print("Невалиден избор.")

if __name__ == "__main__":
    main()
