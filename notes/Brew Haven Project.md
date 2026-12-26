# ☕ Brew Haven Project (RAG chhodkar sab kuch)

> [!info] Is note ke baare mein
> Ye note Claude ne likha hai, aapke RAG note ke style mein: **pehle samjhana, neeche code**.
> RAG wala hissa alag note mein hai: [[Brew Haven RAG]]
> Jahan ⚠️ likha hai, wahan aapki file mein abhi kuch theek karna baaki hai. Poori list **sabse neeche** hai.

## 🗺️ Poora flow

```mermaid
flowchart LR
    C["Customer"] --> M["Middleware"]
    M --> E["main.py: sahi function"]
    E --> S["schemas.py: data check"]
    S --> D["db.py: run_query"]
    D --> Q[("MySQL")]
    Q --> D
    D --> E
    E --> M
    M --> C
```

| File | Kaam | Jaise |
|---|---|---|
| `main.py` | customer ki request lena, jawab dena | waiter 🍽️ |
| `schemas.py` | data sahi hai ya nahi, check karna | gate ka guard 💂 |
| `db.py` | MySQL se baat karna | peon jo bank jaata hai 🏦 |
| `settings.py` | `.env` se settings padhna | contacts list 📱 |
| `log.py` | terminal ki line kaisi dikhe | pen ka cover 🖊️ |
| `init.sql` | table aur pehle 20 items | recipe 📖 |
| `docker-compose.yml` | ek command mein MySQL chalana | taiyar kitchen 🍳 |
| `.env` | asli password | tijori 🔒 |

---

## 🐳 Step-1 : Docker aur `init.sql`

> [!note] Sabse pehle MySQL chahiye. Docker use ek command mein chala deta hai.

1. **image** = kaunsa MySQL chalana hai (8.4)
2. **environment** = user, password aur database ka naam. `${...}` matlab value `.env` se aayegi, isliye password yahan nahi dikhta
3. **ports** `3309:3306` = Mac ka 3309 darwaza, container ke andar ke 3306 se juda hai. Isliye `.env` mein port 3309 hai
4. **volumes** `mysql_data` = data yahan save rehta hai, container band karne par bhi nahi jaata
5. **init.sql** wali line = pehli baar start hone par table aur items khud ban jaate hain. **Sirf pehli baar** chalta hai
6. **healthcheck** = Docker har 5 second mein poochta hai "MySQL, zinda ho?"

```yaml
services:
  mysql:
    image: mysql:8.4
    container_name: brewhaven-mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${DB_NAME}
      MYSQL_USER: ${DB_USER}
      MYSQL_PASSWORD: ${DB_PASSWORD}
    ports:
      - "127.0.0.1:3309:3306"
    volumes:
      - mysql_data:/var/lib/mysql
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql:ro
```

**Table ke columns (`init.sql`):**

1. **id** = har item ka alag number. `AUTO_INCREMENT` matlab MySQL khud badhata hai: 1, 2, 3...
2. **PRIMARY KEY** = isi se item pehchana jaata hai, do item ki id same nahi ho sakti
3. **NOT NULL** = khaali nahi chhod sakte
4. **ENUM** = sirf list mein likhi value hi chalegi
5. **DECIMAL(5, 2)** = kul 5 number, usme 2 point ke baad. Sabse bada price 999.99
6. **DEFAULT** = kuch na do to ye maan lo

```sql
CREATE TABLE menu_item (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(100)   NOT NULL,
    category     ENUM('coffee', 'cold_brew', 'chai', ...) NOT NULL,
    price        DECIMAL(5, 2)  NOT NULL,
    size         ENUM('small', 'medium', 'large', 'extra_large') NOT NULL,
    is_vegan     BOOLEAN    DEFAULT TRUE               NOT NULL,
    caffeine_mg  INT        DEFAULT 0                  NOT NULL,
    created      TIMESTAMP  DEFAULT CURRENT_TIMESTAMP  NOT NULL
);
```

| Command | Kya hota hai |
|---|---|
| `docker compose up -d` | MySQL chalu |
| `docker compose stop` | band, data safe ✅ |
| `docker compose down -v` | band, aur data **delete** ⚠️ |

---

## 🔒 Step-2 : `.env`, `.gitignore` aur `settings.py`

1. **`.env`** mein asli password aur address hota hai. Ye GitHub par nahi jaata
2. **`.gitignore`** git ko batata hai ki kaunsi files GitHub par **nahi** bhejni. Usme `.env` likha hai
3. **`settings.py`** `.env` ko padhta hai aur check karta hai ki sab value hai ya nahi

```
DB_HOST=127.0.0.1
DB_PORT=3309
DB_USER=(asli user)
DB_PASSWORD=(asli password)
DB_NAME=(database ka naam)
```

**`settings.py`:**

1. **BaseSettings** = pydantic ki class jo `.env` padhna jaanti hai
2. **`env_file=".env"`** = settings is file se lao
3. **`extra="ignore"`** = `.env` mein koi faltu cheez ho to chhod do. `MYSQL_ROOT_PASSWORD` sirf Docker ke liye hai, isliye ye zaroori hai
4. **`db_user: str`** ke aage kuch nahi likha, matlab ye **dena zaroori** hai. `.env` mein na ho to server start hi nahi hoga
5. **`db_port: int = 3309`** = na do to 3309 maan lo

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 3309
    db_user: str
    db_password: str
    db_name: str
    db_pool_size: int = 6

    log_json: bool = False
    log_level: str = "INFO"


settings = Settings()
```

> [!tip] Dhyan do
> Ab `db.py` address seedha `os.getenv` se leta hai. Isliye `settings` ki value ab sirf `log.py` use karta hai (`log_json`, `log_level`). `db_pool_size` kahin use nahi hota.

---

## 🖊️ Step-3 : `log.py`

1. **loguru** ek library hai jo terminal mein message likhti hai, `print` jaisi, par time aur type ke saath
2. **`setup_logging()`** bas ye set karta hai ki line **kaisi dikhe**. Server start par ek baar chalta hai
3. **`logger.remove()`** = loguru ka purana design hatao
4. **`logger.add(sys.stdout, ...)`** = apna design lagao, aur terminal mein dikhao
5. **`level`** = `INFO` aur usse upar ke message dikhao
6. **`diagnose=False`** = error aane par password jaisi values terminal mein mat chhapo 🔒

```python
def setup_logging() -> None:
    logger.remove()
    logger.configure(patcher=lambda record: record["extra"].update(request_id=request_id.get()))
    if settings.log_json:
        logger.add(sys.stdout, level=settings.log_level, serialize=True, diagnose=False)
    else:
        logger.add(sys.stdout, level=settings.log_level, diagnose=False, format=_text_format)
```

Terminal mein aisa dikhta hai:

```
22:26:09.729 | INFO  | - | GET /menu -> 200  9.0ms
```

Beech ka `-` request id ki jagah hai. Hamne middleware chhota kiya, tab se request id nahi banti, isliye `-` aata hai.

---

## 💂 Step-4 : `schemas.py`

> [!note] Ye guard hai. Galat data yahin ruk jaata hai, database tak jaata hi nahi. Customer ko **422** error milta hai.

### `Literal`

`Literal` matlab **sirf inhi mein se ek**. `size="pizza"` bheja to 422.

```python
Category = Literal['coffee', 'cold_brew', 'chai', 'bakery', 'sandwich', 'french fries',
    'spicy wings', 'crispy mushroom', 'seafood mix',
    'milk tea', 'leamon tea', 'jasmine tea', 'tea', 'snacks']

