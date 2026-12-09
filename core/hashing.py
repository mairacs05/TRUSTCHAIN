import hashlib
import hmac


def calculate_sha256(file_bytes: bytes) -> str:
    """Generate the SHA-256 fingerprint of a file."""
    return hashlib.sha256(file_bytes).hexdigest()


def verify_integrity(file_bytes: bytes, expected_hash: str) -> bool:
    """Compare a file against its trusted reference hash."""
    actual_hash = calculate_sha256(file_bytes)
    return hmac.compare_digest(
        actual_hash, expected_hash.strip().lower()
    )