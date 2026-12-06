"""Symmetric encryption at rest for biometric face embeddings."""

import base64
import hashlib
import numpy as np
from cryptography.fernet import Fernet
from app.config import get_settings


def _get_fernet() -> Fernet:
    """Build a Fernet instance from the configured biometric encryption key."""
    raw_key = get_settings().BIOMETRIC_ENCRYPTION_KEY.encode("utf-8")
    try:
        # Validate if already a valid 32-byte urlsafe base64 Fernet key
        Fernet(raw_key)
        return Fernet(raw_key)
    except Exception:
        # Deterministically derive a valid 32-byte urlsafe base64 key
        digest = hashlib.sha256(raw_key).digest()
        derived_key = base64.urlsafe_b64encode(digest)
        return Fernet(derived_key)


def encrypt_embedding(embedding: np.ndarray) -> bytes:
    """Serialize a float32 numpy embedding and encrypt it with Fernet."""
    vec = np.asarray(embedding, dtype=np.float32)
    raw_bytes = vec.tobytes()
    return _get_fernet().encrypt(raw_bytes)


def decrypt_embedding(encrypted_data: bytes) -> np.ndarray:
    """Decrypt a Fernet-encrypted biometric embedding back to float32 numpy array."""
    raw_bytes = _get_fernet().decrypt(encrypted_data)
    return np.frombuffer(raw_bytes, dtype=np.float32).copy()