Size = Literal["small", "medium", "large", "extra_large"]
```

Nayi category jodni ho to **do jagah** jodna: yahan, aur database ke `ENUM` mein.

### `MenuItemIn` : customer jo bhejta hai

1. **BaseModel** = pydantic ki class, jo data check karti hai
2. **name** = 1 se 100 akshar
3. **price** = `gt=0` matlab 0 se bada. `max_digits=5, decimal_places=2` matlab 999.99 tak
4. **is_vegan** = na bataya to `True`
5. **caffeine_mg** = `ge=0` matlab 0 ya usse zyada, minus nahi

```python
class MenuItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: Category
    price: Decimal = Field(gt=0, max_digits=5, decimal_places=2)
    size: Size
    is_vegan: bool = True
    caffeine_mg: int = Field(default=0, ge=0)
```

### `MenuItem` : API jo wapas deti hai

1. `MenuItem(MenuItemIn)` matlab **upar ka sab kuch + 2 cheezein aur**
2. **id** aur **created** customer nahi bhejta, MySQL khud banata hai. Isliye ye sirf yahan hain

```python
class MenuItem(MenuItemIn):
    id: int
    created: datetime
```

| | `MenuItemIn` | `MenuItem` |
|---|---|---|
| Matlab | **andar** aane wala data | **bahar** jaane wala data |
| `id`, `created` | nahi ❌ | hai ✅ |
| Kahan | POST, PUT mein aata hai | GET, POST, PUT ka jawab |

---

## 🏦 Step-5 : `db.py`

> [!note] MySQL se baat karne ka kaam ek hi jagah. Judo → chalao → result lo → band karo → wapas do.

### 1. Imports aur `.env` padhna

1. **os** = `.env` ki value lene ke liye (`os.getenv`)
2. **load_dotenv()** = `.env` file ko padho. ⚠️ Ye **zaroori** hai, iske bina har value `None` milti hai aur MySQL se connect nahi hota
3. **mysql.connector** = Python ko MySQL se jodne wali library

```python
import os
import mysql.connector
from mysql.connector.constants import ClientFlag
from collections import namedtuple
from dotenv import load_dotenv

load_dotenv()
```

### 2. `Result` : 3 khaano wala dabba 📦

1. `run_query` ko 3 cheezein wapas deni hain, isliye 3 khaano ka dabba banaya
2. **namedtuple** khaano ko **naam** deta hai, taaki `result.rows` likh sakein, `result[0]` nahi
3. Bada `Result` = dabbe ka **design**. Chhota `result` = **bhara hua** dabba

```python
Result = namedtuple("Result", "rows rowcount lastrowid")
```

| Khaana | Matlab | Kaun use karta hai |
|---|---|---|
| `rows` | items ki list | GET |
| `rowcount` | kitne items mile | `get_item`, PUT, DELETE |
| `lastrowid` | naye item ki id | POST |

### 3. `run_query`

1. **sql** = kaunsi query. **params** = `%s` ki jagah kya bharna hai. `=()` matlab params na do to khaali maan lo
2. **connect** = MySQL ko call lagao 📞. host (address), port (darwaza), user (naam), password (chaabi), database (kamra)
3. **autocommit=True** = badlav turant save. Iske bina POST, PUT, DELETE save nahi hote
4. **FOUND_ROWS** = kisi item ka price pehle se 150 hai aur PUT mein phir 150 bheja, tab bhi `rowcount` 1 aaye. Iske bina 0 aata aur galat 404 milta
5. **cursor** = query chalane wala, jaise waiter. `dictionary=True` se item naam ke saath aata hai: `{"name": "Latte"}`
6. **execute** = `%s` mein params bharkar query chalao
7. **with_rows** = "items aaye kya?" Sirf `SELECT` mein `True` hota hai
8. **fetchall()** = saare items le aao. `else` mein `rows = []`, kyunki INSERT, UPDATE, DELETE items nahi dete
9. **conn.close()** = call kaat do. Ye **har query ke baad** hota hai, Docker band karne se iska lena-dena nahi
10. **return result** = dabba `main.py` ko de do. `return` ke baad kuch nahi chalta, isliye `close` pehle hai

```python
def run_query(sql, params=()):
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        autocommit=True,
        client_flags=[ClientFlag.FOUND_ROWS],
    )

    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)

    if cursor.with_rows:
        rows = cursor.fetchall()
    else:
        rows = []

    result = Result(rows, cursor.rowcount, cursor.lastrowid)
    conn.close()
    return result
