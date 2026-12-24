from collections import namedtuple
import mysql.connector
from mysql.connector.constants import ClientFlag 
import os

Result = namedtuple("Result", "rows rowcount lastrowid")


def run_query(sql, params=()):
    # 1. database se judo
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        autocommit=True,
        client_flags=[ClientFlag.FOUND_ROWS]

        # client_flags isiliye likha jata hai ek error se banch ne ke liye jab already ek item id 
        # mein 150 ruppee hoga toh ek user jan  buch kar phir se agar 150 lik de 
        # to yaha per rowcount=1 rehegha error nehi ayegha


        # agar client_flags ko nikal diya jaye to ye put per same wohi chiiz dobara lik ne se error ata hain.

    )

    # 2. query chalao
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)

    # 3. result lo
    if cursor.with_rows :
        rows = cursor.fetchall()
    else:
        rows = []

    result = Result(rows, cursor.rowcount, cursor.lastrowid)

    # 4. band kar
    conn.close()

    # 5. wapas do
    return result
