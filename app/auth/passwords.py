"""The password rule, shared by signup and the seed command."""

MIN_PASSWORD_LENGTH = 12
# bcrypt ignores everything after this
MAX_PASSWORD_BYTES = 72
SPECIAL_CHARACTERS = "!@#$%^&*()-_=+[]{}|;:,.<>?"
PASSWORD_RULE = (
    f"Password must be at least {MIN_PASSWORD_LENGTH} characters and contain "
    "at least 1 uppercase, 1 digit, and 1 special character, "
    f"and at most {MAX_PASSWORD_BYTES} bytes"
)


def is_strong_password(password: str) -> bool:
    return (
        len(password) >= MIN_PASSWORD_LENGTH
        and len(password.encode()) <= MAX_PASSWORD_BYTES
        and any(c.isupper() for c in password)
        and any(c.isdigit() for c in password)
        and any(c in SPECIAL_CHARACTERS for c in password)
    )