```

**Dabbe mein kab kya hota hai:**

| Kaam | `rows` | `rowcount` | `lastrowid` |
|---|---|---|---|
| GET `/menu` | 20 items | 20 | kaam ka nahi |
| GET `/menu/5` | 1 item | 1 | kaam ka nahi |
| GET `/menu/5555` | `[]` | 0 → 404 | kaam ka nahi |
| POST | `[]` | 1 | nayi id ✅ |
| PUT, DELETE | `[]` | 1, ya 0 → 404 | kaam ka nahi |

---

## 🍽️ Step-6 : `main.py`

### 1. Imports

Teen jagah se aate hain:

1. **Python ke saath pehle se:** `time`, `contextlib`
2. **Bahar ki library (`pip install`):** `fastapi`, `mysql.connector`, `loguru`
3. **Hamari apni files:** `app.db`, `app.log`, `app.schemas`, `app.rag`

`mysql.connector` yahan sirf `/health` mein MySQL ka **error pakadne** ke liye hai.

```python
import time
from contextlib import asynccontextmanager

import mysql.connector
from fastapi import FastAPI, HTTPException, Request
from loguru import logger

from app import db, rag
from app.log import setup_logging
from app.schemas import Category, MenuItem, MenuItemIn, Size

setup_logging()

COLUMNS = "id, name, category, price, size, is_vegan, caffeine_mg, created"
```

**COLUMNS** ek baar likha, taaki `list_items` aur `get_item` dono mein baar-baar na likhna pade.

### 2. `lifespan` : dukaan khulne se pehle ki taiyari

1. **`yield` se pehle** = server start hote hi, customer aane se pehle, **ek baar**
2. **`yield` ke baad** = server band hote waqt ka kaam (abhi kuch nahi hai)
3. `build_index()` yahan isliye hai ki menu ke vectors ek hi baar banein, har sawaal par nahi

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    rag.build_index()
    yield


app = FastAPI(title="Brew Haven API", lifespan=lifespan)
```

### 3. Middleware

> [!note] Ye request ko andar leke jaata hai, aur jawab leke aata hai.

1. **`@app.middleware("http")`** = har request par ye function chalao
2. **request** = customer ne kya maanga. **call_next** = aage bhejne wala. Dono FastAPI khud deta hai
3. **async** = is function mein rukna pad sakta hai. **await** = yahan ruko, tab tak server doosra kaam kar le
4. **`call_next(request)`** = request sahi function ko do aur jawab laao. "next" matlab agli request nahi, **isi request ka agla kadam**
5. **start** `call_next` se **pehle** hona chahiye, warna time hamesha 0 aayega
6. **`* 1000`** = second ko millisecond banao
7. **logger.info** = charon cheezein ek line mein terminal par dikhao
8. **return response** = jawab customer ko do. Ye na ho to har page par 500 error

```python
@app.middleware("http")
async def call_response(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    logger.info(f"{request.method} {request.url.path} -> {response.status_code}  {ms:.1f}ms")
    return response
```

| Tukda | Banta hai |
|---|---|
| `{request.method}` | `GET` |
| `{request.url.path}` | `/menu` |
| `{response.status_code}` | `200` |
| `{ms:.1f}` | `9.0` |

### 4. `/health` : sab theek hai kya?

1. `SELECT 1` sabse chhoti query hai, bas ye dekhne ke liye ki MySQL jawab deta hai ya nahi
2. **try / except** = koshish karo, MySQL ka error aaye to pakad lo
3. **503** = service abhi band hai

```python
@app.get("/health")
def health():
    try:
        db.run_query("SELECT 1 AS ok")
    except mysql.connector.Error:
        logger.exception("database health check failed")
        raise HTTPException(503, "Database unreachable")
    return {"status": "ok"}
```

### 5. GET `/menu` : poora menu (`list_items`)

