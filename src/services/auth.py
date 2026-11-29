from pymysql import Connection, IntegrityError
from pymysql.cursors import DictCursor
from src.core.business_exceptions import UserAlreadyExistsException,InvalidCredentialsException
from src.core.security import password_hasher,create_access_token, create_refresh_token
from src.schemas.auth import RegisteredUser, RegisterRequest, LoginRequest, LoginResponse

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

# 用户登录服务
def login_user(payload: LoginRequest, connection: Connection) -> LoginResponse:
    # 1. 查询用户
    with connection.cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, username, password_hash, role FROM users WHERE username = %s",
            (payload.username,),
        )
        user = cursor.fetchone()
        print(user)

    # 2. 判断用户是否存在
    if user is None:
        print("用户不存在")
        raise InvalidCredentialsException()

    # 3. 验证密码
    if not password_hasher.verify(
        payload.password.get_secret_value(),
        user["password_hash"],
    ):
        print("密码错误")
        raise InvalidCredentialsException()

    # 4. 生成 JWT_Token
    access_token = create_access_token(
        data={"sub": str(user["id"]), "role": user["role"]}
    )
    # 生成 refesh_token
    refresh_token = create_refresh_token(
        data={"sub": str(user["id"])}
    )

    # 5. 返回登录结果
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )