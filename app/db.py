import os 
import mysql.connector
from mysql.connector.constants import ClientFlag
from collections import namedtuple 
from dotenv import load_dotenv 


load_dotenv()



Result = namedtuple("Result" , "rows rowcount , lastrowid")
# I used namedtuple because my function returns three values. It lets me access them by name, like result.rows, so the code is easy to read


def run_query(sql , params=()):
    conn = mysql.connector.connect(
        host= os.getenv("DB_HOST"),
        port= os.getenv("DB_PORT"),
        user= os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        autocommit= True,
        client_flags=[ClientFlag.FOUND_ROWS],
    )
    # Same price dobara PUT kiya to MySQL bolta "0 rows affected".
    # Flag lagane se wahi jawab 1 aata hai, kyunki item mila to sahi. Isliye rowcount == 0 wala if nahi chalta aur galat 404 nahi aata.
    
    cursor = conn.cursor(dictionary=True)

    cursor.execute(sql , params)

    if cursor.with_rows : 
        rows = cursor.fetchall()
    else:
        rows = []

    result = Result(rows , cursor.rowcount , cursor.lastrowid)



    conn.close()

    return result 