1. **`= None`** = filter dena zaroori nahi. Na do to poora menu
2. **`WHERE 1=1`** = hamesha sach, kuch nahi hatata. Bas isliye hai ki har filter ko aaram se `AND` se jod sakein. Iske bina `WHERE AND category` banta, jo error hai
3. **`is not None`** = "customer ne kuch bola kya?" `is_vegan=False` (non-vegan) bhi ek jawab hai. Sirf `if is_vegan` likhte to wo filter chhoot jaata
4. **`sql +=`** = query ke peeche nayi shart jodo. `" AND` mein aage **space** zaroori hai
5. **`%s`** = khaali jagah. Value `params` se alag jaati hai, isliye **SQL injection** nahi hota
6. **`ORDER BY id ASC`** = 1, 2, 3 ke order mein. Sabse **end** mein aata hai, saare `AND` ke baad
7. **`.rows`** = dabbe se saare items nikaalo

```python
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
```

| Khola | Kya aata hai |
|---|---|
| `/menu` | saare 20 items |
| `/menu?category=coffee` | sirf coffee, 3 items |
| `/menu?is_vegan=false` | sirf non-vegan, 10 items |

> [!tip] `is_vegan` do jagah hai
> `schemas.py` mein default `True` hai (item **jodte** waqt). Yahan default `None` hai (menu **dekhte** waqt). Dono alag hain.

### 6. GET `/menu/5` : ek item (`get_item`)

1. **`{item_id}`** = URL se number aata hai. `/menu/5` matlab `item_id = 5`
2. **`(item_id,)`** = ek value ki tuple. Comma zaroori hai
3. **`rowcount == 0`** = item mila hi nahi, to **404**
4. **`rows[0]`** = MySQL hamesha list deta hai, chahe item ek ho. `[0]` list se pehla item nikaalta hai

```python
@app.get("/menu/{item_id}", response_model=MenuItem)
def get_item(item_id: int):
    result = db.run_query(f"SELECT {COLUMNS} FROM menu_item WHERE id = %s", (item_id,))
    if result.rowcount == 0:
        raise HTTPException(404, f"Menu item {item_id} not found")
    return result.rows[0]
```

### 7. POST `/menu` : naya item jodo (`create_item`)

1. **`item: MenuItemIn`** = customer ka data, pehle `schemas.py` check karta hai
2. URL mein id **nahi** hai, kyunki naye item ki id abhi bani hi nahi
3. **6 columns, 6 `%s`, 6 values**, usi order mein
4. `"VALUES (...)"` ke baad **comma** zaroori hai, wo SQL aur values ko alag karta hai
5. **lastrowid** = MySQL ne jo nayi id di. Usse `get_item` chalakar naya item dikha diya
6. **201** = naya ban gaya

```python
@app.post("/menu", response_model=MenuItem, status_code=201)
def create_item(item: MenuItemIn):
    result = db.run_query(
        "INSERT INTO menu_item (name, category, price, size, is_vegan, caffeine_mg) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (item.name, item.category, item.price, item.size, item.is_vegan, item.caffeine_mg),
    )
    return get_item(result.lastrowid)
```

> [!warning] ⚠️ Aapki file mein abhi POST nahi chalega
> Upar **sahi** version hai. Aapki file mein 3 galtiyan baaki hain, neeche list mein dekho.

### 8. PUT `/menu/5` : item badlo (`update_item`)

1. **Do cheezein** aati hain: `item_id` URL se (kaunsa), `item` body se (naya data)
2. **UPDATE ... SET** = purani value ki jagah nayi
3. **`WHERE id = %s`** bahut zaroori hai. Na ho to **saare** items badal jaayenge ⚠️
4. 7 `%s` hain, to 7 values. `item_id` sabse aakhir mein, kyunki `WHERE` aakhir mein hai
5. **`get_item(item_id)`** = badla hua item dikhao. Yahan `lastrowid` nahi, kyunki naya item nahi bana

```python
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
```

### 9. DELETE `/menu/5` : item hatao (`delete_item`)

