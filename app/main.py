"""The API: request logging middleware, error handling, and the /menu endpoints."""
import time
from contextlib import asynccontextmanager
from pathlib import Path

import mysql.connector
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from loguru import logger

from app import db
from app.log import setup_logging
from app.schemas import Category, MenuItem, MenuItemIn, Size


from app import  rag
from app.schemas import AskIn , Category , MenuItem , MenuItemIn , Size

setup_logging()


COLUMNS = "id, name, category, price, size, is_vegan, caffeine_mg, created"


@asynccontextmanager
async def lifespan(app: FastAPI):


    rag.build_index()  

    yield


app = FastAPI(title="Brew Haven API", lifespan=lifespan)

@app.middleware("http")
async def call_response(request: Request , call_next):
    start = time.perf_counter()      
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000          
    logger.info(f"{request.method} {request.url.path} -> {response.status_code}  {ms:.1f}ms")

    return response 


    # # optional
    # start = time.perf_counter()                 
    # ms = (time.perf_counter() - start) * 1000          
    # logger.info(f"{request.method} {request.url.path} -> {response.status_code}  {ms:.1f}ms")
    

    # return response                       


@app.get("/health")
def health():
    try:
        db.run_query("SELECT 1 AS ok")
    except mysql.connector.Error:
        logger.exception("database health check failed")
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

    # sql += " ORDER BY id"
    # result = db.run_query(sql, params)
    # return result.rows

@app.get("/menu/{item_id}", response_model=MenuItem)
def get_item(item_id: int):
    result = db.run_query(f"SELECT {COLUMNS} FROM menu_item WHERE id = %s", (item_id,))
    if result.rowcount == 0: 
        raise HTTPException(404, f"Menu item {item_id} not found")
    return result.rows[0]


@app.post("/menu/{item_id}",response_model=MenuItem , status_code=201)
def create_item(item: MenuItemIn):
    result = db.run_query(
        "INSERT INTO menu_item (name , category , price , size , is_vegan , caffeine_mg)"
        "VALUES (%s , %s , %s , %s , %s , %s)"

        (item.name , item.category , item.price , item.zize , item.is_vegan , item.caffeine_mg)
    )

    return get_item(result.lastrowid)




@app.put("/menu/{item_id}", response_model=MenuItem)
def update_item(item_id: int, item: MenuItemIn):
    result = db.run_query(
        "UPDATE menu_item SET name = %s, category = %s, price = %s, size = %s, "
        "is_vegan = %s, caffeine_mg = %s WHERE id = %s",
        (item.name, item.category, item.price, item.size, item.is_vegan, item.caffeine_mg, item_id),
    )
    if result.rowcount == 0:
        raise HTTPException(404, f"Menu item {item_id} not found")
    return get_item(item_id)



@app.delete("/menu/{item_id}" , status_code=201)

def delete_item(item_id : int):
    result = db.run_query(
        "DELETE FROM menu_item WHERE id = %s",(item_id,))
    if result.rowcount == 0 : 
        raise HTTPException(404 , f"menu_item {item_id} not found")




@app.post("/ask")
def ask(body : AskIn):
    return {"answer": rag.answer(body.question)}
