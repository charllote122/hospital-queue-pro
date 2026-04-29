from flask import Blueprint, request, jsonify, render_template
from datetime import datetime
from services.queue_optimizer import QueueOptimizer
from config.settings import config

api_bp = Blueprint('api', __name__)
optimizer = None

def init_api(queue_optimizer: QueueOptimizer):
    global optimizer
    optimizer = queue_optimizer

# === PAGE ROUTES ===
@api_bp.route('/')
def index():
    return render_template('index.html')

@api_bp.route('/queue')
def queue_page():
    return render_template('queue.html')

@api_bp.route('/assigned')
def assigned_page():
    return render_template('assigned.html')

@api_bp.route('/doctors')
def doctors_page():
    return render_template('doctors.html')

@api_bp.route('/rooms')
def rooms_page():
    return render_template('rooms.html')

@api_bp.route('/patient/<int:patient_id>')
def patient_page(patient_id):
    return render_template('patient_record.html', patient_id=patient_id)

@api_bp.route('/history')
def history_page():
    return render_template('history.html')

# === API ROUTES ===
@api_bp.route('/api/queue', methods=['GET'])
def get_queue():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', config.api.items_per_page, type=int)

    filters = {}
    if request.args.get('department'):
        filters['department'] = request.args.get('department')
    if request.args.get('min_severity'):
        filters['min_severity'] = request.args.get('min_severity', type=int)

    queue = optimizer.get_optimized_queue(filters)
    total = len(queue)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = queue[start:end]

    queue_data = [
        {
            'id': p.id,
            'name': p.name,
            'age': p.age,
            'severity': p.severity,
            'waiting_time': p.waiting_time,
            'department': p.department,
            'priority_score': optimizer.calculate_priority_score(p),
            'arrival_time': p.get_formatted_arrival_time(),
            'blood_type': p.blood_type,
            'symptoms': p.symptoms,
            'status': p.status,
            'admission_type': p.admission_type,
            'gender': p.gender
        } for p in paginated
    ]

    return jsonify({
        'queue': queue_data,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page if total > 0 else 1
    })

@api_bp.route('/api/assign/<int:patient_id>', methods=['POST'])
def assign_patient(patient_id):
    result = optimizer.assign_patient_to_doctor(patient_id)
    return jsonify(result)

@api_bp.route('/api/complete-consultation/<int:patient_id>', methods=['POST'])
def complete_consultation(patient_id):
    data = request.json or {}
    needs_admission = data.get('needs_admission', False)
    stay_hours = data.get('stay_hours', 24)
    result = optimizer.complete_consultation(patient_id, needs_admission, stay_hours)
    return jsonify(result)

@api_bp.route('/api/discharge/<int:patient_id>', methods=['POST'])
def discharge_patient(patient_id):
    result = optimizer.discharge_patient(patient_id)
    return jsonify(result)

@api_bp.route('/api/assigned-patients', methods=['GET'])
def get_assigned_patients():
    assigned = optimizer.get_assigned_patients()
    serialized = []
    for item in assigned:
        serialized.append({
            'patient': item['patient'],
            'doctor': item['doctor'].to_dict() if item['doctor'] else None,
            'room': item['room'].to_dict() if item['room'] else None,
            'status': item['status']
        })
    return jsonify({'assigned': serialized})

@api_bp.route('/api/doctors', methods=['GET'])
def get_doctors():
    """Return all doctors + their current assigned/in_consultation patients"""
    doctors_list = []
    for doc_id, doctor in optimizer.doctors.items():
        patients = [
            p for p in optimizer.patients
            if p.assigned_doctor == doctor.name
            and p.status in ['assigned', 'in_consultation']
        ]

        doctors_list.append({
            'doctor_id': doctor.doctor_id,
            'name': doctor.name,
            'department': doctor.department,
            'specialization': doctor.specialization,
            'status': 'Available' if doctor.available else 'Busy',
            'shift': doctor.shift,
            'current_patients': [
                {
                    'Patient_ID': p.id,
                    'First_Name': p.name.split()[0] if ' ' in p.name else p.name,
                    'Last_Name': p.name.split()[-1] if ' ' in p.name and len(p.name.split()) > 1 else '',
                    'Age': p.age,
                    'Gender': p.gender,
                    'Triage_Level': p.severity,
                    'Status': p.status,
                    'Wait_Mins': p.waiting_time,
                    'Department': p.department
                } for p in patients
            ]
        })
    return jsonify(doctors_list)

@api_bp.route('/api/start_treatment/<int:patient_id>', methods=['POST'])
def start_treatment(patient_id):
    """assigned -> in_consultation"""
    patient = next((p for p in optimizer.patients if p.id == patient_id), None)
    if patient and patient.status == 'assigned':
        patient.status = 'in_consultation'
        patient.consultation_start = datetime.now()
        optimizer.update_callback('patient_updated', patient.to_dict())
        return jsonify({"success": True, "message": "Treatment started"})
    return jsonify({"success": False, "message": "Patient not found or not assigned"}), 404

@api_bp.route('/api/complete/<int:patient_id>', methods=['POST'])
def complete_treatment(patient_id):
    """in_consultation -> completed"""
    data = request.json or {}
    patient = next((p for p in optimizer.patients if p.id == patient_id), None)
    if patient and patient.status == 'in_consultation':
        patient.status = 'completed'
        patient.diagnosis = data.get('diagnosis', '')
        patient.prescription = data.get('prescription', '')
        patient.notes = data.get('notes', '')
        patient.consultation_end = datetime.now()

        for doc in optimizer.doctors.values():
            if doc.name == patient.assigned_doctor:
                doc.available = True
                break

        optimizer.update_callback('patient_completed', patient.to_dict())
        return jsonify({"success": True, "message": "Patient completed"})
    return jsonify({"success": False, "message": "Patient not found"}), 404

@api_bp.route('/api/rooms', methods=['GET'])
def get_rooms():
    rooms = optimizer.get_all_rooms()
    return jsonify({'rooms': [r.to_dict() for r in rooms]})

@api_bp.route('/api/statistics', methods=['GET'])
def get_statistics():
    stats = optimizer.get_queue_stats()
    return jsonify(stats)

@api_bp.route('/api/search', methods=['GET'])
def search_patients():
    query = request.args.get('q', '')
    if not query or len(query) < 2:
        return jsonify({'results': [], 'message': 'Query too short'})
    results = optimizer.search_patients(query)
    return jsonify({'results': results})

@api_bp.route('/api/patient/<int:patient_id>', methods=['GET'])
def get_patient(patient_id):
    patient = optimizer.get_patient(patient_id)
    if patient:
        return jsonify(patient)
    return jsonify({'error': 'Patient not found'}), 404

@api_bp.route('/api/departments', methods=['GET'])
def get_departments():
    departments = optimizer.get_departments()
    return jsonify({'departments': departments})

@api_bp.route('/api/health', methods=['GET'])
def health_check():
    stats = optimizer.get_queue_stats()
    return jsonify({
        'status': 'healthy',
        'total_patients': stats['total_patients'],
        'waiting_count': stats['waiting_count'],
        'current_shift': stats.get('current_shift', 'Morning')
    })