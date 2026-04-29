# app.py
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from services.data_generator import DataGenerator
from services.queue_optimizer import QueueOptimizer
from config.settings import config
import time
from datetime import datetime

app = Flask(__name__)

if config.api.cors_enabled:
    CORS(app)

update_events = []
last_event_id = 0

def add_update_event(event_type, data):
    global last_event_id
    last_event_id += 1
    update_events.append({
        'id': last_event_id,
        'type': event_type,
        'data': data,
        'timestamp': time.time()
    })
    while len(update_events) > 100:
        update_events.pop(0)

generator = DataGenerator()
patients = generator.load_from_json()

if not patients:
    print("📝 No existing data found. Generating new data...")
    patients, _ = generator.generate_and_save()

queue_optimizer = QueueOptimizer(patients)
queue_optimizer.set_update_callback(add_update_event)

print("="*60)
print("🏥 Hospital Queue Optimizer Starting...")
print(f"📊 Loaded {len(patients)} patients")
print(f"👨‍⚕️ Total Doctors: {len(queue_optimizer.doctors)}")
print(f"🏥 Total Rooms: {len(queue_optimizer.rooms)}")
print(f"🌐 Server: http://{config.api.host}:{config.api.port}")
print("="*60)

# Page Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/queue')
def queue_page():
    return render_template('queue.html')

@app.route('/assigned')
def assigned_page():
    return render_template('assigned.html')

@app.route('/doctors')
def doctors_page():
    return render_template('doctors.html')

@app.route('/rooms')
def rooms_page():
    return render_template('rooms.html')

@app.route('/history')
def history_page():
    return render_template('history.html')

@app.route('/patient/<int:patient_id>')
def patient_page(patient_id):
    return render_template('patient_record.html', patient_id=patient_id)

# API Routes
@app.route('/api/statistics')
@app.route('/api/stats')
def get_statistics():
    stats = queue_optimizer.get_queue_stats()
    return jsonify(stats)

@app.route('/api/assigned-patients')
@app.route('/api/assigned')
def get_assigned_patients():
    assigned = queue_optimizer.get_assigned_patients()
    formatted_assigned = []
    for item in assigned:
        patient_data = item['patient']
        doctor_data = item['doctor'].to_dict() if item['doctor'] and hasattr(item['doctor'], 'to_dict') else None
        room_data = item['room'].to_dict() if item['room'] and hasattr(item['room'], 'to_dict') else None
        formatted_assigned.append({
            'patient': {
                'id': patient_data['id'],
                'name': patient_data['name'],
                'age': patient_data['age'],
                'severity': patient_data['severity'],
                'department': patient_data['department'],
                'status': patient_data['status'],
                'symptoms': patient_data.get('symptoms', ''),
                'arrival_time': patient_data.get('arrival_time', '')
            },
            'doctor': doctor_data,
            'room': room_data,
            'status': item['status'],
            'assigned_time': patient_data.get('assigned_time', ''),
            'consultation_start_time': patient_data.get('consultation_start_time', '')
        })
    return jsonify({'assigned': formatted_assigned, 'count': len(formatted_assigned)})

@app.route('/api/queue')
def get_queue():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    limit = request.args.get('limit', None, type=int)
    
    filters = {}
    if request.args.get('department'):
        filters['department'] = request.args.get('department')
    if request.args.get('min_severity'):
        filters['min_severity'] = request.args.get('min_severity', type=int)
    
    queue = queue_optimizer.get_optimized_queue(filters)
    
    if limit:
        queue_data = [p.to_dict() for p in queue[:limit]]
        return jsonify(queue_data)
    
    total = len(queue)
    start = (page - 1) * per_page
    end = start + per_page
    paginated = queue[start:end]
    
    queue_data = [{
        'id': p.id, 'name': p.name, 'age': p.age, 'severity': p.severity,
        'waiting_time': p.waiting_time, 'department': p.department,
        'priority_score': queue_optimizer.calculate_priority_score(p),
        'arrival_time': p.get_formatted_arrival_time(), 'blood_type': p.blood_type,
        'symptoms': p.symptoms, 'status': p.status, 'admission_type': p.admission_type
    } for p in paginated]
    
    return jsonify({'queue': queue_data, 'total': total, 'page': page, 'per_page': per_page, 'total_pages': (total + per_page - 1) // per_page if total > 0 else 1})

@app.route('/api/assign/<int:patient_id>', methods=['POST'])
def assign_patient(patient_id):
    result = queue_optimizer.assign_patient_to_doctor(patient_id)
    return jsonify(result)

@app.route('/api/complete/<int:patient_id>', methods=['POST'])
def complete_consultation(patient_id):
    data = request.get_json() or {}
    needs_admission = data.get('needs_admission', False)
    stay_hours = data.get('stay_hours', 24)
    result = queue_optimizer.complete_consultation(patient_id, needs_admission, stay_hours)
    return jsonify(result)

@app.route('/api/doctors')
def get_doctors():
    doctors = queue_optimizer.get_all_doctors()
    return jsonify([d.to_dict() for d in doctors])

@app.route('/api/rooms')
def get_rooms():
    rooms = queue_optimizer.get_all_rooms()
    return jsonify([r.to_dict() for r in rooms])

@app.route('/api/departments')
def get_departments():
    departments = queue_optimizer.get_departments()
    return jsonify({'departments': departments})

@app.route('/api/search')
def search_patients():
    query = request.args.get('q', '')
    if not query or len(query) < 2:
        return jsonify({'results': [], 'message': 'Query too short'})
    results = queue_optimizer.search_patients(query)
    return jsonify({'results': results})

@app.route('/api/patient/<int:patient_id>')
def get_patient(patient_id):
    patient = queue_optimizer.get_patient(patient_id)
    if patient:
        return jsonify(patient)
    return jsonify({'error': 'Patient not found'}), 404

@app.route('/api/health')
def health_check():
    stats = queue_optimizer.get_queue_stats()
    return jsonify({'status': 'healthy', 'total_patients': stats['total_patients'], 'waiting_count': stats['waiting_count'], 'available_doctors': stats['available_doctors']})

@app.route('/api/updates')
def get_updates():
    last_id = request.args.get('last_id', 0, type=int)
    new_events = [e for e in update_events if e['id'] > last_id]
    return jsonify({'events': new_events, 'last_id': last_event_id, 'timestamp': time.time()})

@app.route('/api/admin/reset-doctors', methods=['POST'])
def reset_doctors():
    count = 0
    for doctor in queue_optimizer.doctors.values():
        if doctor.status == 'busy':
            doctor.status = 'available'
            doctor.current_patient_id = None
            doctor.room_assigned = None
            count += 1
    for room in queue_optimizer.rooms.values():
        if room.status == 'occupied' and not room.is_inpatient_bed:
            room.status = 'available'
            room.current_patient_id = None
            room.current_doctor_id = None
    add_update_event('doctors_reset', {'reset_count': count})
    return jsonify({'success': True, 'message': f'Reset {count} doctors', 'reset_count': count})

if __name__ == '__main__':
    app.run(debug=config.api.debug, host=config.api.host, port=5002, threaded=True)