from werkzeug.security import generate_password_hash, check_password_hash

from repositories.user_repository import create_user, get_user_by_identity


def register_user(username, email, password):
    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3:
        return None, "Имя пользователя должно содержать не менее 3 символов."

    if "@" not in email:
        return None, "Введите корректный адрес электронной почты."

    if len(password) < 8:
        return None, "Пароль должен содержать не менее 8 символов."

    password_hash = generate_password_hash(password)

    try:
        user_id = create_user(username, email, password_hash)
        return user_id, None
    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            return None, "Такое имя пользователя или электронная почта уже заняты."
        raise


def authenticate_user(identity, password):
    identity = identity.strip().lower()

    user = get_user_by_identity(identity)

    if user and check_password_hash(user["password_hash"], password):
        return user

    return None