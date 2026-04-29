@app.route('/api/assigned-patients')
def get_assigned_patients():
    """Get currently assigned/in-consultation patients"""
    assigned = queue_optimizer.get_assigned_patients()
    
    # Format the response
    formatted_assigned = []
    for item in assigned:
        patient_data = item['patient']
        doctor_data = item['doctor'].to_dict() if item['doctor'] else None
        room_data = item['room'].to_dict() if item['room'] else None
        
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
    
    return jsonify({
        'assigned': formatted_assigned,
        'count': len(formatted_assigned)
    })