# utils/helpers.py
from functools import wraps
from time import time
from typing import Dict, Any
import json

def timing_decorator(func):
    """Decorator to measure function execution time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time()
        result = func(*args, **kwargs)
        end = time()
        print(f"⏱️  {func.__name__} took {end - start:.2f} seconds")
        return result
    return wrapper

def validate_patient_data(data: Dict[str, Any]) -> bool:
    """Validate patient data"""
    required_fields = ['id', 'name', 'age', 'severity', 'department', 'status']
    
    for field in required_fields:
        if field not in data:
            return False
    
    if not isinstance(data['age'], int) or data['age'] < 0 or data['age'] > 150:
        return False
    
    if not isinstance(data['severity'], int) or data['severity'] < 1 or data['severity'] > 5:
        return False
    
    return True

def format_response(success: bool, data: Any = None, message: str = "") -> Dict:
    """Format API response"""
    response = {'success': success}
    
    if data is not None:
        response['data'] = data
    if message:
        response['message'] = message
    
    return response

def save_debug_info(data: Any, filename: str = "debug.json") -> None:
    """Save debug information to file"""
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2, default=str)
