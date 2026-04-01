from werkzeug.security import generate_password_hash, check_password_hash

from models.db import query_one, execute


def get_user_by_email(email: str):
    sql = "SELECT * FROM users WHERE email = %s"
    return query_one(sql, (email,))


def get_user_by_id(user_id: int):
    sql = "SELECT * FROM users WHERE id = %s"
    return query_one(sql, (user_id,))


def create_user(name: str, email: str, password: str):
    password_hash = generate_password_hash(password)
    sql = "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)"
    return execute(sql, (name, email, password_hash))


def verify_user_credentials(email: str, password: str):
    user = get_user_by_email(email)
    if not user:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user

