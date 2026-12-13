# 监听 RabbitMQ 并消费消息

import json
import logging

from contextlib import contextmanager

# 以下导入路径根据你的实际项目进行修改
from src.db.mysql import get_connection
from src.db.redis import get_redis
from src.services.orders import timeout_cancel_order_server

# 获取 RabbitMQ 连接
from src.mq.connection import get_rabbitmq_connection


logger = logging.getLogger(__name__)

# 将数据库连接生成器转换为上下文管理器
mysql_connection_context = contextmanager(get_connection)


# 订单取消消息消费回调函数
def cancel_order_callback(ch, method, properties, body):

    try:
        # 1、解析订单超时消息
        message = json.loads(body)

        # 2、获取订单 ID
        order_id = message["order_id"]

        # 3、获取 Redis 客户端
        redis_client = get_redis()

        # 4、获取 MySQL 数据库连接
        with mysql_connection_context() as connection:

            # 5、执行系统超时取消订单服务
            timeout_cancel_order_server(
                order_id=order_id,
                connection=connection,
                redis_client=redis_client
            )

        # 6、确认消息消费成功
        ch.basic_ack(
            delivery_tag=method.delivery_tag
        )

    except Exception:
        logger.exception("订单超时消息消费失败")
        raise


# 监听 RabbitMQ 消费队列
def start_consumer():

    # 1、获取 RabbitMQ 连接
    connection = get_rabbitmq_connection()

    try:
        # 2、创建 RabbitMQ 通道
        channel = connection.channel()

        # 3、设置消费者预取数量
        channel.basic_qos(prefetch_count=1)

        # 4、注册需要监听的消费队列及对应的回调函数
        channel.basic_consume(
            queue="order.timeout.queue",
            on_message_callback=cancel_order_callback,
            auto_ack=False
        )

        # 5、启动消费者，持续监听消费队列
        logger.info("订单超时消费者启动成功")

        channel.start_consuming()

    except KeyboardInterrupt:
        logger.info("订单超时消费者停止运行")

    except Exception:
        logger.exception("RabbitMQ 消费者运行异常")
        raise

    finally:
        # 6、关闭 RabbitMQ 连接
        if connection.is_open:
            connection.close()


# 启动消费者
if __name__ == "__main__":
    start_consumer()