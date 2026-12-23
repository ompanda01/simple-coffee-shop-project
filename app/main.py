"""The API: request logging middleware, error handling, and the /menu endpoints."""
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import mysql.connector
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from loguru import logger

from app import db
from app.log import request_id, setup_logging
from app.schemas import Category, MenuItem, MenuItemIn, Size


from app import  rag
from app.schemas import AskIn , Category , MenuItem , MenuItemIn , Size

setup_logging()


COLUMNS = "id, name, category, price, size, is_vegan, caffeine_mg, created"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.open_pool()  
    # on startup, not at import: importing the app shouldn't need a running DB

    rag.build_index()  
    # RAG: read the menu and build vectors once at startup
    yield


app = FastAPI(title="Brew Haven API", lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Runs around every request: logs it coming in and going out, and tags it with an id."""
    rid = uuid.uuid4().hex[:8]
    request_id.set(rid)
    query = f"?{request.url.query}" if request.url.query else ""
    client = request.client.host if request.client else "-"
    logger.info(
        f"→ request  {request.method} {request.url.path}{query}  "
        f"client={client}  agent={request.headers.get('user-agent', '-')}"
    )
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled error")
        response = JSONResponse({"detail": "Internal server error"}, status_code=500)
    response.headers["X-Request-ID"] = rid 
    logger.bind(end=True).info(f"← response {response.status_code}  {(time.perf_counter() - start) * 1000:.1f}ms")
    return response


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
    # "WHERE 1=1" lets every filter start with AND. Only fixed SQL text is added here;
    # the user's values always travel separately in `params`.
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
    return db.run_query(sql + " ORDER BY id", params).rows


@app.get("/menu/{item_id}", response_model=MenuItem)
def get_item(item_id: int):
    rows = db.run_query(f"SELECT {COLUMNS} FROM menu_item WHERE id = %s", (item_id,)).rows
    if not rows:
        raise HTTPException(404, f"Menu item {item_id} not found")
    return rows[0]


@app.post("/menu", response_model=MenuItem, status_code=201)
def create_item(item: MenuItemIn):
    result = db.run_query(
        "INSERT INTO menu_item (name, category, price, size, is_vegan, caffeine_mg) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (item.name, item.category, item.price, item.size, item.is_vegan, item.caffeine_mg),
    )
    # MySQL has no "INSERT ... RETURNING", so read the new row back by its id.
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


@app.delete("/menu/{item_id}", status_code=204)
def delete_item(item_id: int):
    result = db.run_query("DELETE FROM menu_item WHERE id = %s", (item_id,))
    if result.rowcount == 0:
        raise HTTPException(404, f"Menu item {item_id} not found")


@app.post("/ask")
def ask(body : AskIn):
    return {"answer": rag.answer(body.question)}


# The website (menu + AI chat): one HTML file, served at http://127.0.0.1:8000/
FRONTEND = Path(__file__).parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND)
