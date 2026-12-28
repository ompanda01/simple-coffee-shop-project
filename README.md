# Brew Haven API ☕

A small coffee shop built with **FastAPI** and **MySQL**: a website where customers browse the menu,
fill a cart and place an order, and the API behind it.

- **Menu:** full CRUD (Create, Read, Update, Delete), with filters.
- **Website:** menu, cart, order form and chat, served by the same FastAPI app.
- **Orders:** saved in MySQL with the customer's email and phone. The server works out the total.
- **Sold out:** an item with `in_stock = false` shows "Sold out" instead of the Add button.
- **Ask Kavi:** a chat that answers questions from the menu (RAG with Ollama, running locally).

> 🗄️ Everything about the database (schema, connecting, backups, resetting, what `%s` means) is in **[DATABASE.md](DATABASE.md)**.

## Tech stack

| Part          | Used |
|---------------|------|
| Web framework | FastAPI + Uvicorn |
| Database      | MySQL 8.4 (in Docker) |
| DB driver     | mysql-connector-python |
| Validation    | Pydantic |
| Config        | `.env` file, read with python-dotenv |
| Chat (RAG)    | Ollama: `nomic-embed-text` for search, `llama3.2` for answers |
| Website       | Plain HTML, CSS and JavaScript |

## Project structure

```
├── app/
│   ├── main.py       # FastAPI app: website, /health, /menu, /ask and /orders
│   ├── db.py         # run_query(): connects to MySQL and runs one query
│   ├── schemas.py    # Pydantic models (input validation, response shape)
│   ├── rag.py        # "Ask Kavi": finds matching menu items and asks the model
│   ├── settings.py   # Typed settings from .env (not used by the app right now)
│   └── static/       # The website
│       ├── index.html
│       ├── style.css
│       ├── app.js
│       ├── coffee.mp4
│       └── coffee.jpg
├── init.sql          # Tables + starter menu
├── docker-compose.yml
├── requirements.txt
├── README.md         # This file
└── DATABASE.md       # Database guide
```

## First-time setup

