
from cryptography.fernet import Fernet
from pathlib import Path

KEY_FILE = Path(__file__).parent.parent/"data"/"secret.key"

if not KEY_FILE.exists():
    KEY_FILE.write_bytes(Fernet.generate_key())

cipher = Fernet(KEY_FILE.read_bytes())

def encrypt_text(text):
    return cipher.encrypt(text.encode()).decode()

def decrypt_text(text):
    return cipher.decrypt(text.encode()).decode()
