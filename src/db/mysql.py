import pymysql
from src.core.config import settings


def connect_database():
    """本地连接映射端口；Compose 通过 MYSQL_HOST=mysql 连接数据库。"""
    return pymysql.connect(
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT if settings.MYSQL_PORT is not None else settings.MYSQL_HOST_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DATABASE,
        charset="utf8mb4",
        connect_timeout=10,
        autocommit=False,
    )


def init_database():
    """启动时初始化用户表，已有表和数据保持不变。"""
    with connect_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(100) COLLATE utf8mb4_0900_as_cs NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    role ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
                    status TINYINT NOT NULL DEFAULT 1
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            # 旧表不会因为 CREATE TABLE IF NOT EXISTS 自动增加字段，这里补上状态字段
            cursor.execute("SHOW COLUMNS FROM users LIKE 'status'")
            if cursor.fetchone() is None:
                cursor.execute("ALTER TABLE users ADD COLUMN status TINYINT NOT NULL DEFAULT 1")
        connection.commit()

# 获取数据库连接的生成器
def get_connection():
    connection = connect_database()
    try:
        yield connection # yield connection 就已经将数据库连接对象交给 FastAPI 了
    finally:
        connection.close()
