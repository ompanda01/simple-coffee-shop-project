# Database Guide 🗄️

Everything about this project's database is here. Commands for running the project are in [README.md](README.md).

## Overview

| Item          | Value |
|---------------|-------|
| Database      | MySQL 8.4 (Docker container `brewhaven-mysql`) |
| Host / Port   | `127.0.0.1:3309` (port 3309 on your Mac → port 3306 in the container) |
| Database name | `coffee2` |
| User / Password | `coffee2` / see `.env` |
| Root password | see `.env` |
| Data storage  | Docker volume `mysql_data` (data survives container restarts) |
| Python driver | `mysql-connector-python` |

The port is bound to `127.0.0.1` only, so other computers on the network cannot connect to it.

> ⚠️ These passwords are for local development only. Never use them in production.

## Connecting to the database

```bash
# If the mysql client is installed on your Mac
mysql -h127.0.0.1 -P3309 -ucoffee2 -p coffee2

# If it isn't, use the client inside the container
docker exec -it brewhaven-mysql mysql -ucoffee2 -p coffee2

# As root (for permissions, creating users, etc.)
docker exec -it brewhaven-mysql mysql -uroot -p
```

GUI tools (TablePlus, DBeaver, MySQL Workbench) work too: use the host, port, user and password above.

## Tables

| Table       | What it holds |
|-------------|---------------|
| `menu_item` | Everything on the menu |
| `orders`    | Orders placed on the website |

Both are defined in `init.sql`.

## Table: `menu_item`

| Column        | Type           | Default             | Rule |
|---------------|----------------|---------------------|------|
| `id`          | `INT`          | auto increment      | Primary key |
| `name`        | `VARCHAR(100)` | —                   | Required |
| `category`    | `ENUM`         | —                   | `coffee`, `cold_brew`, `chai`, `bakery`, `sandwich`, `french fries`, `spicy wings`, `crispy mushroom`, `seafood mix`, `milk tea`, `leamon tea`, `jasmine tea`, `tea`, `snacks` |
| `price`       | `DECIMAL(5,2)` | —                   | Max `999.99` |
| `size`        | `ENUM`         | —                   | `small`, `medium`, `large`, `extra_large` |
| `is_vegan`    | `BOOLEAN`      | `TRUE`              | Required |
| `caffeine_mg` | `INT`          | `0`                 | Required |
| `in_stock`    | `BOOLEAN`      | `TRUE`              | `FALSE` = sold out |
| `created`     | `TIMESTAMP`    | `CURRENT_TIMESTAMP` | Set automatically when the row is created |

Every column is `NOT NULL`.

MySQL stores `BOOLEAN` as `TINYINT(1)`, so `is_vegan` and `in_stock` show up as `1` (true) and `0` (false).

**Validation happens in two places.** `app/schemas.py` has the same rules, so bad data is stopped at the
API (with a 422 error), and if it ever reaches the database, MySQL rejects it as well.
If you change the ENUM values, change them in **both** places: `init.sql` and `schemas.py`.

**Prices use `DECIMAL`, not `FLOAT`.** Floats get money wrong
(`0.1 + 0.2 = 0.30000000000000004`). The Python side uses `Decimal` too.

### Starter data

When the database is created for the first time, `init.sql` inserts these 20 items, all in stock:

| Name | Category | Price | Size | Vegan | Caffeine (mg) |
|------|----------|-------|------|-------|---------------|
| Americano | coffee | 150.00 | medium | ✅ | 120 |
| Cafe Latte | coffee | 200.00 | large | ❌ | 80 |
| Cafe Mocha | coffee | 230.00 | large | ❌ | 95 |
| Classic Cold Brew | cold_brew | 180.00 | medium | ✅ | 180 |
| Coconut Cold Brew | cold_brew | 240.00 | extra_large | ✅ | 210 |
| Ginger Chai | chai | 90.00 | medium | ❌ | 45 |
| Milk Tea | tea | 90.00 | medium | ❌ | 40 |
| Lemon Tea | tea | 70.00 | small | ✅ | 30 |
| Jasmine Tea | tea | 100.00 | small | ✅ | 25 |
| Boba Milk Tea | tea | 180.00 | large | ❌ | 45 |
| Chocolate Muffin | bakery | 110.00 | medium | ❌ | 10 |
| Banana Walnut Bread | bakery | 130.00 | medium | ✅ | 0 |
| Veg Grilled Sandwich | sandwich | 160.00 | medium | ✅ | 0 |
| Chicken Club Sandwich | sandwich | 240.00 | large | ❌ | 0 |
| French Fries | snacks | 120.00 | medium | ✅ | 0 |
| Peri Peri Fries | snacks | 140.00 | large | ✅ | 0 |
| Spicy Wings | snacks | 220.00 | medium | ❌ | 0 |
| Crispy Mushroom | snacks | 180.00 | medium | ✅ | 0 |
| Seafood Mix | snacks | 320.00 | large | ❌ | 0 |
| Cheese Nachos | snacks | 190.00 | large | ❌ | 0 |

## Table: `orders`

| Column    | Type            | Default             | Rule |
|-----------|-----------------|---------------------|------|
| `id`      | `INT`           | auto increment      | Primary key and order number. Starts at 101 |
| `items`   | `TEXT`          | —                   | What was ordered, for example `2 x Cafe Latte, 1 x Ginger Chai` |
| `total`   | `DECIMAL(10,2)` | —                   | Worked out by the server from the `menu_item` prices |
| `email`   | `VARCHAR(70)`   | —                   | Customer's email |
| `phone`   | `VARCHAR(10)`   | —                   | Customer's 10 digit mobile number |
| `created` | `TIMESTAMP`     | `CURRENT_TIMESTAMP` | Set automatically when the order is placed |

