# 创建、管理 RabbitMQ 连接和 Channel
import pika

# 获取 RabbitMQ 连接
def get_rabbitmq_connection() -> pika.BlockingConnection:

    # 1、设置 RabbitMQ 身份认证信息
    credentials = pika.PlainCredentials(
        username="admin",
        password="admin123"
    )

    # 2、设置 RabbitMQ 连接参数
    parameters = pika.ConnectionParameters(
        host="localhost",
        port=5672,
        virtual_host="/",
        credentials=credentials
    )

    # 3、建立 RabbitMQ 连接
    connection = pika.BlockingConnection(parameters)

    return connection