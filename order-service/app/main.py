import os
import time
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Order Service")

CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:8001")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ordersdb")
DB_USER = os.getenv("DB_USER", "ordersuser")
DB_PASSWORD = os.getenv("DB_PASSWORD", "orderspass")

class OrderCreate(BaseModel):
    product_id: int
    quantity: int

def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

def init_db():
    for _ in range(20):
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    product_id INTEGER NOT NULL,
                    product_name TEXT NOT NULL,
                    unit_price INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    total_price INTEGER NOT NULL
                )
            """)
            conn.commit()
            cur.close()
            conn.close()
            return
        except Exception:
            time.sleep(2)
    raise RuntimeError("Database initialization failed")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "order-service",
        "catalog_url": CATALOG_URL,
        "db_host": DB_HOST,
        "db_name": DB_NAME
    }

@app.get("/catalog-products")
def catalog_products():
    try:
        response = requests.get(f"{CATALOG_URL}/products", timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Catalog service unavailable: {str(e)}")

@app.get("/orders")
def get_orders():
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT id, product_id, product_name, unit_price, quantity, total_price
            FROM orders
            ORDER BY id
        """)
        orders = cur.fetchall()
        cur.close()
        conn.close()
        return {"orders": orders}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.post("/orders")
def create_order(order: OrderCreate):
    try:
        response = requests.get(f"{CATALOG_URL}/products", timeout=5)
        response.raise_for_status()
        products = response.json().get("products", [])
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Catalog service unavailable: {str(e)}")

    product = next((p for p in products if p["id"] == order.product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            INSERT INTO orders (product_id, product_name, unit_price, quantity, total_price)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, product_id, product_name, unit_price, quantity, total_price
        """, (
            product["id"],
            product["name"],
            product["price"],
            order.quantity,
            product["price"] * order.quantity
        ))
        new_order = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        return new_order
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
