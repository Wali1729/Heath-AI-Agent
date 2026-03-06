## Backend dependencies notes

- **bcrypt pinned version**: `bcrypt==4.3.0` is pinned in `backend/requirements.txt` to ensure compatibility with `passlib[bcrypt]` and avoid the `ValueError: password cannot be longer than 72 bytes` error triggered from `passlib.handlers.bcrypt.detect_wrap_bug` when used with newer `bcrypt` versions.
- **Password hashing behavior**: Passwords are hashed via `backend/app/core/security.py` using Passlib's `CryptContext` configured with the `bcrypt` scheme. The auth signup endpoint rejects passwords longer than 72 characters with a `400 Bad Request` to avoid ambiguous truncation while keeping behavior explicit for clients.

