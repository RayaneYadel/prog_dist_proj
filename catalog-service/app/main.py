from fastapi import FastAPI

app = FastAPI(title="Catalog Service")

PRODUCTS = [
    {"id": 1, "name": "Laptop", "price": 1200},
    {"id": 2, "name": "Mouse", "price": 25},
    {"id": 3, "name": "Keyboard", "price": 75}
]

@app.get("/health")
def health():
    return {"status": "ok", "service": "catalog-service"}

@app.get("/products")
def get_products():
    return {"products": PRODUCTS}