Every column is `NOT NULL`. Orders placed before `email` and `phone` were added have empty values there.

- **Why `phone` is text:** nobody does maths with a phone number, and a number type would drop a leading 0.
- **Why the total is saved:** if a price changes later, old orders keep the amount the customer really had to pay.
- **Personal data:** this table has customers' emails and phone numbers. Don't commit a backup of it to git.

## When does `init.sql` run?

`init.sql` runs **only once**: the first time the container starts with an empty `mysql_data` volume.
If you edit `init.sql` later, the change has no effect until you reset the database.

## Resetting the database (fresh start)

```bash
docker compose down -v   # ⚠️ -v deletes the volume, so ALL data is lost
docker compose up -d     # init.sql runs again: tables + starter data
```

If you want to keep your data, take a backup first (see below).

## Backup and restore

```bash
# Backup → backup.sql
docker exec brewhaven-mysql sh -c 'mysqldump --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' > backup.sql

# Restore ← backup.sql
docker exec -i brewhaven-mysql sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < backup.sql
```

## Useful SQL commands

```sql
SHOW TABLES;
DESCRIBE menu_item;                         -- columns and types
SHOW CREATE TABLE menu_item;                -- full CREATE statement

USE coffee2;                                -- choose the database (not needed if you connected with its name)

SELECT * FROM menu_item ORDER BY id;
SELECT id, name, price, in_stock FROM menu_item;   -- only some columns
SELECT * FROM menu_item WHERE category = 'coffee' AND is_vegan = TRUE;
SELECT category, COUNT(*), AVG(price) FROM menu_item GROUP BY category;

-- Sold out, and back again
UPDATE menu_item SET in_stock = FALSE WHERE id = 2;   -- ⚠️ without WHERE, every item is sold out
UPDATE menu_item SET in_stock = TRUE  WHERE id = 2;

-- Orders
SELECT * FROM orders ORDER BY id DESC LIMIT 5;      -- the 5 newest
SELECT * FROM orders\G                              -- one column per line, easier to read

TRUNCATE TABLE menu_item;                   -- ⚠️ deletes all rows, ids restart from 1
```

## How the Python code talks to the database

All database code lives in `app/db.py`.

### Connection

`run_query()` opens a connection, runs one query and closes the connection again.
The host, port, user, password and database name come from `.env`.

- **`autocommit=True`:** every statement is saved immediately, so there's no need to call `commit()`.
- **`dictionary=True`:** each row comes back as `{"column": value}`, so the code can write `item["price"]`.
- **`FOUND_ROWS` flag:** when an `UPDATE` saves the same values again, MySQL normally reports "0 rows".
  With this flag it counts *matched* rows instead, so a PUT doesn't wrongly return 404.

There is no connection pool. That's fine for a small project; with a lot of traffic, a pool would be faster.

### `run_query(sql, params)`

Every query goes through this function. It returns a `Result` (a namedtuple):

| Field       | Used for |
|-------------|----------|
| `rows`      | Rows from a `SELECT`, as a list of `{"column": value}` dicts |
| `rowcount`  | How many rows an `UPDATE` / `DELETE` matched (if 0, the API returns 404) |
| `lastrowid` | The `id` of the row an `INSERT` created |

MySQL has no `INSERT ... RETURNING`, so after inserting, `POST /menu` reads the new row back using `lastrowid`.
`POST /orders` returns `lastrowid` as the order number.

### How an order is saved

1. The website sends item ids and quantities, for example `{"2": 2, "6": 1}`, with the email and phone.
2. For each id, `create_order()` reads the name and price from `menu_item`.
3. It adds up the total and builds the text `2 x Cafe Latte, 1 x Ginger Chai`.
4. It inserts the text, total, email and phone into `orders`.

## What is `%s` in the SQL?

Every CRUD query contains `%s`:

```python
db.run_query("DELETE FROM menu_item WHERE id = %s", (item_id,))
```

- `%s` is a **placeholder**: it means "a value goes here".
- The value always travels **separately**, in a tuple. The MySQL driver escapes it and puts it in place of `%s`.
- This protects against **SQL injection**. User input can never become part of the SQL command.
- `%s` works for every type (int, bool, string). Do **not** wrap it in quotes (`'%s'` is wrong).
- There must be as many values as `%s` placeholders, in the same order.
- Placeholders work only for **values**. You can't use them for table or column names. That's why `COLUMNS`
  is inserted with an f-string: it's fixed in the code and never comes from the user.

❌ Never write this:

```python
f"SELECT * FROM menu_item WHERE name = '{name}'"   # vulnerable to SQL injection
```

If a user sent `x' OR '1'='1` as `name`, this query would return every row.

## Changing the schema

1. Make the change in `init.sql`.
2. If ENUMs or rules changed, update `app/schemas.py` as well.
3. If you added a column, update `COLUMNS` and the INSERT/UPDATE queries in `app/main.py`.
4. Reset the database (`docker compose down -v && docker compose up -d`), or run an `ALTER TABLE` if you need to keep the data.

These are the `ALTER TABLE` commands used so far. Run them only on a database made before the change;
a new one already gets these columns from `init.sql`.

```sql
ALTER TABLE orders
ADD COLUMN email VARCHAR(70) NOT NULL,
ADD COLUMN phone VARCHAR(10) NOT NULL;

ALTER TABLE menu_item
ADD COLUMN in_stock BOOLEAN DEFAULT TRUE NOT NULL;
```

## Things to note

- There is no migration tool (such as Alembic) yet. The schema is created only by `init.sql`.
