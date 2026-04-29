import time

# Store for update events
update_events = []
last_event_id = 0

def add_update_event(event_type, data):
    """Add an event to the updates store"""
    global last_event_id
    last_event_id += 1
    update_events.append({
        'id': last_event_id,
        'type': event_type,
        'data': data,
        'timestamp': time.time()
    })
    # Keep only last 100 events
    while len(update_events) > 100:
        update_events.pop(0)

@app.route('/api/updates')
def get_updates():
    """Get real-time updates (polling endpoint)"""
    last_id = request.args.get('last_id', 0, type=int)
    timeout = request.args.get('timeout', 30, type=int)
    
    # Filter events newer than last_id
    new_events = [e for e in update_events if e['id'] > last_id]
    
    return jsonify({
        'events': new_events,
        'last_id': last_event_id,
        'timestamp': time.time()
    })