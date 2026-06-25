
import json
from pathlib import Path

DATA = Path(__file__).parent.parent/"data"

def _file(name):
    return DATA/name

def read_json(name, default):
    f=_file(name)
    if not f.exists():
        f.write_text(json.dumps(default,indent=2))
    return json.loads(f.read_text())

def write_json(name,data):
    _file(name).write_text(json.dumps(data,indent=2))

def load_users():
    return read_json("users.json",{})

def save_users(data):
    write_json("users.json",data)

def load_sessions():
    return read_json("sessions.json",{})

def save_sessions(data):
    write_json("sessions.json",data)
