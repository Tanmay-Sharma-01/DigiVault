
import uuid, time
from storage import load_sessions, save_sessions

TIMEOUT=120

def create_session(username):
    sessions=load_sessions()
    token=str(uuid.uuid4())
    sessions[token]={"username":username,"last_active":time.time()}
    save_sessions(sessions)
    return token

def validate_session(token):
    sessions=load_sessions()
    if token not in sessions:
        return None

    elapsed=time.time()-sessions[token]["last_active"]
    if elapsed>TIMEOUT:
        del sessions[token]
        save_sessions(sessions)
        return None

    sessions[token]["last_active"]=time.time()
    save_sessions(sessions)
    return sessions[token]["username"]

def get_remaining_time(token):
    sessions=load_sessions()
    if token not in sessions:
        return 0
    elapsed=time.time()-sessions[token]["last_active"]
    return max(0, int(TIMEOUT-elapsed))

def destroy_session(token):
    sessions=load_sessions()
    sessions.pop(token,None)
    save_sessions(sessions)
