from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Delivery Fleet Resource Allocation API",
    description="Serve generated trucks, orders, and dataset metadata for local demo workflows.",
    version="0.1.0",
)

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_json_file(filename: str) -> Any:
    path = DATA_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Data file not found: {filename}")

    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "delivery-fleet-api"}


@app.get("/api/trucks")
def get_trucks() -> Any:
    return load_json_file("trucks.json")


@app.get("/api/orders")
def get_orders() -> Any:
    return load_json_file("orders.json")


@app.get("/api/metadata")
def get_metadata() -> Any:
    return load_json_file("dataset_metadata.json")
