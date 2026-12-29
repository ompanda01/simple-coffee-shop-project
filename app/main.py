
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
# iske bina port number per not found dikhayegha.

import time
from contextlib import asynccontextmanager
import mysql.connector
from fastapi import FastAPI, HTTPException, Request

from app import db
from app.schemas import Category, MenuItem, MenuItemIn, Size

from app import  rag
from app.schemas import AskIn , Category , MenuItem , MenuItemIn , Size , OrderIn

# adminpassword
from fastapi import FastAPI , HTTPException , Request , Depends 
from fastapi.security import APIKeyHeader
from app.settings import settings


COLUMNS = "id, name, category, price, size, is_vegan, caffeine_mg, created , in_stock"

# admin password layer
admin_header = APIKeyHeader(name="admin-password" , auto_error=True)
def check_admin(password = Depends(admin_header)):
    if password != settings.admin_password :
        raise HTTPException(
            status_code=401,
            detail="Admin password is wrong"
        )
    
@asynccontextmanager
async def lifespan(app: FastAPI):
    rag.build_index()  

    yield

app = FastAPI(title="Brew Haven API", lifespan=lifespan)

# html connect through backend.
STATIC = Path(__file__).parent / "static"
app.mount("/static" , StaticFiles(directory=STATIC),name="static")

@app.get("/" , include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")



@app.middleware("http")
async def call_response(request: Request , call_next):
    start = time.perf_counter()
    response = await  call_next(request)
    ms = (time.perf_counter() - start) * 1000 

    print(request.method , request.url.path,
    response.status_code , round(ms, 1) , "ms")

    return response
 

# status check database is ok or not. 
@app.get("/health")
def health():
    try:
        db.run_query("SELECT 1 AS ok ")
    except mysql.connector.Error as e :
        print("database error:", e)
        raise HTTPException(503, "Database unreachable")
    return {"status": "ok"}


@app.get("/menu", response_model=list[MenuItem])
def list_items(category: Category | None = None, size: Size | None = None, is_vegan: bool | None = None):
    
    sql = f"SELECT {COLUMNS} FROM menu_item WHERE 1=1"
    params = []
    if category is not None:
        sql += " AND category = %s"
        params.append(category)
    if size is not None:
        sql += " AND size = %s"
        params.append(size)
    if is_vegan is not None:
        sql += " AND is_vegan = %s"
        params.append(is_vegan)

    return db.run_query(sql + " ORDER BY id ASC", params).rows


@app.get("/menu/{item_id}", response_model=MenuItem)
def get_item(item_id: int):
    result = db.run_query(f"SELECT {COLUMNS} FROM menu_item WHERE id = %s", (item_id,))
    if result.rowcount == 0: 
        raise HTTPException(404, f"Menu item {item_id} not found")
    return result.rows[0]

# dependency for admin login password needed 
@app.post("/menu",response_model=MenuItem , status_code=201 , dependencies=[Depends(check_admin)])
def create_item(item: MenuItemIn):
    result = db.run_query(
        "INSERT INTO menu_item (name , category , price , size , is_vegan , caffeine_mg , in_stock)"
        "VALUES (%s , %s , %s , %s , %s , %s , %s)",

        (item.name , item.category , item.price , item.size , item.is_vegan , item.caffeine_mg , item.in_stock)
    )

    rag.build_index()

    return get_item(result.lastrowid)

# dependency for admin login password needed 
@app.put("/menu/{item_id}", response_model=MenuItem , dependencies=[Depends(check_admin)])
def update_item(item_id: int, item: MenuItemIn):
    result = db.run_query(
        "UPDATE menu_item SET name = %s, category = %s, price = %s, size = %s, "
        "is_vegan = %s, caffeine_mg = %s , in_stock = %s  WHERE id = %s",

        (item.name, item.category, item.price, item.size, item.is_vegan, item.caffeine_mg, item.in_stock  , item_id),
    )
    if result.rowcount == 0:
        raise HTTPException(404, f"Menu item {item_id} not found")

    # ye isiliye put aur post , dlt  mein lagaya gaya kyu ki agar mene in stock ko flase ki true jo b kuch kiya ai ko samajnnehi ayegha 
    rag.build_index()


    return get_item(item_id)


@app.delete("/menu/{item_id}" , status_code=201 , dependencies=[Depends(check_admin)])

def delete_item(item_id : int):
    result = db.run_query(
        "DELETE FROM menu_item WHERE id = %s",(item_id,))
    if result.rowcount == 0 : 
        raise HTTPException(404 , f"menu_item {item_id} not found")

    rag.build_index()


@app.post("/ask")
def ask(body : AskIn):
    return {"answer": rag.answer(body.question)}


# cart
@app.post("/orders" , status_code=201)
def create_order(order: OrderIn):
    bill = []
    total = 0

    for item_id in order.items:
        quantity = order.items[item_id]
        items = get_item(item_id)

        total = total + (items["price"] * quantity )
        bill.append(str(quantity) + " x " + items["name"])


    result = db.run_query(
        "INSERT INTO orders (items , total , email , phone , note)"
        "VALUES (%s , %s , %s , %s ,%s)",

        (", ".join(bill) , total , order.email , order.phone , order.note)

    )

    return {"id": result.lastrowid , "total": total}

