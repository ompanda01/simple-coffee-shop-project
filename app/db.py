
import json
import time
from typing import NamedTuple

from loguru import logger
from mysql.connector import pooling
from mysql.connector.constants import ClientFlag

from app.settings import settings

MAX_LOGGED_ROWS = 6
_pool: pooling.MySQLConnectionPool | None = None


class QueryResult(NamedTuple):
    rows: list[dict]  # rows from a SELECT, as {"column": value} dicts
    rowcount: int  # rows matched by an UPDATE / DELETE
    lastrowid: int | None  # id of the row an INSERT created


def open_pool() -> None:
    """Called once when the app starts (see lifespan in main.py)."""
    global _pool
    # shortcut: this pool raises PoolError instead of waiting when all connections are busy;
    # fine for a demo, raise db_pool_size (max 32) or add a retry when traffic grows.
    _pool = pooling.MySQLConnectionPool(
        pool_name="brewhaven",
        pool_size=settings.db_pool_size,
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        autocommit=True,  # each statement is saved immediately; no manual commit()
        # Make UPDATE report rows *matched*, not rows *changed*. Without this, saving the
        # same values twice reports 0 rows and our "not found" check would wrongly fire.
        client_flags=[ClientFlag.FOUND_ROWS],
    )
    logger.info(f"db pool ready: {settings.db_user}@{settings.db_host}:{settings.db_port}/{settings.db_name}")


def run_query(sql: str, params: tuple | list = ()) -> QueryResult:
    """Run one SQL statement. Values always go in `params` (as %s placeholders), never into the
    SQL string itself: the driver escapes them, which is what prevents SQL injection."""
    logger.info(f"sql      {sql}  params={tuple(params)}")
    start = time.perf_counter()
    conn = _pool.get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall() if cursor.with_rows else []
        ms = (time.perf_counter() - start) * 1000

        if cursor.with_rows:
            preview = json.dumps(rows[:MAX_LOGGED_ROWS], default=str)  # default=str: Decimal, datetime
            more = f" ... +{len(rows) - MAX_LOGGED_ROWS} more" if len(rows) > MAX_LOGGED_ROWS else ""
            logger.info(f"result   {len(rows)} rows in {ms:.1f}ms  {preview}{more}")
        else:
            logger.info(f"result   {cursor.rowcount} rows affected, lastrowid={cursor.lastrowid} in {ms:.1f}ms")

        return QueryResult(rows, cursor.rowcount, cursor.lastrowid)
    finally:
        conn.close()  # for a pooled connection this means "give it back to the pool"
