# 库存日志增量建表

项目没有 Alembic 等迁移框架：`src/db/mysql.py` 启动时初始化 users，
`tests/seed_products.py` 创建 products。本目录使用独立 SQL 做增量建表。

在项目根目录执行（使用项目 `.env` 的数据库连接）：

```powershell
uv run python migrations/create_inventory_logs.py
```

已有数据库可以直接运行；新数据库须先按原有流程创建 users、商品分类和
products，再运行此脚本。不需要重新初始化数据库或重新填充已有商品。
也可以在目标数据库直接执行 `001_create_inventory_logs.sql`。

适用于项目的 MySQL 8.4（CHECK 的强制执行需要 MySQL 8.0.16 及以上）。
两列外键与现有主键一致，使用 BIGINT UNSIGNED；字符集和排序规则与已核实的
products、users 表默认值一致。外键 RESTRICT 阻止删除被日志引用的商品或用户。
operator_id 只保证用户存在；本次不实现管理员身份校验或库存调整业务。

脚本只创建缺失的 inventory_logs 表，不更新 products.stock 或任何现有记录。
重复运行不会重建表；IF NOT EXISTS 不会修复已有同名表的结构，运行后会输出
SHOW CREATE TABLE 供核对。MySQL DDL 会隐式提交，不能依赖事务回滚建表。
