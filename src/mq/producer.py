# 向 RabbitMQ 发送消息

import json
import pika

from src.mq.connection import get_rabbitmq_connection
from src.mq.queues import (
    ORDER_DELAY_QUEUE,
    declare_order_queues
)


# 发送订单超时消息
def publish_order_timeout(order_id: int, user_id: int) -> None:
    # 1、获取 RabbitMQ 连接
    connection = get_rabbitmq_connection()

    try:
        # 2、创建通信信道
        channel = connection.channel()

        # 3、声明订单相关队列和交换机
        declare_order_queues(channel)

        # 4、构建订单超时消息
        message = {
            "order_id": order_id,
            "user_id:":user_id
        }

        # 5、开启生产者消息确认机制
        channel.confirm_delivery()

        # 6、将消息发送至订单延迟队列
        channel.basic_publish(
            exchange="",                    # 默认的交换器
            routing_key=ORDER_DELAY_QUEUE,  # 路由默认绑定的是目标队列的名称
            body=json.dumps(message),
            properties=pika.BasicProperties(
                delivery_mode=2,
                content_type="application/json"
            ),
            mandatory=True
        )

        print(f"订单超时消息发送成功：{order_id}")

    finally:
        # 7、关闭 RabbitMQ 连接
        if connection.is_open:
            connection.close()


# 测试生产者
if __name__ == "__main__":
    publish_order_timeout(1001)
