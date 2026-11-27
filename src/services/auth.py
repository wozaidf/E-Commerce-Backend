from pymysql import Connection, IntegrityError

from src.core.exceptions import UserAlreadyExistsException
from src.core.security import password_hasher
from src.schemas.auth import RegisteredUser, RegisterRequest

# 用户注册服务
def register_user(payload: RegisterRequest, connection: Connection) -> RegisteredUser:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM users WHERE username = %s", (payload.username,))
        if cursor.fetchone():
            raise UserAlreadyExistsException()

    password_hash = password_hasher.hash(payload.password.get_secret_value())
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'customer')",
                (payload.username, password_hash),
            )
            user_id = cursor.lastrowid
        connection.commit()
    except IntegrityError as exc:
        connection.rollback()
        # MySQL 1062：唯一约束同时防止并发重复注册。
        if exc.args[0] == 1062:
            raise UserAlreadyExistsException() from exc
        raise
    except Exception:
        connection.rollback()
        raise

    return RegisteredUser(id=user_id, username=payload.username)
