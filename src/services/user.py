from pymysql import Connection
from pymysql.cursors import DictCursor
from src.core.business_exceptions import UnauthorizedException, UserNotFoundException
from src.schemas.user import GetUserResponse, GetUserlistRequest, PageResponse, UpdateUserStatusRequest

# 获取用户信息的服务
def get_user_info(user_id: int, connection: Connection) -> GetUserResponse:
    # 1、根据当前登录用户的 id 查询用户信息
    with connection.cursor(DictCursor) as cursor:
        cursor.execute(
            "SELECT id, username, role, status FROM users WHERE id = %s",
            (user_id,),
        )
        user = cursor.fetchone()

    # 2、判断用户是否存在（Token 还没过期，用户也可能已经被删除了）
    if user is None:
        raise UnauthorizedException()

    # 3、返回用户信息
    return GetUserResponse(
        id=user["id"],
        username=user["username"],
        role=user["role"],
        status=user["status"],
    )


# 获取用户列表服务
def get_user_list(payload: GetUserlistRequest, connection: Connection) -> PageResponse[GetUserResponse]:
    # 1、计算要跳过多少条数据（比如每页 10 条，第 2 页就跳过前 10 条）
    offset = (payload.page - 1) * payload.page_size

    with connection.cursor(DictCursor) as cursor:
        # 2、查询用户总数，前端用来显示一共有多少页
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        total = cursor.fetchone()["total"]

        # 3、查询当前页的用户，按 id 排序，保证每次查询的顺序一致
        # 只查要返回的字段，不把密码哈希查出来
        cursor.execute(
            "SELECT id, username, role, status FROM users ORDER BY id LIMIT %s OFFSET %s",
            (payload.page_size, offset),
        )
        users = cursor.fetchall()

    # 4、把查询结果转成用户信息列表，没有查到用户时就是空列表
    items = [GetUserResponse(**user) for user in users]

    # 5、返回分页结果，总页数需要向上取整（比如 11 条数据，每页 10 条就是 2 页）
    return PageResponse[GetUserResponse](
        total=total,
        page=payload.page,
        page_size=payload.page_size,
        total_pages=(total + payload.page_size - 1) // payload.page_size,
        items=items,
    )


# 修改用户状态服务
def change_user_status(
        user_id: int, payload: UpdateUserStatusRequest, connection: Connection,
) -> GetUserResponse:
    try:
        with connection.cursor(DictCursor) as cursor:
            # 1、查询用户并锁住这条记录，防止修改时用户又被删除了
            cursor.execute(
                "SELECT id, username, role, status FROM users WHERE id = %s FOR UPDATE",
                (user_id,),
            )
            user = cursor.fetchone()
            if user is None:
                raise UserNotFoundException()

            # 2、更新状态，重复设置相同的状态也算成功
            cursor.execute(
                "UPDATE users SET status = %s WHERE id = %s",
                (payload.status, user_id),
            )
            user["status"] = payload.status
            result = GetUserResponse(**user)
        # 3、提交修改，出错时回滚
        connection.commit()
    except Exception:
        connection.rollback()
        raise

    # 4、返回修改后的用户信息
    return result
