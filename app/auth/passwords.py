"""The password rule, shared by signup and the seed command."""

MIN_PASSWORD_LENGTH = 12
SPECIAL_CHARACTERS = "!@#$%^&*()-_=+[]{}|;:,.<>?"
PASSWORD_RULE = (
    f"Password must be at least {MIN_PASSWORD_LENGTH} characters and contain "
    "at least 1 uppercase, 1 digit, and 1 special character"
)


def is_strong_password(password: str) -> bool:
    return (
        len(password) >= MIN_PASSWORD_LENGTH
        and any(c.isupper() for c in password)
        and any(c.isdigit() for c in password)
        and any(c in SPECIAL_CHARACTERS for c in password)
    )
