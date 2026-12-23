from collections import namedtuple
import mysql.connector
from mysql.connector.constants import ClientFlag
from app.settings import settings

Result = namedtuple("Result", "rows rowcount lastrowid")


def run_query(sql, params=()):
    # 1. database se judo
    conn = mysql.connector.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        autocommit=True,
        client_flags=[ClientFlag.FOUND_ROWS],
    )

    # 2. query chalao
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)

    # 3. result lo
    rows = cursor.fetchall() if cursor.with_rows else []
    result = Result(rows, cursor.rowcount, cursor.lastrowid)

    # 4. band karo
    conn.close()

    # 5. wapas do
    return result
