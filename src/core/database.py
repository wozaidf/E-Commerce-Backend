import os

import pymysql
from dotenv import load_dotenv

load_dotenv()


def connect_database():
    """本地连接映射端口；Compose 通过 MYSQL_HOST=mysql 连接数据库。"""
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", os.getenv("MYSQL_HOST_PORT", "3307"))),
        user=os.getenv("MYSQL_USER", "ecommerce"),
        password=os.environ["MYSQL_PASSWORD"],
        database=os.getenv("MYSQL_DATABASE", "ecommerce"),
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
                    role ENUM('customer', 'admin') NOT NULL DEFAULT 'customer'
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
        connection.commit()

# 获取数据库连接的生成器
def get_connection():
    connection = connect_database()
    try:
        yield connection
    finally:
        connection.close()
