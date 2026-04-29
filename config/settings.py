# config/settings.py
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class QueueConfig:
    severity_weights: Dict[int, float] = None
    age_priority_thresholds: Dict[str, int] = None
    urgent_departments: List[str] = None
    waiting_time_weight: float = 1.0
    
    def __post_init__(self):
        if self.severity_weights is None:
            self.severity_weights = {1: 20, 2: 40, 3: 60, 4: 80, 5: 100}
        if self.age_priority_thresholds is None:
            self.age_priority_thresholds = {'elderly_70': 20, 'elderly_60': 10, 'child_12': 15, 'toddler_5': 20}
        if self.urgent_departments is None:
            self.urgent_departments = ['Emergency', 'Cardiology', 'Neurology']

@dataclass
class DataConfig:
    num_patients: int = 20000
    data_dir: str = "data"
    filename: str = "patients_data.json"
    backup_count: int = 5
    severity_distribution: List[float] = None
    
    def __post_init__(self):
        if self.severity_distribution is None:
            self.severity_distribution = [0.05, 0.15, 0.35, 0.30, 0.15]

@dataclass
class APIConfig:
    host: str = "127.0.0.1"
    port: int = 5002
    debug: bool = True
    cors_enabled: bool = True
    items_per_page: int = 20

@dataclass
class AppConfig:
    queue: QueueConfig = None
    data: DataConfig = None
    api: APIConfig = None
    
    def __post_init__(self):
        if self.queue is None:
            self.queue = QueueConfig()
        if self.data is None:
            self.data = DataConfig()
        if self.api is None:
            self.api = APIConfig()

config = AppConfig()