1. **DELETE ... WHERE id** = sirf wahi item hatao. `WHERE` bhool gaye to **poora menu** gaya ⚠️
2. **rowcount** 1 = hat gaya, 0 = tha hi nahi, to 404
3. Hata hua item wapas nahi milta, isliye kuch `return` nahi kiya
4. **204** = ho gaya, dikhane ko kuch nahi

```python
@app.delete("/menu/{item_id}", status_code=204)
def delete_item(item_id: int):
    result = db.run_query("DELETE FROM menu_item WHERE id = %s", (item_id,))
    if result.rowcount == 0:
        raise HTTPException(404, f"Menu item {item_id} not found")
```

---

## 📋 CRUD ek nazar mein

| Kaam | Method | URL | SQL | Dabbe se kya liya |
|---|---|---|---|---|
| **C**reate | POST | `/menu` | INSERT | `.lastrowid` |
| **R**ead (sab) | GET | `/menu` | SELECT | `.rows` |
| **R**ead (ek) | GET | `/menu/5` | SELECT | `.rowcount`, `.rows[0]` |
| **U**pdate | PUT | `/menu/5` | UPDATE | `.rowcount` |
| **D**elete | DELETE | `/menu/5` | DELETE | `.rowcount` |

| Code | Matlab |
|---|---|
| 200 | sab theek |
| 201 | naya ban gaya |
| 204 | ho gaya, dikhane ko kuch nahi |
| 404 | item nahi mila |
| 422 | customer ne galat data bheja |
| 500 | hamare code mein error |
| 503 | database band hai |

---

## 🚶 `/menu/5` ka poora safar

```mermaid
sequenceDiagram
    participant C as Customer
    participant M as Middleware
    participant G as get_item
    participant R as run_query
    participant Q as MySQL
    C->>M: GET /menu/5
    M->>G: call_next(request)
    G->>R: sql aur (5,)
    R->>Q: SELECT, id = 5
    Q-->>R: 1 item
    R-->>G: result (dabba)
    G-->>M: rows[0]
    M->>M: terminal mein line likhi
    M-->>C: 200 aur item
```

---

## 🎤 Interview ke sawaal

**Why did you use middleware?**
> "To log every request in one place. It shows the method, path, status code, and time taken."

**What do `async` and `await` do?**
> "`async` defines a function that can pause. `await` is where it pauses for a result, so the server can handle other requests."

**Why did you use `db.py`?**
> "To keep the database code in one place. Every endpoint just calls `run_query`."

**Why `namedtuple`?**
> "My function returns three values. `namedtuple` lets me access them by name, like `result.rows`."

**Why `%s`?**
> "To prevent SQL injection. The value is sent separately, so it is treated as data, not as SQL."

**Why `WHERE 1=1`?**
> "It is always true. It lets me add every filter with `AND`."

**Why `is not None`?**
> "Because `False` is also a valid choice. It means non-vegan."

**Why `[0]` in `get_item`?**
> "The query always returns a list. I need only the one item."

**Why `Literal`?**
> "It allows only fixed values. Anything else gets a 422 error."

**Why `.env`?**
> "To keep passwords out of the code and out of GitHub."

**Why Docker?**
> "One command starts MySQL with the same setup on any computer."

**You open a new connection for every query. Is that good?**
> "It is fine for a small project. For many users, I would use a connection pool."

---

## 🔧 Aapki files mein abhi kya theek karna hai

- [x] **`db.py`**: `load_dotenv()` jod diya, ab chal rahi hai ✅
- [ ] **`main.py` POST**: `"/menu/{item_id}"` → `"/menu"`
- [ ] **`main.py` POST**: `"VALUES (...)"` ke baad comma `,`
- [ ] **`main.py` POST**: `item.zize` → `item.size`
- [ ] **`main.py` DELETE**: `status_code=201` → `204`
- [ ] **`main.py` imports**: `Path` aur `FileResponse` ab kaam ke nahi, hata sakte ho
- [ ] **`requirements.txt`**: `ollama` likha nahi hai. Doosre laptop par RAG ke liye chahiye hoga
