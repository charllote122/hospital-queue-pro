# services/data_generator.py
import os
import json
import random
import shutil
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from faker import Faker
from models.patient import Patient
from config.settings import config

class DataGenerator:
    def __init__(self):
        self.fake = Faker()
        self.data_dir = config.data.data_dir
        self._ensure_data_dir()
        
        self.departments = [
            'Emergency', 'General Medicine', 'Pediatrics', 'Cardiology',
            'Orthopedics', 'Neurology', 'Ophthalmology', 'Dermatology',
            'Psychiatry', 'Oncology', 'Urology', 'ENT'
        ]
        self.blood_types = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
        self.symptoms_pool = [
            'Fever', 'Cough', 'Headache', 'Chest Pain', 'Shortness of Breath',
            'Abdominal Pain', 'Nausea', 'Dizziness', 'Fatigue', 'Joint Pain',
            'Skin Rash', 'Blurred Vision', 'Back Pain', 'Sore Throat', 'Vomiting'
        ]
    
    def _ensure_data_dir(self) -> None:
        os.makedirs(self.data_dir, exist_ok=True)
    
    def _get_file_path(self, filename: str) -> str:
        return os.path.join(self.data_dir, filename)
    
    def generate_patients(self, num_patients: Optional[int] = None) -> List[Patient]:
        if num_patients is None:
            num_patients = config.data.num_patients
        
        patients = []
        start_date = datetime.now() - timedelta(days=30)
        
        print(f"🚀 Generating {num_patients:,} patients...")
        
        for i in range(num_patients):
            patient = Patient(
                id=i + 1,
                name=self.fake.name(),
                age=random.randint(0, 100),
                severity=self._generate_severity(),
                arrival_time=self._generate_arrival_time(start_date).isoformat(),
                waiting_time=self._generate_waiting_time(),
                department=random.choice(self.departments),
                status=self._generate_status(),
                contact=self.fake.phone_number(),
                blood_type=random.choice(self.blood_types),
                symptoms=self._generate_symptoms(),
                emergency_contact=f"{self.fake.name()} - {self.fake.phone_number()}"
            )
            patients.append(patient)
            
            if (i + 1) % 2000 == 0:
                progress = (i + 1) / num_patients * 100
                print(f"  Progress: {i+1:,}/{num_patients:,} ({progress:.1f}%)")
        
        print(f"✅ Generated {num_patients:,} patients successfully")
        return patients
    
    def _generate_severity(self) -> int:
        return random.choices(
            [1, 2, 3, 4, 5],
            weights=config.data.severity_distribution
        )[0]
    
    def _generate_arrival_time(self, start_date: datetime) -> datetime:
        offset_minutes = random.randint(0, 30 * 24 * 60)
        return start_date + timedelta(minutes=offset_minutes)
    
    def _generate_waiting_time(self) -> int:
        return random.randint(0, 120)
    
    def _generate_status(self) -> str:
        return random.choices(
            ['waiting', 'in_progress', 'completed'],
            weights=[0.35, 0.15, 0.5]
        )[0]
    
    def _generate_symptoms(self) -> str:
        num_symptoms = random.randint(1, 3)
        symptoms = random.sample(self.symptoms_pool, num_symptoms)
        return ", ".join(symptoms)
    
    def save_to_json(self, patients: List[Patient], filename: Optional[str] = None) -> str:
        if filename is None:
            filename = config.data.filename
        
        file_path = self._get_file_path(filename)
        data = [p.to_dict() for p in patients]
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Saved to: {file_path}")
        return file_path
    
    def load_from_json(self, filename: Optional[str] = None) -> Optional[List[Patient]]:
        if filename is None:
            filename = config.data.filename
        
        file_path = self._get_file_path(filename)
        
        if not os.path.exists(file_path):
            print(f"⚠️ File not found: {file_path}")
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            patients = [Patient.from_dict(item) for item in data]
            print(f"📖 Loaded {len(patients):,} patients from {file_path}")
            return patients
        except Exception as e:
            print(f"❌ Error loading data: {e}")
            return None
    
    def generate_and_save(self, num_patients: Optional[int] = None) -> Tuple[List[Patient], str]:
        patients = self.generate_patients(num_patients)
        file_path = self.save_to_json(patients)
        return patients, file_path