import bcrypt
import secrets
import string
import logging
from cryptography.fernet import Fernet
from app.config.config import settings

# ==========================================
# Password Hashing
# ==========================================

def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def generate_random_password(length: int = 12) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))

# ==========================================
# Data Encryption
# ==========================================
try:
    _cipher = Fernet(settings.ENCRYPTION_KEY.encode())
except (AttributeError, ValueError) as e:
    logging.error(f"FATAL: ENCRYPTION_KEY not set or invalid. Data encryption will fail. Error: {e}")
    _cipher = None

def encrypt_value(value: str) -> str:
    """Encrypts a sensitive string (like an API key)."""
    if not value:
        return None
    if not _cipher:
        raise ValueError("Encryption key is not configured. Cannot encrypt value.")
    
    try:
        return _cipher.encrypt(value.encode()).decode()
    except Exception as e:
        logging.error(f"Failed to encrypt value: {e}")
        raise ValueError("Value encryption failed.")

def decrypt_value(encrypted_value: str) -> str:
    """Decrypts a sensitive string back to plaintext."""
    if not encrypted_value:
        return None
    if not _cipher:
        raise ValueError("Encryption key is not configured. Cannot decrypt value.")
        
    try:
        return _cipher.decrypt(encrypted_value.encode()).decode()
    except Exception as e:
        logging.error(f"Failed to decrypt value: {e}")
        raise ValueError("Value decryption failed. Check key or data integrity.")