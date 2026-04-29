@app.route('/api/statistics')
def get_statistics():
    """Get system statistics"""
    stats = queue_optimizer.get_queue_stats()
    return jsonify({
        'total_patients': stats['total_patients'],
        'waiting_count': stats['waiting_count'],
        'in_consultation_count': stats.get('in_consultation_count', 0),
        'admitted_count': stats.get('admitted_count', 0),
        'completed_count': stats['completed_count'],
        'available_doctors': stats['available_doctors'],
        'available_rooms': stats['available_rooms'],
        'current_shift': stats.get('current_shift', 'Morning'),
        'average_waiting_time': stats.get('average_waiting_time', 0),
        'severity_distribution': stats.get('severity_distribution', {})
    })