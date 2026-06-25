
import re, bcrypt

def validate_password(password):
    return bool(re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$', password))

def password_strength(password):
    score=0
    score += len(password)>=8
    score += bool(re.search(r'[A-Z]',password))
    score += bool(re.search(r'[a-z]',password))
    score += bool(re.search(r'\d',password))
    score += bool(re.search(r'[^A-Za-z0-9]',password))
    return "strong" if score==5 else "medium" if score>=3 else "weak"

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode(), hashed.encode())
