from redis import Redis
from src.core.config import settings

redis_client = Redis(
    host=settings.REDIS_HOST,  # Redis 服务地址
    port=settings.REDIS_PORT,  # Redis 服务端口
    db=0,  # 使用编号为 0 的逻辑数据库
    decode_responses=True  # 将返回的字节数据自动转换为字符串
)

def get_redis():
    return redis_client     # 每次返回已有对象