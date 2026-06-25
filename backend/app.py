
from flask import Flask, request, jsonify, send_from_directory
from pathlib import Path
from auth import validate_password, password_strength, hash_password, verify_password
from storage import load_users, save_users
from sessions import create_session, validate_session, destroy_session, get_remaining_time
from encryption import encrypt_text, decrypt_text
from datetime import datetime
import uuid, time
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
LOCK_DURATION = 300
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

@app.get("/")
def serve_frontend():
    return send_from_directory(FRONTEND_DIR, "index.html")

def auth_user():
    token = request.headers.get("X-Session-Token")
    if not token:
        return None, None
    user = validate_session(token)
    return user, token

@app.post("/api/password-strength")
def strength():
    return jsonify({"strength": password_strength(request.json.get("password",""))})

@app.post("/api/register")
def register():
    data = request.json
    username = data.get("username","").strip()

    if not username.replace("_","").isalnum():
        return jsonify({"error":"Username may contain letters, numbers, and underscores only."}),400

    users = load_users()
    if username in users:
        return jsonify({"error":"Username already exists."}),400

    password = data.get("password","")
    if not validate_password(password):
        return jsonify({"error":"Password does not meet requirements."}),400

    users[username] = {
        "password_hash": hash_password(password),
        "failed_attempts": 0,
        "locked_until": 0,
        "notes": []
    }
    save_users(users)
    return jsonify({"message":"Registration successful!"})

@app.post("/api/login")
def login():
    data = request.json
    username = data.get("username","")
    password = data.get("password","")

    users = load_users()
    if username not in users:
        return jsonify({"error":"Invalid credentials."}),401

    user = users[username]

    if time.time() < user["locked_until"]:
        return jsonify({
            "locked":True,
            "remaining":int(user["locked_until"]-time.time())
        }),403

    if not verify_password(password,user["password_hash"]):
        user["failed_attempts"] += 1

        if user["failed_attempts"] >= 3:
            user["locked_until"] = time.time()+LOCK_DURATION
            save_users(users)
            return jsonify({"locked":True,"remaining":LOCK_DURATION}),403

        save_users(users)
        return jsonify({"error":f"Invalid credentials. Attempts left: {3-user['failed_attempts']}"}),401

    user["failed_attempts"] = 0
    user["locked_until"] = 0
    save_users(users)

    token = create_session(username)
    return jsonify({
        "message":"Login successful!",
        "token":token,
        "username":username
    })

@app.post("/api/logout")
def logout():
    token = request.headers.get("X-Session-Token")
    if token:
        destroy_session(token)
    return jsonify({"message":"Logged out"})

@app.get("/api/session/ping")
def ping():
    token = request.headers.get("X-Session-Token")
    user = validate_session(token) if token else None
    if not user:
        return jsonify({"timeout":True}),401
    return jsonify({"remaining":get_remaining_time(token)})

@app.get("/api/notes")
def get_notes():
    user,_ = auth_user()
    if not user:
        return jsonify({"timeout":True}),401

    users = load_users()
    notes = []
    for n in users[user]["notes"]:
        notes.append({
            "id":n["id"],
            "title":n["title"],
            "content":decrypt_text(n["content"]),
            "created_at":n["created_at"]
        })
    return jsonify({"notes":notes})

@app.post("/api/notes")
def add_note():
    user,_ = auth_user()
    if not user:
        return jsonify({"timeout":True}),401

    data = request.json
    users = load_users()

    users[user]["notes"].append({
        "id":str(uuid.uuid4()),
        "title":data["title"].strip(),
        "content":encrypt_text(data["content"]),
        "created_at":datetime.utcnow().isoformat()
    })

    save_users(users)
    return jsonify({"message":"Note added."})

@app.delete("/api/notes/<note_id>")
def delete_note(note_id):
    user,_ = auth_user()
    if not user:
        return jsonify({"timeout":True}),401

    users = load_users()
    users[user]["notes"] = [n for n in users[user]["notes"] if n["id"] != note_id]
    save_users(users)
    return jsonify({"message":"Deleted"})

@app.get("/api/notes/search")
def search_notes():
    user,_ = auth_user()
    if not user:
        return jsonify({"timeout":True}),401

    q = request.args.get("q","").lower()
    users = load_users()
    results = []

    for n in users[user]["notes"]:
        if q in n["title"].lower():
            results.append({
                "id":n["id"],
                "title":n["title"],
                "content":decrypt_text(n["content"]),
                "created_at":n["created_at"]
            })

    return jsonify({"notes":results})

@app.get("/api/notes/export")
def export_notes():
    user,_ = auth_user()
    if not user:
        return jsonify({"timeout":True}),401

    users = load_users()
    return jsonify({
        "username":user,
        "exported_at":datetime.utcnow().isoformat(),
        "notes":users[user]["notes"]
    })

if __name__ == "__main__":
    app.run(debug=True)