**Requirements:** Python 3.12+, Docker Desktop and [Ollama](https://ollama.com).

**1. Create `.env`** in the project folder. Choose your own passwords:

```
DB_HOST=127.0.0.1
DB_PORT=3309
DB_USER=coffee2
DB_PASSWORD=your_password_here
DB_NAME=coffee2
MYSQL_ROOT_PASSWORD=your_root_password_here
```

**2. Run these:**

```bash
# Start MySQL. The first start also runs init.sql (tables + starter menu)
docker compose up -d

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install packages (ollama is not in requirements.txt yet)
pip install -r requirements.txt
pip install ollama

# Download the two models for the chat
ollama pull nomic-embed-text
ollama pull llama3.2

# Run the app
uvicorn app.main:app --reload
```

MySQL and Ollama must both be running before you start the app, because the chat index is built at startup.

The app is now running at `http://127.0.0.1:8000`:
- **Website:** http://127.0.0.1:8000/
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
```

Press `Ctrl + C` in the terminal to stop the API.

### Docker (MySQL)

```bash
docker compose up -d          # start (in the background)
docker compose ps             # check status (is it Up?)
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

## The website

`main.py` serves everything in `app/static/`, so the website and the API run on the same address.
`app.js` calls the API with `fetch`:

| On the page         | Calls          |
|---------------------|----------------|
| The menu            | `GET /menu`    |
| Place order button  | `POST /orders` |
| Ask Kavi            | `POST /ask`    |

- **Cart:** kept in the browser (`localStorage`), so it survives a refresh. `−` and `+` change the quantity and
  the bin removes the item. Nothing reaches the database until Place order is pressed.
- **Email and phone:** both are required. The website checks for a real-looking email and a 10 digit
  mobile number that starts with 6–9.
- **Sold out:** the item shows "Sold out", can't be added, and is taken out of the cart.

## API endpoints

| Method | Path              | What it does                                       | Success |
|--------|-------------------|----------------------------------------------------|---------|
| GET    | `/health`         | Checks that the database is reachable              | 200 (503 if the DB is down) |
| GET    | `/menu`           | All items. Filters: `category`, `size`, `is_vegan` | 200 |
| GET    | `/menu/{id}`      | One item                                           | 200 (404 if not found) |
| POST   | `/menu`           | Create an item                                     | 201 |
| PUT    | `/menu/{id}`      | Update an item (send every field)                  | 200 (404 if not found) |
| DELETE | `/menu/{id}`      | Delete an item                                     | 201 (404 if not found) |
| POST   | `/orders`         | Place an order                                     | 201 (404 if an item doesn't exist) |
| POST   | `/ask`            | Ask a question about the menu                      | 200 |

Invalid input gets a **422** from FastAPI, and the error says which field is wrong.

## curl commands

Start the API first (`uvicorn app.main:app --reload`), then run these in a second terminal.

**Tips**
- Add `| python3 -m json.tool` at the end of any command to pretty-print the JSON.
- Add `-i` after `curl` to see the status code and headers.
- Item ids 1–20 are the starter items from `init.sql`. After you delete or create items, the ids change, so check `GET /menu` first.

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
# By category (all of them are listed under "Request body fields")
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
{"name":"Cafe Latte","category":"coffee","price":"200.00","size":"large","is_vegan":false,"caffeine_mg":80,"in_stock":true,"id":2,"created":"2026-12-22T04:31:16"}
```

### Create

```bash
curl -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Flat White", "category": "coffee", "price": 200.00, "size": "medium", "is_vegan": false, "caffeine_mg": 130}'
```

Returns **201** and the new item, with its `id` and `created`.
`is_vegan`, `caffeine_mg` and `in_stock` are optional (defaults `true`, `0` and `true`):

```bash
curl -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Banana Bread", "category": "bakery", "price": 110.00, "size": "small"}'
```

### Update

PUT replaces the whole item, so send every field. An optional field you leave out goes back to its default.

```bash
curl -X PUT http://127.0.0.1:8000/menu/1 \
  -H "Content-Type: application/json" \
  -d '{"name": "Americano", "category": "coffee", "price": 170.00, "size": "medium", "is_vegan": true, "caffeine_mg": 120, "in_stock": true}'
```

Returns **200** and the updated item.

**Mark an item as sold out:** send the same item with `"in_stock": false`. Send `true` when it is back.

```bash
curl -X PUT http://127.0.0.1:8000/menu/2 \
  -H "Content-Type: application/json" \
  -d '{"name": "Cafe Latte", "category": "coffee", "price": 200.00, "size": "large", "is_vegan": false, "caffeine_mg": 80, "in_stock": false}'
```

### Delete

```bash
curl -i -X DELETE http://127.0.0.1:8000/menu/1
```

Returns **201** with the body `null` (`-i` shows the status line).

### Place an order

`items` is `{"item id": quantity}`. This is 2 of item 2 and 1 of item 6:

```bash
curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"items": {"2": 2, "6": 1}, "email": "name@example.com", "phone": "9876543210"}'
```

Returns **201** with the order number and the total, for example `{"id":121,"total":490.0}`.
The client never sends a price. The server reads each price from the database and works out the total itself.

### Ask Kavi

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the strongest coffee?"}'
```

Returns `{"answer": "..."}`. It can take a few seconds.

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
  -d '{"name": "Pepperoni", "category": "pizza", "price": 90.00, "size": "small"}'

# 422: required field missing (no size)
curl -i -X POST http://127.0.0.1:8000/menu \
  -H "Content-Type: application/json" \
  -d '{"name": "Mocha", "category": "coffee", "price": 210.00}'

# 422: bad filter value
curl -i "http://127.0.0.1:8000/menu?size=huge"

# 422: order without email and phone
curl -i -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"items": {"2": 1}}'
```

A 422 response has a `detail` list that names the field (`loc`) and the reason (`msg`).

## Request body fields

### Menu item (POST and PUT `/menu`)

| Field         | Type    | Required | Rule |
|---------------|---------|----------|------|
| `name`        | string  | ✅ | 1–100 characters |
| `category`    | enum    | ✅ | `coffee`, `cold_brew`, `chai`, `bakery`, `sandwich`, `french fries`, `spicy wings`, `crispy mushroom`, `seafood mix`, `milk tea`, `leamon tea`, `jasmine tea`, `tea`, `snacks` |
| `price`       | decimal | ✅ | Greater than 0, max `999.99` (2 decimal places) |
| `size`        | enum    | ✅ | `small`, `medium`, `large`, `extra_large` |
| `is_vegan`    | bool    | ❌ | Default `true` |
| `caffeine_mg` | int     | ❌ | 0 or more, default `0` |
| `in_stock`    | bool    | ❌ | Default `true`. `false` = sold out |

Responses also include `id` and `created`, which the server sets.

### Order (POST `/orders`)

| Field   | Type   | Required | Rule |
|---------|--------|----------|------|
| `items` | object | ✅ | `{item id: quantity}`, at least 1 item, each quantity 1 or more |
| `email` | string | ✅ | 5–70 characters |
| `phone` | string | ✅ | Exactly 10 characters. Send it in quotes |

### Question (POST `/ask`)

| Field      | Type   | Required | Rule |
|------------|--------|----------|------|
| `question` | string | ✅ | 1–300 characters |

## Configuration (`.env`)

| Variable              | Example              | Meaning |
|-----------------------|----------------------|---------|
| `DB_HOST`             | `127.0.0.1`          | MySQL host |
| `DB_PORT`             | `3309`               | MySQL port |
| `DB_USER`             | `coffee2`            | Database user |
| `DB_PASSWORD`         | `your_password_here` | Database password |
| `DB_NAME`             | `coffee2`            | Database name |
| `MYSQL_ROOT_PASSWORD` | `your_root_password_here` | MySQL admin password, used only by Docker |

`.env` is not committed to git (it's in `.gitignore`), so every developer creates their own.

## Request log

A middleware in `main.py` prints one line for every request: method, path, status code and time taken.

```
GET /menu 200 12.4 ms
POST /orders 201 25.1 ms
POST /orders 422 1.4 ms
```

If a request crashes (500), the terminal shows the full error. The last lines name the file, the line and the reason.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `/health` returns 503 / `Can't connect to MySQL` | Run `docker compose ps` and check that MySQL is `Up`. If not, run `docker compose up -d` and wait a few seconds. |
| `ModuleNotFoundError` | The venv isn't active: `source .venv/bin/activate`, then `pip install -r requirements.txt` |
| `Address already in use` | The app is probably already running in another terminal. Use that one, or stop it with `Ctrl + C`. |
| The app stops at startup with an Ollama error | Start Ollama, and check that both models are downloaded (`ollama list`). |
| `Order not sent, try again` on the website | Look at the uvicorn terminal. The last lines of the error say what went wrong. |
| Kavi doesn't know a new item | The chat index is built at startup. Restart the app. |
| Port 3309 is taken | Another MySQL is running. Stop it, or change the port in `docker-compose.yml` and `.env`. |
| Changed `init.sql` but the database didn't change | `init.sql` only runs the first time. See "Resetting the database" in [DATABASE.md](DATABASE.md). |
| 422 error | The request body is invalid. The error's `detail` names the field. See the fields table above. |

## Still to do

- `POST /orders` saves one row per item in the cart instead of one row per order: the `INSERT` has to move out of the `for` loop.
- `POST /orders` doesn't check `in_stock` yet. Only the website stops sold out items.
- There is no login. Anyone who can open `/docs` can add, change or delete menu items.
- Kavi doesn't know which items are sold out.
- `requirements.txt` is missing `ollama`, and still lists `loguru`, which is no longer used.
- `requirements.txt` includes `pytest`, but no tests have been written yet.
