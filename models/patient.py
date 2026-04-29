# models/patient.py
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum

class AdmissionType(str, Enum):
    OUTPATIENT = "outpatient"
    INPATIENT = "inpatient"
    EMERGENCY = "emergency"

class PatientStatus(str, Enum):
    WAITING = "waiting"
    ASSIGNED = "assigned"
    IN_CONSULTATION = "in_consultation"
    IN_TREATMENT = "in_treatment"
    ADMITTED = "admitted"
    DISCHARGED = "discharged"
    COMPLETED = "completed"

@dataclass
class Doctor:
    id: int
    name: str
    specialty: str
    department: str
    status: str
    shift: str
    is_on_duty: bool = True
    current_patient_id: Optional[int] = None
    room_assigned: Optional[int] = None
    patients_served_today: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'specialty': self.specialty,
            'department': self.department,
            'status': self.status,
            'shift': self.shift,
            'is_on_duty': self.is_on_duty,
            'current_patient_id': self.current_patient_id,
            'room_assigned': self.room_assigned,
            'patients_served_today': self.patients_served_today
        }

@dataclass
class Room:
    id: int
    room_number: str
    department: str
    status: str
    current_patient_id: Optional[int] = None
    current_doctor_id: Optional[int] = None
    is_emergency: bool = False
    is_inpatient_bed: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'room_number': self.room_number,
            'department': self.department,
            'status': self.status,
            'current_patient_id': self.current_patient_id,
            'current_doctor_id': self.current_doctor_id,
            'is_emergency': self.is_emergency,
            'is_inpatient_bed': self.is_inpatient_bed
        }

@dataclass
class Patient:
    id: int
    name: str
    age: int
    severity: int
    arrival_time: str
    waiting_time: int
    department: str
    status: str
    contact: str
    blood_type: str
    symptoms: str
    emergency_contact: str
    
    admission_type: str = "outpatient"
    expected_stay_hours: int = 0
    admission_date: Optional[str] = None
    expected_discharge_date: Optional[str] = None
    actual_discharge_date: Optional[str] = None
    
    assigned_doctor_id: Optional[int] = None
    assigned_doctor_name: Optional[str] = None
    assigned_room_id: Optional[int] = None
    assigned_room_number: Optional[str] = None
    assigned_time: Optional[str] = None
    consultation_start_time: Optional[str] = None
    consultation_end_time: Optional[str] = None
    treatment_start_time: Optional[str] = None
    treatment_end_time: Optional[str] = None
    
    diagnosis: Optional[str] = None
    prescription: Optional[str] = None
    notes: Optional[str] = None
    bed_number: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'age': self.age,
            'severity': self.severity,
            'arrival_time': self.arrival_time,
            'waiting_time': self.waiting_time,
            'department': self.department,
            'status': self.status,
            'contact': self.contact,
            'blood_type': self.blood_type,
            'symptoms': self.symptoms,
            'emergency_contact': self.emergency_contact,
            'admission_type': self.admission_type,
            'expected_stay_hours': self.expected_stay_hours,
            'admission_date': self.admission_date,
            'expected_discharge_date': self.expected_discharge_date,
            'actual_discharge_date': self.actual_discharge_date,
            'assigned_doctor_id': self.assigned_doctor_id,
            'assigned_doctor_name': self.assigned_doctor_name,
            'assigned_room_id': self.assigned_room_id,
            'assigned_room_number': self.assigned_room_number,
            'assigned_time': self.assigned_time,
            'consultation_start_time': self.consultation_start_time,
            'consultation_end_time': self.consultation_end_time,
            'treatment_start_time': self.treatment_start_time,
            'treatment_end_time': self.treatment_end_time,
            'diagnosis': self.diagnosis,
            'prescription': self.prescription,
            'notes': self.notes,
            'bed_number': self.bed_number
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Patient':
        return cls(**data)
    
    def get_age_group(self) -> str:
        if self.age <= 18:
            return '0-18'
        elif self.age <= 40:
            return '19-40'
        elif self.age <= 60:
            return '41-60'
        else:
            return '60+'
    
    def is_urgent(self) -> bool:
        return self.severity >= 4 or self.department == 'Emergency'
    
    def get_formatted_arrival_time(self) -> str:
        try:
            dt = datetime.fromisoformat(self.arrival_time)
            return dt.strftime('%Y-%m-%d %H:%M')
        except:
            return self.arrival_time