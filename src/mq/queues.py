# 声明延迟队列、死信交换机及消费队列

from pika.adapters.blocking_connection import BlockingChannel


# 订单延迟队列
ORDER_DELAY_QUEUE = "order_delay_queue"

# 订单取消队列
ORDER_CANCEL_QUEUE = "order_cancel_queue"

# 订单死信交换机
ORDER_DLX = "order_dlx"

# 订单取消路由键
ORDER_CANCEL_ROUTING_KEY = "order.cancel"

# 订单超时时间（30分钟，单位为毫秒）
ORDER_TIMEOUT_TTL = 30 * 60 * 1000


# 声明订单相关队列和交换机
def declare_order_queues(channel: BlockingChannel):

    # 1、声明死信交换机
    channel.exchange_declare(
        exchange=ORDER_DLX,
        exchange_type="direct",
        durable=True
    )

    # 2、声明订单取消队列
    channel.queue_declare(
        queue=ORDER_CANCEL_QUEUE,
        durable=True
    )

    # 3、绑定死信交换机与订单取消队列
    channel.queue_bind(
        exchange=ORDER_DLX,
        queue=ORDER_CANCEL_QUEUE,
        routing_key=ORDER_CANCEL_ROUTING_KEY
    )

    # 4、声明订单延迟队列
    channel.queue_declare(
        queue=ORDER_DELAY_QUEUE,
        durable=True,
        arguments={
            "x-message-ttl": ORDER_TIMEOUT_TTL,
            "x-dead-letter-exchange": ORDER_DLX,
            "x-dead-letter-routing-key": ORDER_CANCEL_ROUTING_KEY   # 指定死信交换器下次路由方向（订单取消队列）
        }
    )