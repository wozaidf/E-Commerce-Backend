from datetime import timedelta
from pymysql import Connection, IntegrityError
from pymysql.cursors import DictCursor
from src.core.business_exceptions import UserAlreadyExistsException, InvalidCredentialsException,InvalidTokenException
from src.core.security import password_hasher, create_access_token, create_refresh_token, verify_token
from src.schemas.auth import RegisteredUser, RegisterRequest, LoginRequest, LoginResponse, RefreshResponse, \
    RefreshRequest, LogoutRequest, LogoutResponse
from src.core.config import settings
from src.db.redis import redis_client
import hashlib
from redis.exceptions import WatchError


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
    # 生成 refresh_token_
    refresh_token_ = create_refresh_token(
        data={"sub": str(user["id"])}
    )

    # 5、存入redis
    expires_delta = timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    token_hash = hashlib.sha256(
        refresh_token_.encode()
    ).hexdigest()
    redis_client.setex(
        name=f"refresh:{token_hash}",
        value=str(user["id"]),
        time=int(expires_delta.total_seconds()),
    )

    # 6. 返回登录结果
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token_,
        token_type="bearer",
    )


def refresh_token(payload: RefreshRequest) -> RefreshResponse:
    old_refresh_token = payload.refresh_token
    # 1. 验证刷新令牌
    data = verify_token(old_refresh_token, "refresh")

    # 2. 获取用户 ID
    user_id = data["sub"]

    # 3. 计算旧 Refresh Token 的 Redis Key
    old_token_hash = hashlib.sha256(
        old_refresh_token.encode()
    ).hexdigest()

    old_key = f"refresh:{old_token_hash}"

    # 4. 验证 Redis 记录并原子轮换令牌
    try:
        with redis_client.pipeline() as pipe:

            pipe.watch(old_key)

            stored_user_id = pipe.get(old_key)

            if stored_user_id != str(user_id):
                print("Redis令牌验证失败")
                raise InvalidTokenException()

            # 生成两个新 Token
            new_access_token = create_access_token({"sub": str(user_id)})
            new_refresh_token = create_refresh_token({"sub": str(user_id)})

            new_token_hash = hashlib.sha256(
                new_refresh_token.encode()
            ).hexdigest()

            new_key = f"refresh:{new_token_hash}"

            # 开启 Redis 事务
            pipe.multi()

            # 删除旧令牌
            pipe.delete(old_key)

            # 存储新令牌
            pipe.set(
                name=new_key,
                value=str(user_id),
                ex=timedelta(days=7)
            )

            # 执行事务
            pipe.execute()

    except WatchError:
        raise InvalidTokenException()

    # 5. 返回新令牌
    return RefreshResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        # expires_in=1800 # 方便前端实现主动刷新机制，但是这里采用后端自动刷新
    )


# 用户退出登录服务
def logout_user(payload: LogoutRequest, user_id: str) -> LogoutResponse:
    # 1. 验证刷新令牌
    data = verify_token(payload.refresh_token, "refresh")

    # 2. 判断是不是当前用户自己的令牌
    if data["sub"] != str(user_id):
        raise InvalidTokenException()

    # 3. 对 refresh_token 做哈希，拼出登录时存入 Redis 的 Key
    token_hash = hashlib.sha256(payload.refresh_token.encode()).hexdigest()
    key = f"refresh:{token_hash}"

    # 4. 检查 Redis 中的刷新令牌，然后删除
    # 为啥用事务：防止退出登录的同时，刷新接口又用这个令牌生成了新令牌
    try:
        with redis_client.pipeline() as pipe:
            pipe.watch(key)
            if pipe.get(key) != str(user_id):
                raise InvalidTokenException()
            # 开启 Redis 事务
            pipe.multi()
            # 删除刷新令牌，之后就不能再用它刷新 access_token 了
            pipe.delete(key)
            # 执行事务
            pipe.execute()
    except WatchError as exc:
        raise InvalidTokenException() from exc

    # 5. 返回退出登录的结果
    # 这里只删除 refresh_token，access_token 在过期之前仍然可以使用
    return LogoutResponse(revoked=True)
