"""项目根目录执行：uv run python migrations/create_inventory_logs.py。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.db.mysql import connect_database


def create_inventory_logs():
    sql = Path(__file__).with_name("001_create_inventory_logs.sql").read_text(encoding="utf-8")
    with connect_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            cursor.execute("SHOW CREATE TABLE inventory_logs")
            print(cursor.fetchone()[1])
        connection.commit()


if __name__ == "__main__":
    create_inventory_logs()
