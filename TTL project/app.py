from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)

DATA_FILE = "users.json"

# Load users
def load_users():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as file:
        return json.load(file)

# Save users
def save_users(users):
    with open(DATA_FILE, "w") as file:
        json.dump(users, file, indent=4)

# ---------------- REGISTER ----------------
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    hours = data.get("hours")

    users = load_users()

    # Check if user exists
    for user in users:
        if user["email"] == email:
            return jsonify({"message": "Email already exists"}), 400

    # Hash password
    hashed_password = generate_password_hash(password)

    new_user = {
        "name": name,
        "email": email,
        "password": hashed_password,
        "hours": hours
    }

    users.append(new_user)
    save_users(users)

    return jsonify({"message": "Registration successful"}), 200


# ---------------- LOGIN ----------------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    users = load_users()

    for user in users:
        if user["email"] == email:
            if check_password_hash(user["password"], password):
                return jsonify({
                    "message": "Login successful",
                    "user": {
                        "name": user["name"],
                        "email": user["email"],
                        "hours": user["hours"]
                    }
                }), 200
            else:
                return jsonify({"message": "Wrong password"}), 401

    return jsonify({"message": "User not found"}), 404

# -------- TOPICS API --------
TOPIC_FILE = "topics.json"

def load_topics():
    try:
        with open(TOPIC_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save_topics(data):
    with open(TOPIC_FILE, "w") as f:
        json.dump(data, f, indent=4)

@app.route('/topics', methods=['GET'])
def get_topics():
    return jsonify(load_topics())

@app.route('/topics', methods=['POST'])
def add_topic():
    try:
        data = request.get_json()

        topic = data["topic"]   # IMPORTANT FIX

        topics = load_topics()
        topics.append(topic)

        save_topics(topics)

        return jsonify({"message": "Topic added successfully"})
    
    except Exception as e:
        print("ERROR:", e)   # 👈 This will show real error in terminal
        return jsonify({"message": "Server error"}), 500
    
# -------- UPDATE TOPICS --------
@app.route('/topics/update', methods=['POST'])
def update_topics():
    data = request.get_json()

    save_topics(data)

    return jsonify({"message": "Tasks rescheduled successfully"})
    
# -------- GENERATE SCHEDULE --------
@app.route('/generate_schedule', methods=['POST'])
def generate_schedule():
    data = request.get_json()
    hours = data.get('hours', 4)

    topics = load_topics()
    # Sort by deadline
    topics.sort(key=lambda x: x['deadline'])

    schedule = []
    day = 1
    remaining_hours = hours

    for topic in topics:
        topic_time = float(topic['time'])
        if remaining_hours >= topic_time:
            schedule.append({'day': day, 'topic': topic, 'type': 'study'})
            remaining_hours -= topic_time
            # Add break after topic
            schedule.append({'day': day, 'break': True, 'time': 10, 'type': 'break'})
        else:
            # Move to next day
            day += 1
            remaining_hours = hours
            schedule.append({'day': day, 'topic': topic, 'type': 'study'})
            remaining_hours -= topic_time
            schedule.append({'day': day, 'break': True, 'time': 10, 'type': 'break'})

    return jsonify(schedule)
    
# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)
