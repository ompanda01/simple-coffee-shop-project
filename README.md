# Brew Haven API ☕

A small coffee-shop menu API built with **FastAPI** and **MySQL**. It has full CRUD
(Create, Read, Update, Delete) for menu items, and every request is logged with a request id.

> 🗄️ Everything about the database (schema, connecting, backups, resetting, what `%s` means) is in **[DATABASE.md](DATABASE.md)**.

## Tech stack

| Part          | Used |
|---------------|------|
| Web framework | FastAPI + Uvicorn |
| Database      | MySQL 8.4 (in Docker) |
| DB driver     | mysql-connector-python |
| Validation    | Pydantic |
| Config        | pydantic-settings (`.env` file) |
| Logging       | Loguru |

## Project structure

```
brew-haven/
├── app/
│   ├── main.py       # FastAPI app, logging middleware, /health and /menu endpoints
│   ├── db.py         # MySQL connection pool + run_query() helper
│   ├── schemas.py    # Pydantic models (input validation, response shape)
│   ├── settings.py   # Config (read from .env)
│   └── log.py        # Loguru setup, request_id on every line
├── init.sql          # Table + starter menu
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── README.md         # This file
└── DATABASE.md       # Database guide
```

## First-time setup

**Requirements:** Python 3.12+ and Docker Desktop.

```bash
# 1. Start MySQL
docker compose up -d

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install packages
pip install -r requirements.txt

# 4. Create the config file
cp .env.example .env

# 5. Run the API
uvicorn app.main:app --reload
```

The API is now running at `http://127.0.0.1:8000`:
- **Swagger docs (try the API in your browser):** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc
- **Health check:** http://127.0.0.1:8000/health

## Commands

### Everyday work

```bash
source .venv/bin/activate          # activate the venv (in every new terminal)
docker compose up -d               # start MySQL
uvicorn app.main:app --reload      # start the API (reloads when you save code)
deactivate                         # leave the venv
```

### Ways to run the API

```bash
uvicorn app.main:app --reload                   # development
uvicorn app.main:app --reload --port 8080       # use a different port
uvicorn app.main:app --host 0.0.0.0 --port 8000 # reachable from other devices on the network
LOG_JSON=true uvicorn app.main:app              # JSON logs
LOG_LEVEL=DEBUG uvicorn app.main:app --reload   # more detailed logs
```

Press `Ctrl + C` in the terminal to stop the API.

### Docker (MySQL)

```bash
docker compose up -d          # start (in the background)
docker compose ps             # check status (is it healthy?)
docker compose logs -f mysql  # follow MySQL logs (Ctrl+C to exit)
docker compose stop           # stop (data is kept)
docker compose down           # remove the container (data is kept)
docker compose down -v        # ⚠️ remove the container AND all data
```

For connecting to the database, backup/restore and resetting, see [DATABASE.md](DATABASE.md).

### Packages

```bash
pip install -r requirements.txt     # install all packages
pip install <package>               # add a new package
pip freeze | grep -i <package>      # check an installed version
```

When you add a new package, add it with its version to `requirements.txt` too.

## API endpoints

| Method | Path              | What it does                                       | Success |
|--------|-------------------|----------------------------------------------------|---------|
| GET    | `/health`         | Checks that the database is reachable              | 200 (503 if the DB is down) |
| GET    | `/menu`           | All items. Filters: `category`, `size`, `is_vegan` | 200 |
| GET    | `/menu/{id}`      | One item                                           | 200 (404 if not found) |
| POST   | `/menu`           | Create an item                                     | 201 |
| PUT    | `/menu/{id}`      | Update an item (send every field)                  | 200 (404 if not found) |
| DELETE | `/menu/{id}`      | Delete an item                                     | 204 (404 if not found) |

Invalid input gets a **422** from FastAPI, and the error says which field is wrong.

## curl commands

Start the API first (`uvicorn app.main:app --reload`), then run these in a second terminal.

**Tips**
- Add `| python3 -m json.tool` at the end of any command to pretty-print the JSON.
- Add `-i` after `curl` to see the status code and headers (including `X-Request-ID`).
- Item ids 1–6 are the starter items from `init.sql`. After you delete or create items, the ids change, so check `GET /menu` first.

### Health check

```bash
curl http://127.0.0.1:8000/health
```

Response: `{"status":"ok"}`. If MySQL is down you get **503** `{"detail":"Database unreachable"}`.

### Read: all items

```bash
curl http://127.0.0.1:8000/menu

# Pretty-printed
curl -s http://127.0.0.1:8000/menu | python3 -m json.tool
```

### Read: with filters

Filters can be used alone or together.

```bash
# By category: coffee, cold_brew, chai, bakery, sandwich
curl "http://127.0.0.1:8000/menu?category=coffee"

# By size: small, medium, large, extra_large
curl "http://127.0.0.1:8000/menu?size=medium"

# Only vegan items
curl "http://127.0.0.1:8000/menu?is_vegan=true"

# Combined: vegan coffee
curl "http://127.0.0.1:8000/menu?category=coffee&is_vegan=true"

# Combined: medium, not vegan
curl "http://127.0.0.1:8000/menu?size=medium&is_vegan=false"
```

Put the URL in quotes when it has `?` or `&`, otherwise the shell breaks it.

### Read: one item

