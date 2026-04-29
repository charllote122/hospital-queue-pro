
# 🏥 Hospital Queue Optimizer

A complete, production-ready hospital queue management system that optimizes patient flow using intelligent priority algorithms, real-time doctor assignment, and comprehensive patient tracking.

## 🚀 Features

### Core Functionality
- **Smart Queue Optimization** - Priority-based sorting using severity, age, waiting time, and department urgency
- **Real-time Doctor Assignment** - Automatic allocation of available doctors to waiting patients
- **Room Management** - Track examination rooms, ICU beds, and inpatient wards
- **Patient Journey Tracking** - Complete timeline from arrival to discharge
- **24/7 Hospital Operation** - Three-shift system (Morning, Afternoon, Night)
- **Inpatient/Outpatient Management** - Track admissions, bed assignments, and expected stay duration

### Technical Features
- **20,000+ Patient Records** - Realistic generated data using Faker
- **RESTful API** - Comprehensive endpoints for integration
- **Real-time Updates** - Polling-based automatic refresh
- **Web Interface** - Dashboard, queue view, and patient records
- **Search Functionality** - Find patients by name or ID
- **Modular Architecture** - Easy to customize and extend

## 📋 System Statistics

| Metric | Value |
|--------|-------|
| Total Patients | 20,000 |
| Doctors | 10 (3 shifts) |
| Rooms | 15 (including ICU) |
| Departments | 12 |
| API Endpoints | 12+ |

## 🛠️ Installation

### Prerequisites
- Python 3.12 or higher
- Git Bash (Windows) or Terminal (Mac/Linux)

### Setup

```bash
# Clone or create project directory
mkdir hospital_queue_optimizer
cd hospital_queue_optimizer

# Create virtual environment
python -m venv .venv
source .venv/Scripts/activate  # Windows Git Bash
# or
source .venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py