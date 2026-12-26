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
    # client_flags isiliye likha jata hai ek error se banch ne ke liye jab already ek item id 
    # mein 150 ruppee hoga toh ek user jan  buch kar phir se agar 150 lik de 
    # to yaha per rowcount=1 rehegha error nehi aye. 
    # agar client_flags ko nikal diya jaye to ye put per same wohi chiiz dobara lik ne se error ata hain.

    cursor = conn.cursor(dictionary=True)

    cursor.execute(sql , params)

    if cursor.with_rows : 
        rows = cursor.fetchall()
    else:
        rows = []

    result = Result(rows , cursor.rowcount , cursor.lastrowid)



    conn.close()

    return result 
