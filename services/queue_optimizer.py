# services/queue_optimizer.py
import heapq
import threading
import time
from typing import List, Dict, Optional
from datetime import datetime
from models.patient import Patient, Doctor, Room

class HospitalSchedule:
    SHIFTS = [
        ("Morning", 6, 14, 8),
        ("Afternoon", 14, 22, 6),
        ("Night", 22, 6, 4)
    ]

    @staticmethod
    def get_current_shift():
        current_hour = datetime.now().hour
        if 6 <= current_hour < 14:
            return "Morning"
        elif 14 <= current_hour < 22:
            return "Afternoon"
        else:
            return "Night"

class QueueOptimizer:
    def __init__(self, patients: List):
        self.patients = {}
        for p in patients:
            if isinstance(p, dict):
                patient_obj = Patient.from_dict(p)
            else:
                patient_obj = p
            self.patients[patient_obj.id] = patient_obj

        self.doctors: Dict[int, Doctor] = {}
        self.rooms: Dict[int, Room] = {}
        self.waiting_queue = []
        self.update_callbacks = []
        self.auto_assign_running = True

        self._init_doctors()
        self._init_rooms()
        self._init_waiting_queue()
        self._start_auto_assignment()
        self._start_shift_monitor()

    def set_update_callback(self, callback):
        self.update_callbacks.append(callback)

    def _notify_update(self, event, data):
        for callback in self.update_callbacks:
            try:
                callback(event, data)
            except Exception as e:
                print(f"Callback error: {e}")

    def _init_doctors(self):
        doctors_data = [
            (1, "Dr. Sarah Johnson", "Cardiology", "Cardiology", "Morning"),
            (2, "Dr. Michael Chen", "Neurology", "Neurology", "Morning"),
            (3, "Dr. Emily Rodriguez", "Emergency", "Emergency", "Morning"),
            (4, "Dr. James Wilson", "Orthopedics", "Orthopedics", "Afternoon"),
            (5, "Dr. Lisa Park", "Pediatrics", "Pediatrics", "Afternoon"),
            (6, "Dr. Robert Taylor", "General Medicine", "General Medicine", "Morning"),
            (7, "Dr. Maria Garcia", "Emergency", "Emergency", "Night"),
            (8, "Dr. David Kim", "Cardiology", "Cardiology", "Night"),
            (9, "Dr. Anna Martinez", "Neurology", "Neurology", "Afternoon"),
            (10, "Dr. Thomas Lee", "General Medicine", "General Medicine", "Night"),
        ]

        for doc_id, name, specialty, dept, shift in doctors_data:
            self.doctors[doc_id] = Doctor(
                id=doc_id, name=name, specialty=specialty,
                department=dept, status="available",
                shift=shift, is_on_duty=True,
                current_patient_id=None, room_assigned=None, patients_served_today=0
            )
        print(f"✅ Initialized {len(self.doctors)} doctors")

    def _init_rooms(self):
        rooms_data = [
            (1, "101", "Emergency", "available", True, False),
            (2, "102", "Emergency", "available", True, False),
            (3, "201", "Cardiology", "available", False, False),
            (4, "202", "Cardiology", "available", False, False),
            (5, "301", "Neurology", "available", False, False),
            (6, "302", "Neurology", "available", False, False),
            (7, "401", "General Medicine", "available", False, False),
            (8, "402", "General Medicine", "available", False, False),
            (9, "501", "Orthopedics", "available", False, False),
            (10, "502", "Orthopedics", "available", False, False),
            (11, "W-101", "Inpatient Ward", "available", False, True),
            (12, "W-102", "Inpatient Ward", "available", False, True),
            (13, "W-103", "Inpatient Ward", "available", False, True),
            (14, "ICU-1", "ICU", "available", True, True),
            (15, "ICU-2", "ICU", "available", True, True),
        ]
        for room_id, number, dept, status, is_emergency, is_bed in rooms_data:
            self.rooms[room_id] = Room(
                id=room_id, room_number=number, department=dept,
                status=status, is_emergency=is_emergency, is_inpatient_bed=is_bed
            )
        print(f"✅ Initialized {len(self.rooms)} rooms")

    def _init_waiting_queue(self):
        waiting_statuses = ['waiting', 'in_progress']
        for patient in self.patients.values():
            if patient.status in waiting_statuses:
                priority = (-patient.severity, patient.waiting_time)
                heapq.heappush(self.waiting_queue, (priority, patient.id))
        print(f"✅ Waiting queue: {len(self.waiting_queue)} patients")

    def calculate_priority_score(self, patient: Patient) -> float:
        score = patient.severity * 20
        waiting_factor = min(patient.waiting_time / 10, 30)
        score += waiting_factor
        if patient.age > 70:
            score += 20
        elif patient.age < 12:
            score += 15
        if patient.department == 'Emergency':
            score += 25
        return round(score, 2)

    def get_optimized_queue(self, filters: Optional[Dict] = None) -> List[Patient]:
        waiting_statuses = ['waiting', 'in_progress']
        waiting_patients = [p for p in self.patients.values() if p.status in waiting_statuses]
        if filters:
            if filters.get('department'):
                waiting_patients = [p for p in waiting_patients if p.department == filters['department']]
            if filters.get('min_severity'):
                waiting_patients = [p for p in waiting_patients if p.severity >= filters['min_severity']]
        waiting_patients.sort(key=lambda x: self.calculate_priority_score(x), reverse=True)
        return waiting_patients

    def _find_available_room(self, department: str) -> Optional[Room]:
        for room in self.rooms.values():
            if room.status == 'available' and room.department == department and not room.is_inpatient_bed:
                return room
        for room in self.rooms.values():
            if room.status == 'available' and not room.is_inpatient_bed:
                return room
        return None

    def assign_patient_to_doctor(self, patient_id: int) -> Dict:
        patient = self.patients.get(patient_id)
        if not patient:
            return {'success': False, 'message': 'Patient not found'}

        if patient.status != 'waiting':
            return {'success': False, 'message': f'Patient status is {patient.status}, not waiting'}

        available_doctor = None
        for doctor in self.doctors.values():
            if doctor.status == 'available':
                if doctor.department == patient.department:
                    available_doctor = doctor
                    break

        if not available_doctor:
            for doctor in self.doctors.values():
                if doctor.status == 'available':
                    available_doctor = doctor
                    break

        if not available_doctor:
            return {'success': False, 'message': 'No doctors available'}

        available_room = self._find_available_room(patient.department)
        if not available_room:
            return {'success': False, 'message': 'No rooms available'}

        current_time = datetime.now().isoformat()

        patient.status = 'in_consultation'
        patient.assigned_doctor_id = available_doctor.id
        patient.assigned_doctor_name = available_doctor.name
        patient.assigned_room_id = available_room.id
        patient.assigned_room_number = available_room.room_number
        patient.assigned_time = current_time
        patient.consultation_start_time = current_time

        available_doctor.status = 'busy'
        available_doctor.current_patient_id = patient_id
        available_doctor.room_assigned = available_room.id
        available_doctor.patients_served_today += 1

        available_room.status = 'occupied'
        available_room.current_patient_id = patient_id
        available_room.current_doctor_id = available_doctor.id

        self._notify_update('patient_assigned', {
            'patient': patient.name,
            'doctor': available_doctor.name,
            'room': available_room.room_number
        })

        return {'success': True, 'message': f'Assigned to {available_doctor.name} in Room {available_room.room_number}'}

    def get_assigned_patients(self) -> List[Dict]:
        assigned = []
        for patient in self.patients.values():
            if patient.status in ['in_consultation', 'in_treatment', 'admitted']:
                doctor = self.doctors.get(patient.assigned_doctor_id) if patient.assigned_doctor_id else None
                room = self.rooms.get(patient.assigned_room_id) if patient.assigned_room_id else None
                assigned.append({
                    'patient': patient.to_dict(),
                    'doctor': doctor,
                    'room': room,
                    'status': patient.status
                })
        return assigned

    def complete_consultation(self, patient_id: int, needs_admission: bool = False, stay_hours: int = 0) -> Dict:
        patient = self.patients.get(patient_id)
        if not patient or patient.status != 'in_consultation':
            return {'success': False, 'message': 'Patient not in consultation'}

        current_time = datetime.now().isoformat()
        patient.consultation_end_time = current_time
        
        if needs_admission:
            patient.status = 'admitted'
            patient.admission_type = 'inpatient'
            patient.expected_stay_hours = stay_hours
            patient.admission_date = current_time
        else:
            patient.status = 'completed'
            patient.treatment_end_time = current_time
            patient.actual_discharge_date = current_time

        if patient.assigned_doctor_id:
            doctor = self.doctors.get(patient.assigned_doctor_id)
            if doctor:
                doctor.status = 'available'
                doctor.current_patient_id = None

        if patient.assigned_room_id:
            room = self.rooms.get(patient.assigned_room_id)
            if room and not room.is_inpatient_bed:
                room.status = 'available'
                room.current_patient_id = None
                room.current_doctor_id = None

        self._notify_update('consultation_completed', {
            'patient_id': patient_id,
            'needs_admission': needs_admission
        })
        
        return {'success': True, 'message': 'Consultation completed'}

    def get_queue_stats(self) -> Dict:
        total = len(self.patients)
        waiting = sum(1 for p in self.patients.values() if p.status == 'waiting')
        in_consultation = sum(1 for p in self.patients.values() if p.status == 'in_consultation')
        admitted = sum(1 for p in self.patients.values() if p.status == 'admitted')
        completed = sum(1 for p in self.patients.values() if p.status in ['completed', 'discharged'])

        waiting_patients = [p for p in self.patients.values() if p.status == 'waiting']

        stats = {
            'total_patients': total,
            'waiting_count': waiting,
            'in_consultation_count': in_consultation,
            'admitted_count': admitted,
            'completed_count': completed,
            'available_doctors': len([d for d in self.doctors.values() if d.status == 'available']),
            'available_rooms': len([r for r in self.rooms.values() if r.status == 'available']),
            'current_shift': HospitalSchedule.get_current_shift(),
            'severity_distribution': {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        }

        for p in waiting_patients:
            if 1 <= p.severity <= 5:
                stats['severity_distribution'][p.severity] += 1

        if waiting > 0:
            avg_waiting = sum(p.waiting_time for p in waiting_patients) / waiting
            stats['average_waiting_time'] = round(avg_waiting, 2)

        return stats

    def search_patients(self, query: str, limit: int = 20) -> List[Dict]:
        results = []
        query_lower = query.lower()
        for patient in self.patients.values():
            if query_lower in patient.name.lower() or str(patient.id) == query:
                results.append(patient.to_dict())
                if len(results) >= limit:
                    break
        return results

    def get_patient(self, patient_id: int) -> Optional[Dict]:
        patient = self.patients.get(patient_id)
        return patient.to_dict() if patient else None

    def get_departments(self) -> List[str]:
        departments = set(p.department for p in self.patients.values())
        return sorted(departments)

    def get_all_doctors(self) -> List[Doctor]:
        return list(self.doctors.values())

    def get_all_rooms(self) -> List[Room]:
        return list(self.rooms.values())

    def _start_auto_assignment(self):
        def auto_assign_loop():
            while self.auto_assign_running:
                time.sleep(30)
                try:
                    available_doctors = [d for d in self.doctors.values() if d.status == 'available']
                    waiting = self.get_optimized_queue({})
                    for patient in waiting[:len(available_doctors)]:
                        if available_doctors:
                            doctor = available_doctors.pop(0)
                            room = self._find_available_room(patient.department)
                            if room:
                                self.assign_patient_to_doctor(patient.id)
                                print(f"✅ Auto-assigned: {patient.name} -> Dr. {doctor.name}")
                except Exception as e:
                    print(f"Auto-assign error: {e}")
        thread = threading.Thread(target=auto_assign_loop, daemon=True)
        thread.start()

    def _start_shift_monitor(self):
        def shift_monitor_loop():
            last_shift = None
            while True:
                current_shift = HospitalSchedule.get_current_shift()
                if current_shift != last_shift:
                    print(f"🔄 Shift changed to: {current_shift}")
                    last_shift = current_shift
                time.sleep(60)
        thread = threading.Thread(target=shift_monitor_loop, daemon=True)
        thread.start()