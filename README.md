# Delivery Fleet Resource Allocation Engine

A scaffolded repository for a Delivery Fleet assignment. It includes:

- Data preparation script for Solomon VRPTW-style or demo delivery datasets
- FastAPI backend serving trucks/orders data
- Simple JSON dataset output under `backend/data`

## Setup

1. Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Generate dataset

Use the data preparation script to create `backend/data/trucks.json`, `backend/data/orders.json`, and `backend/data/dataset_metadata.json`.

Demo mode:

```bash
python scripts/prepare_delivery_fleet_data.py --demo --output-dir backend/data --num-trucks 10 --max-orders 40
```

With a Solomon VRPTW file:

```bash
python scripts/prepare_delivery_fleet_data.py --input backend/data/raw/solomon_c101.txt --output-dir backend/data --num-trucks 10 --max-orders 40
```

## Run backend

```bash
uvicorn backend.app:app --reload
```

Then open `http://127.0.0.1:8000/docs` for the API docs.

## API Endpoints

- `GET /api/health`
- `GET /api/trucks`
- `GET /api/orders`
- `GET /api/metadata`

## Git

This repository is ready for `git init`, commit, and push when you're ready.
