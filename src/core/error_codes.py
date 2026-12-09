from enum import IntEnum

# 定义业务错误码（发生了什么错误？）
class ErrorCode(IntEnum):

    # 成功
    SUCCESS = 0  # 请求处理成功

    # 系统公共异常
    BAD_REQUEST = 10001  # 请求不合法或不符合业务要求
    VALIDATION_ERROR = 10002  # 请求参数校验失败
    INTERNAL_ERROR = 10003  # 服务器内部处理异常
    RATE_LIMIT = 10004  # 请求过于频繁，触发限流
    HTTP_ERROR = 10005  # HTTP 请求处理异常

    # 用户及权限异常
    USER_NOT_FOUND = 20001  # 用户不存在
    USER_ALREADY_EXISTS = 20002  # 用户已存在，不能重复创建
    INVALID_CREDENTIALS = 20003  # 登录凭据无效，如用户名或密码错误
    TOKEN_EXPIRED = 20004  # 身份认证令牌已过期
    UNAUTHORIZED = 20005  # 未通过身份认证，需要登录或重新认证
    FORBIDDEN = 20006  # 当前用户无权执行该操作

    # 商品异常
    PRODUCT_NOT_FOUND = 30001  # 商品不存在
    PRODUCT_UNAVAILABLE = 30002  # 商品当前不可购买，如已下架或被禁用
    CATEGORY_NOT_FOUND = 30003  # 商品分类不存在
    CATEGORY_ALREADY_EXISTS = 30004  # 同一父分类下名称重复

    INVALID_CATEGORY_HIERARCHY = 30006  # 分类父级关系形成循环
    PRODUCT_DETAIL_BUSY = 30007  # 商品详情查询等待超时

    # 库存异常
    INVENTORY_NOT_FOUND = 40001  # 商品对应的库存记录不存在
    INVALID_QUANTITY = 40002  # 操作数量不符合要求，如购买数量小于等于零
    INSUFFICIENT_STOCK = 40003  # 可用库存不足，无法满足所需数量

    # 订单异常
    ORDER_NOT_FOUND = 50001  # 订单不存在
    DUPLICATE_ORDER = 50002  # 重复提交订单
    INVALID_ORDER_STATUS = 50003  # 订单当前状态不允许执行该操作

    # 秒杀异常
    SECKILL_NOT_STARTED = 60001  # 秒杀活动尚未开始
    SECKILL_ENDED = 60002  # 秒杀活动已结束
    SECKILL_SOLD_OUT = 60003  # 秒杀商品库存已售罄
    REPEATED_PURCHASE = 60004  # 已参与购买，不允许重复购买

    # 支付异常
    PAYMENT_FAILED = 70001  # 支付处理失败
    ORDER_ALREADY_PAID = 70002  # 订单已支付，不能重复支付

    # token
    ACCESS_TOKEN_EXPIRED = 80001
    REFRESH_TOKEN_EXPIRED = 80002
    INVALID_TOKEN = 80003

    # redis 锁异常
    LOCK_ACQUISITION_TIMEOUT = 90001  # 获取互斥锁超

    NOT_ON_SALE = 90002 # 商品没有上架