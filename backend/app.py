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
    # Prefer processed cleaned file when available
    processed = DATA_DIR / "processed" / "trucks_clean.json"
    if processed.exists():
        return json.loads(processed.read_text(encoding="utf-8"))
    return load_json_file("trucks.json")


@app.get("/api/orders")
def get_orders() -> Any:
    processed = DATA_DIR / "processed" / "orders_clean.json"
    if processed.exists():
        return json.loads(processed.read_text(encoding="utf-8"))
    return load_json_file("orders.json")


@app.get("/api/metadata")
def get_metadata() -> Any:
    # metadata is not transformed for EDA, but if processed metadata exists prefer it
    processed = DATA_DIR / "processed" / "eda_summary.json"
    if processed.exists():
        # return the original metadata plus EDA summary under a key
        meta = load_json_file("dataset_metadata.json")
        try:
            eda = json.loads(processed.read_text(encoding="utf-8"))
            meta["eda_summary"] = eda
        except Exception:
            pass
        return meta
    return load_json_file("dataset_metadata.json")


@app.get("/api/eda/summary")
def get_eda_summary() -> Any:
    path = DATA_DIR / "processed" / "eda_summary.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="EDA summary not found. Run the analysis script.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/eda/data-quality")
def get_eda_data_quality() -> Any:
    path = DATA_DIR / "processed" / "eda_summary.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="EDA summary not found. Run the analysis script.")
    eda = json.loads(path.read_text(encoding="utf-8"))
    return eda.get("data_quality", {})


@app.get("/api/eda/charts")
def get_eda_charts() -> Any:
    path = DATA_DIR / "processed" / "chart_data.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Chart data not found. Run the analysis script.")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/eda/map-layers")
def get_eda_map_layers() -> Any:
    path = DATA_DIR / "processed" / "map_layers.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Map layers not found. Run the analysis script.")
    return json.loads(path.read_text(encoding="utf-8"))
