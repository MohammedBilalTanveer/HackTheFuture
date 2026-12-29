"""Optional review-link passcodes: salted scrypt hashes, compared in constant time.

A passcode is a second factor the owner shares through another channel (a call, a message).
The link alone then is not enough. It never travels in a URL and is never stored in clear.
"""

import hashlib
import hmac
import secrets

_N, _R, _P = 2**14, 8, 1  # ~16 MiB, tens of milliseconds per check


def hash_passcode(passcode: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(passcode.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_passcode(passcode: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    digest = hashlib.scrypt(
        passcode.encode(), salt=bytes.fromhex(salt_hex), n=_N, r=_R, p=_P, dklen=32
    )
    return hmac.compare_digest(digest, bytes.fromhex(digest_hex))
