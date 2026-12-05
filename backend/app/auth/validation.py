from .errors import AuthError


def credentials(payload: object) -> tuple[str, str]:
    if not isinstance(payload, dict):
        raise AuthError("validation_failed")
    fields = sorted(set(payload) - {"email", "password"})
    email, password = payload.get("email"), payload.get("password")
    if isinstance(email, str):
        email = email.strip(" ").lower() if email.isascii() else email
    if (
        not isinstance(email, str)
        or not email.isascii()
        or not 3 <= len(email) <= 254
        or email.count("@") != 1
        or not all(email.split("@"))
        or any(ord(c) <= 32 or ord(c) == 127 for c in email)
    ):
        fields.append("email")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        fields.append("password")
    if fields:
        raise AuthError("validation_failed", fields)
    return email, password
