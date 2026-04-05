import os
import requests
from fastapi import FastAPI, Request, Response, HTTPException

app = FastAPI(title="Gateway Service")

CATALOG_URL = os.getenv("CATALOG_URL", "http://localhost:8001")
ORDER_URL = os.getenv("ORDER_URL", "http://localhost:8002")

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "gateway-service",
        "catalog_url": CATALOG_URL,
        "order_url": ORDER_URL
    }

def forward_request(base_url: str, path: str, method: str, body: bytes = b"", content_type: str = None):
    url = f"{base_url}/{path}".rstrip("/")
    headers = {}
    if content_type:
        headers["Content-Type"] = content_type

    try:
        resp = requests.request(
            method=method,
            url=url,
            headers=headers,
            data=body if body else None,
            timeout=10
        )
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            media_type=resp.headers.get("content-type", "application/json")
        )
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=str(e))

@app.api_route("/catalog/{path:path}", methods=["GET"])
async def proxy_catalog(path: str, request: Request):
    return forward_request(CATALOG_URL, path, request.method)

@app.api_route("/orders/{path:path}", methods=["GET", "POST"])
async def proxy_orders(path: str, request: Request):
    body = await request.body()
    return forward_request(
        ORDER_URL,
        path,
        request.method,
        body=body,
        content_type=request.headers.get("content-type")
    )