```bash
curl http://127.0.0.1:8000/menu/2
```

Response (the `created` time will be yours):

```json
{"name":"Cappuccino","category":"coffee","price":"190.00","size":"medium","is_vegan":false,"caffeine_mg":75,"id":2,"created":"2026-12-16T08:53:00"}
```

### Create

```bash
curl -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Flat White", "category": "coffee", "price": 200.00, "size": "medium", "is_vegan": false, "caffeine_mg": 130}'
```

Returns **201** and the new item, with its `id` and `created`.
`is_vegan` and `caffeine_mg` are optional (defaults `true` and `0`):

```bash
curl -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Banana Bread", "category": "bakery", "price": 110.00, "size": "small"}'
```

### Update

PUT replaces the whole item, so send every required field.

```bash
curl -X PUT http://127.0.0.1:8000/menu/1 \
  -H "Content-Type: application/json" \
  -d '{"name": "Double Espresso", "category": "coffee", "price": 170.00, "size": "small", "is_vegan": true, "caffeine_mg": 260}'
```

Returns **200** and the updated item.

### Delete

```bash
curl -i -X DELETE http://127.0.0.1:8000/menu/1
```

Returns **204 No Content** with an empty body (`-i` shows the status line).

### Error examples

```bash
# 404: item does not exist
curl -i http://127.0.0.1:8000/menu/999
# → {"detail":"Menu item 999 not found"}

# 404: update or delete a missing item
curl -i -X DELETE http://127.0.0.1:8000/menu/999

# 422: price is negative
curl -i -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Free Tea", "category": "chai", "price": -5, "size": "small"}'

# 422: category is not in the list
curl -i -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Green Tea", "category": "tea", "price": 90.00, "size": "small"}'

# 422: required field missing (no size)
curl -i -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Mocha", "category": "coffee", "price": 210.00}'

# 422: bad filter value
curl -i "http://127.0.0.1:8000/menu?size=huge"
```

A 422 response has a `detail` list that names the field (`loc`) and the reason (`msg`).

### See the request id

```bash
curl -i http://127.0.0.1:8000/menu/2
```

Look for the `x-request-id` header, then search the uvicorn terminal for that id to see every log line of the request.

## Request body fields

| Field         | Type    | Required | Rule |
|---------------|---------|----------|------|
| `name`        | string  | ✅ | 1–100 characters |
| `category`    | enum    | ✅ | `coffee`, `cold_brew`, `chai`, `bakery`, `sandwich` |
| `price`       | decimal | ✅ | Greater than 0, max `999.99` (2 decimal places) |
| `size`        | enum    | ✅ | `small`, `medium`, `large`, `extra_large` |
| `is_vegan`    | bool    | ❌ | Default `true` |
| `caffeine_mg` | int     | ❌ | 0 or more, default `0` |

Responses also include `id` and `created`, which the server sets.

## Configuration (`.env`)

| Variable       | Default     | Meaning |
|----------------|-------------|---------|
| `DB_HOST`      | `127.0.0.1` | MySQL host |
| `DB_PORT`      | `3309`      | MySQL port |
| `DB_USER`      | `coffee2`   | Database user |
| `DB_PASSWORD`  | `your_password_here`   | Database password |
| `DB_NAME`      | `coffee2`   | Database name |
| `DB_POOL_SIZE` | `6`         | Number of connections in the pool (max 32) |
| `LOG_JSON`     | `false`     | `true` = one JSON object per log line (for production log tools) |
| `LOG_LEVEL`    | `INFO`      | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

`.env` is not committed to git (it's in `.gitignore`). New developers start by copying `.env.example`.

## Logging

Every request gets an 8-character id. That id appears on every log line for the request
(request, SQL query, result, response) and is sent back in the `X-Request-ID` response header.
Quote this id in a bug report and all the lines for that request can be found right away.

```
10:42:01.123 | INFO  | a1b2c3d4 | → request  GET /menu/2  client=127.0.0.1  agent=curl/8.7.1
10:42:01.125 | INFO  | a1b2c3d4 | sql      SELECT ... FROM menu_item WHERE id = %s  params=(2,)
10:42:01.127 | INFO  | a1b2c3d4 | result   1 rows in 1.9ms  [...]
10:42:01.128 | INFO  | a1b2c3d4 | ← response 200  5.2ms
```

On a server error (500), the full traceback goes to the log, but the client only receives
`"Internal server error"`, so internal details aren't leaked. Variable values are also left out of tracebacks,
because they can contain passwords.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `/health` returns 503 / `Can't connect to MySQL` | Run `docker compose ps` and check that MySQL is `healthy`. If not, run `docker compose up -d` and wait a few seconds. |
| `ModuleNotFoundError` | The venv isn't active: `source .venv/bin/activate`, then `pip install -r requirements.txt` |
| `Address already in use` | Port 8000 is taken. Use `--port 8080`, or stop the old uvicorn. |
| Port 3309 is taken | Another MySQL is running. Stop it, or change the port in `docker-compose.yml` and `.env`. |
| Changed `init.sql` but the database didn't change | `init.sql` only runs the first time. See "Resetting the database" in [DATABASE.md](DATABASE.md). |
| 422 error | The request body is invalid. The error's `detail` names the field. See the fields table above. |

## Still to do

- `requirements.txt` includes `pytest`, but no tests have been written yet.
