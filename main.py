"""Inventory Management API - FastAPI + built-in sqlite3 (no SQLAlchemy)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
DB_PATH = BASE / "inventory.db"
app = FastAPI(title="Inventory Management")


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT '',
            supplier TEXT NOT NULL DEFAULT '',
            quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
            reorder_level INTEGER NOT NULL DEFAULT 5,
            price REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            balance INTEGER NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)


init_db()


class ProductIn(BaseModel):
    sku: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=120)
    category: str = ""
    supplier: str = ""
    quantity: int = Field(0, ge=0)
    reorder_level: int = Field(5, ge=0)
    price: float = Field(0, ge=0)


class StockIn(BaseModel):
    type: Literal["IN", "OUT", "ADJUST"]
    quantity: int = Field(..., ge=0)
    note: str = ""


def get_product(c, pid):
    row = c.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    if not row:
        raise HTTPException(404, "Product not found")
    return row


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/stats")
def stats():
    with db() as c:
        r = c.execute("""
            SELECT COUNT(*) AS products,
                   COALESCE(SUM(quantity), 0) AS units,
                   COALESCE(SUM(quantity * price), 0) AS value,
                   COALESCE(SUM(quantity <= reorder_level), 0) AS low_stock
            FROM products""").fetchone()
        return dict(r)


@app.get("/api/products")
def list_products(search: str = "", low_stock: bool = False):
    sql, args = "SELECT * FROM products WHERE 1=1", []
    if search:
        sql += " AND (name LIKE ? OR sku LIKE ? OR category LIKE ?)"
        args += [f"%{search}%"] * 3
    if low_stock:
        sql += " AND quantity <= reorder_level"
    with db() as c:
        return [dict(r) for r in c.execute(sql + " ORDER BY name COLLATE NOCASE", args)]


@app.post("/api/products", status_code=201)
def create_product(p: ProductIn):
    with db() as c:
        try:
            cur = c.execute(
                "INSERT INTO products (sku, name, category, supplier, quantity, reorder_level, price) "
                "VALUES (?,?,?,?,?,?,?)",
                (p.sku.strip(), p.name.strip(), p.category, p.supplier,
                 p.quantity, p.reorder_level, p.price))
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"SKU '{p.sku}' already exists")
        if p.quantity > 0:
            c.execute("INSERT INTO movements (product_id, type, quantity, balance, note) "
                      "VALUES (?, 'IN', ?, ?, 'Initial stock')", (cur.lastrowid, p.quantity, p.quantity))
        return dict(get_product(c, cur.lastrowid))


@app.put("/api/products/{pid}")
def update_product(pid: int, p: ProductIn):
    with db() as c:
        get_product(c, pid)
        try:
            c.execute("UPDATE products SET sku=?, name=?, category=?, supplier=?, "
                      "reorder_level=?, price=? WHERE id=?",
                      (p.sku.strip(), p.name.strip(), p.category, p.supplier,
                       p.reorder_level, p.price, pid))
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"SKU '{p.sku}' already exists")
        return dict(get_product(c, pid))


@app.delete("/api/products/{pid}")
def delete_product(pid: int):
    with db() as c:
        get_product(c, pid)
        c.execute("DELETE FROM products WHERE id = ?", (pid,))
    return {"deleted": pid}


@app.post("/api/products/{pid}/stock")
def adjust_stock(pid: int, s: StockIn):
    with db() as c:
        prod = get_product(c, pid)
        cur = prod["quantity"]
        if s.type == "IN":
            new = cur + s.quantity
        elif s.type == "OUT":
            if s.quantity > cur:
                raise HTTPException(400, f"Only {cur} in stock; cannot remove {s.quantity}")
            new = cur - s.quantity
        else:
            new = s.quantity
        if s.type != "ADJUST" and s.quantity == 0:
            raise HTTPException(400, "Quantity must be greater than 0")
        c.execute("UPDATE products SET quantity = ? WHERE id = ?", (new, pid))
        c.execute("INSERT INTO movements (product_id, type, quantity, balance, note) VALUES (?,?,?,?,?)",
                  (pid, s.type, s.quantity, new, s.note))
        return dict(get_product(c, pid))


@app.get("/api/movements")
def list_movements(product_id: Optional[int] = None, limit: int = Query(100, le=500)):
    sql = ("SELECT m.*, p.name, p.sku FROM movements m "
           "JOIN products p ON p.id = m.product_id")
    args = []
    if product_id:
        sql += " WHERE m.product_id = ?"
        args.append(product_id)
    sql += " ORDER BY m.id DESC LIMIT ?"
    with db() as c:
        return [dict(r) for r in c.execute(sql, args + [limit])]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
