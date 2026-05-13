from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "..", "users.json")
TOPICS_FILE = os.path.join(BASE_DIR, "..", "topics.json")

users = []
subjects = []
topics = []

# Load users from file
try:
    with open(USERS_FILE, "r") as f:
        users = json.load(f)
except Exception:
    users = []

# Load topics from file
try:
    with open(TOPICS_FILE, "r") as f:
        topics = json.load(f)
except Exception:
    topics = []

def save_topics(data):
    with open(TOPICS_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_topics():
    try:
        with open(TOPICS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return []

def save_users(data):
    with open(USERS_FILE, "w") as f:
        json.dump(data, f, indent=4)

# Load/save schedules
SCHEDULES_FILE = os.path.join(BASE_DIR, "..", "schedules.json")
schedules = []

try:
    with open(SCHEDULES_FILE, "r") as f:
        schedules = json.load(f)
    print(f"DEBUG: Loaded {len(schedules)} schedules from {SCHEDULES_FILE}")
except Exception as e:
    print(f"DEBUG: Error loading schedules: {e}")
    schedules = []

def save_schedules(data):
    with open(SCHEDULES_FILE, "w") as f:
        json.dump(data, f, indent=4)

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    hours = data.get('hours')
    
    if not all([name, email, password, hours]):
        return jsonify({'message': 'All fields required'}), 400
    
    # Check if user exists
    if any(u['email'] == email for u in users):
        return jsonify({'message': 'User already exists'}), 400
    
    hashed_password = generate_password_hash(password)
    users.append({'name': name, 'email': email, 'password': hashed_password, 'hours': hours})
    save_users(users)
    return jsonify({'message': 'Registration successful'})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = next((u for u in users if u['email'] == email), None)
    if user and check_password_hash(user['password'], password):
        return jsonify({'message': 'Login successful', 'user': user})
    else:
        return jsonify({'message': 'Invalid credentials'}), 401

@app.route('/subjects', methods=['GET', 'POST'])
def handle_subjects():
    if request.method == 'POST':
        data = request.json
        subject = data.get('subject')
        if subject:
            subjects.append(subject)
            return jsonify({'message': 'Subject added'})
        return jsonify({'message': 'Subject required'}), 400
    else:
        return jsonify(subjects)

@app.route('/topics', methods=['GET', 'POST'])
def handle_topics():
    if request.method == 'POST':
        data = request.json
        topic = data.get('topic')
        if topic:
            topics_data = load_topics()
            topics_data.append(topic)
            save_topics(topics_data)
            return jsonify({'message': 'Topic added'})
        return jsonify({'message': 'Topic required'}), 400
    else:
        # Always load fresh from file to get latest updates
        fresh_topics = load_topics()
        print(f"DEBUG: /topics returning {len(fresh_topics)} topics")
        return jsonify(fresh_topics)

@app.route('/generate_schedule', methods=['POST'])
def generate_schedule():
    data = request.json
    daily_hours = data.get('hours')
    if not daily_hours:
        return jsonify({'message': 'Hours required'}), 400
    
    def get_difficulty_score(level):
        return {'hard': 3, 'medium': 2, 'easy': 1}.get(level, 1)
    
    def get_urgency(deadline):
        today = datetime.now()
        due = datetime.strptime(deadline, '%Y-%m-%d')
        diff = (due - today).days
        if diff <= 1: return 5
        if diff <= 3: return 3
        return 1
    
    # Create a copy to avoid modifying original topics
    topics_copy = [dict(t) for t in topics]
    
    for t in topics_copy:
        t['priority'] = get_difficulty_score(t['difficulty']) + get_urgency(t['deadline'])
    
    topics_copy.sort(key=lambda x: x['priority'], reverse=True)
    
    schedule = []
    day = 1
    remaining = daily_hours
    for t in topics_copy:
        if float(t['time']) > remaining:
            day += 1
            remaining = daily_hours
        schedule.append({'day': day, 'topic': t})
        remaining -= float(t['time'])
    
    return jsonify(schedule)

@app.route('/topics/update', methods=['POST'])
def update_topics():
    data = request.get_json()
    save_topics(data)
    return jsonify({"message": "Tasks rescheduled successfully"})

@app.route('/save_schedule', methods=['POST'])
def save_schedule():
    data = request.get_json()
    schedule_data = data.get('schedule')
    hours = data.get('hours')
    
    if not schedule_data or not hours:
        return jsonify({'message': 'Schedule data and hours required'}), 400
    
    # Create a new schedule entry
    schedule_entry = {
        'id': len(schedules) + 1,
        'hours': hours,
        'schedule': schedule_data,
        'created_at': datetime.now().isoformat(),
        'name': f'Schedule {len(schedules) + 1} ({hours} hours/day)'
    }
    
    schedules.append(schedule_entry)
    save_schedules(schedules)
    
    return jsonify({'message': 'Schedule saved successfully', 'schedule_id': schedule_entry['id']})

@app.route('/load_schedule/<int:schedule_id>', methods=['GET'])
def load_schedule(schedule_id):
    schedule = next((s for s in schedules if s['id'] == schedule_id), None)
    if not schedule:
        return jsonify({'message': 'Schedule not found'}), 404
    return jsonify(schedule)

@app.route('/get_schedules', methods=['GET'])
def get_schedules():
    print(f"DEBUG: /get_schedules called, returning {len(schedules)} schedules")
    print(f"DEBUG: Schedules data: {schedules}")
    return jsonify(schedules)

@app.route('/update_schedule/<int:schedule_id>', methods=['POST'])
def update_schedule(schedule_id):
    data = request.get_json()
    updated_schedule = data.get('schedule')
    
    for i, s in enumerate(schedules):
        if s['id'] == schedule_id:
            schedules[i]['schedule'] = updated_schedule
            schedules[i]['updated_at'] = datetime.now().isoformat()
            save_schedules(schedules)
            return jsonify({'message': 'Schedule updated successfully'})
    
    return jsonify({'message': 'Schedule not found'}), 404

@app.route('/dashboard.html')
def dashboard_page():
    return send_file(os.path.join(BASE_DIR, 'dashboard.html'))

@app.route('/login.html')
def login_page():
    return send_file(os.path.join(BASE_DIR, 'login.html'))

@app.route('/register.html')
def register_page():
    return send_file(os.path.join(BASE_DIR, 'register.html'))

@app.route('/profile.html')
def profile_page():
    return send_file(os.path.join(BASE_DIR, 'Profile.html'))

@app.route('/topic.html')
def topic_page():
    return send_file(os.path.join(BASE_DIR, 'Topic.html'))

@app.route('/reschedule.html')
def reschedule_page():
    return send_file(os.path.join(BASE_DIR, 'Reschedule.html'))

@app.route('/subjectmanagement.html')
def subject_page():
    return send_file(os.path.join(BASE_DIR, 'SubjectManagement.html'))

@app.route('/taskcompletion.html')
def task_completion_page():
    return send_file(os.path.join(BASE_DIR, 'TaskCompletion.html'))

@app.route('/taskprogress.html')
def task_progress_page():
    return send_file(os.path.join(BASE_DIR, 'TaskProgress.html'))

@app.route('/progress.html')
def progress_page():
    return send_file(os.path.join(BASE_DIR, 'Progress.html'))

@app.route('/generateschedule.html')
def generate_schedule_page():
    return send_file(os.path.join(BASE_DIR, 'GenerateSchedule.html'))

@app.route('/mark_task_complete', methods=['POST'])
def mark_task_complete():
    data = request.get_json()
    subject = data.get('subject')
    name = data.get('name')
    completed = data.get('completed')
    
    topics = load_topics()
    for t in topics:
        if t.get('subject') == subject and t.get('name') == name:
            t['done'] = completed
            break
    save_topics(topics)
    return jsonify({"message": "Task updated"})

if __name__ == '__main__':
    app.run(debug=True)