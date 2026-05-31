#!/usr/bin/env python3
"""
prepare_delivery_fleet_data.py

Data preparation script for the Delivery Fleet Resource Allocation Engine assignment.

Purpose
-------
The interview assignment does not provide data. This script prepares a local dataset
for the chosen domain:

    Delivery Fleet: Trucks assigned to delivery orders

It supports two modes:

1. Solomon VRPTW mode:
   - Reads a Solomon VRPTW benchmark .txt file.
   - Converts customers into delivery orders.
   - Derives trucks/resources from depot and vehicle capacity information.

2. Demo mode:
   - Generates a small deterministic demo dataset when the raw Solomon file is not available.
   - Useful for quickly running the backend/frontend locally.

Output files
------------
By default, the script writes:

    backend/data/trucks.json
    backend/data/orders.json
    backend/data/dataset_metadata.json

Recommended usage
-----------------

From the project root:

    python scripts/prepare_delivery_fleet_data.py \
        --input backend/data/raw/solomon_c101.txt \
        --output-dir backend/data \
        --num-trucks 10 \
        --max-orders 40

If you do not have the Solomon file yet:

    python scripts/prepare_delivery_fleet_data.py \
        --demo \
        --output-dir backend/data \
        --num-trucks 10 \
        --max-orders 40

Expected Solomon row format
---------------------------
Most Solomon VRPTW files contain customer rows like:

    CUST NO.   XCOORD.   YCOORD.   DEMAND   READY TIME   DUE DATE   SERVICE TIME

Example:

    0  40  50   0   0  1236   0
    1  45  68  10 912   967  90

The row with customer id 0 is treated as the depot.

Notes
-----
Solomon coordinates are synthetic Euclidean coordinates, not real latitude/longitude.
For map visualization, this script maps those coordinates into a small bounding box
around Bangalore, India by default.

This is suitable for a local visual demo because it preserves relative spatial structure
while giving the React Leaflet map valid geographic coordinates.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class SolomonRecord:
    customer_id: int
    x: float
    y: float
    demand: float
    ready_time: float
    due_date: float
    service_time: float


@dataclass
class Truck:
    truck_id: str
    current_lat: float
    current_lon: float
    capacity_kg: int
    available_from_min: int
    available_to_min: int
    available_from: str
    available_to: str
    capabilities: List[str]
    truck_type: str
    status: str


@dataclass
class DeliveryOrder:
    order_id: str
    pickup_lat: float
    pickup_lon: float
    drop_lat: float
    drop_lon: float
    weight_kg: int
    earliest_delivery_min: int
    latest_delivery_min: int
    earliest_delivery_time: str
    latest_delivery_time: str
    service_time_minutes: int
    required_capability: str
    priority: str


# ---------------------------------------------------------------------------
# Time and coordinate helpers
# ---------------------------------------------------------------------------


def minutes_to_hhmm(minutes: int, base_hour: int = 8) -> str:
    """
    Convert benchmark minutes into a display-friendly clock time.

    Solomon times are usually abstract planning minutes. We map 0 to 08:00
    for easier UI display.
    """
    total_minutes = base_hour * 60 + int(minutes)
    hour = (total_minutes // 60) % 24
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"


def scale_to_geo(
    x: float,
    y: float,
    min_x: float,
    max_x: float,
    min_y: float,
    max_y: float,
    center_lat: float = 12.9716,
    center_lon: float = 77.5946,
    lat_span: float = 0.22,
    lon_span: float = 0.28,
) -> Tuple[float, float]:
    """
    Convert synthetic x/y coordinates into approximate latitude/longitude.

    This is only for visualization. It preserves the relative spatial layout
    but does not claim the points are real-world customer locations.
    """
    if math.isclose(max_x, min_x):
        x_norm = 0.5
    else:
        x_norm = (x - min_x) / (max_x - min_x)

    if math.isclose(max_y, min_y):
        y_norm = 0.5
    else:
        y_norm = (y - min_y) / (max_y - min_y)

    lat = center_lat + (y_norm - 0.5) * lat_span
    lon = center_lon + (x_norm - 0.5) * lon_span
    return round(lat, 6), round(lon, 6)


def classify_truck_type(capacity_kg: int) -> str:
    if capacity_kg <= 100:
        return "light"
    if capacity_kg <= 250:
        return "medium"
    return "heavy"


def capability_for_weight(weight_kg: int) -> str:
    """
    Simple derived capability for the demo.
    Can be extended later for refrigerated, fragile, hazardous, etc.
    """
    if weight_kg > 180:
        return "heavy_delivery"
    return "standard_delivery"


def priority_from_time_window(earliest: int, latest: int) -> str:
    window = latest - earliest
    if window <= 120:
        return "high"
    if window <= 300:
        return "medium"
    return "normal"


# ---------------------------------------------------------------------------
# Solomon parser
# ---------------------------------------------------------------------------


def parse_vehicle_capacity(lines: Iterable[str], default_capacity: int = 200) -> int:
    """
    Parse vehicle capacity from Solomon file.

    Many Solomon files include a section like:

        VEHICLE
        NUMBER     CAPACITY
        25         200

    This function looks for the first line with two integers after a line containing CAPACITY.
    """
    lines = list(lines)
    for idx, line in enumerate(lines):
        if "CAPACITY" in line.upper():
            for candidate in lines[idx + 1 : idx + 6]:
                parts = candidate.strip().split()
                numbers = []
                for p in parts:
                    try:
                        numbers.append(int(float(p)))
                    except ValueError:
                        pass

                if len(numbers) >= 2:
                    return numbers[1]

    return default_capacity


def parse_solomon_file(input_path: Path) -> Tuple[List[SolomonRecord], int]:
    """
    Parse a Solomon VRPTW benchmark file.
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    text = input_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    vehicle_capacity = parse_vehicle_capacity(lines)

    records: List[SolomonRecord] = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        parts = stripped.split()

        # Customer rows are usually seven numeric columns.
        if len(parts) < 7:
            continue

        try:
            customer_id = int(float(parts[0]))
            x = float(parts[1])
            y = float(parts[2])
            demand = float(parts[3])
            ready_time = float(parts[4])
            due_date = float(parts[5])
            service_time = float(parts[6])
        except ValueError:
            continue

        records.append(
            SolomonRecord(
                customer_id=customer_id,
                x=x,
                y=y,
                demand=demand,
                ready_time=ready_time,
                due_date=due_date,
                service_time=service_time,
            )
        )

    if not records:
        raise ValueError(
            "No Solomon customer records found. Expected rows like: "
            "'0 40 50 0 0 1236 0'."
        )

    depot_records = [r for r in records if r.customer_id == 0]
    if not depot_records:
        raise ValueError("No depot row found. Expected a customer_id 0 row.")

    return records, vehicle_capacity


# ---------------------------------------------------------------------------
# Demo dataset
# ---------------------------------------------------------------------------


def generate_demo_solomon_like_records(max_orders: int, seed: int = 42) -> Tuple[List[SolomonRecord], int]:
    """
    Generate deterministic demo records with one depot and N customers.

    This keeps the project runnable before downloading the benchmark file.
    """
    random.seed(seed)

    vehicle_capacity = 200
    records: List[SolomonRecord] = [
        SolomonRecord(
            customer_id=0,
            x=50.0,
            y=50.0,
            demand=0,
            ready_time=0,
            due_date=600,
            service_time=0,
        )
    ]

    for i in range(1, max_orders + 1):
        x = random.uniform(5, 95)
        y = random.uniform(5, 95)
        demand = random.choice([10, 15, 20, 25, 30, 40, 50, 60])
        ready = random.choice([0, 30, 60, 90, 120, 180, 240, 300])
        window = random.choice([120, 180, 240, 300])
        due = min(600, ready + window)
        service = random.choice([10, 15, 20, 30])

        records.append(
            SolomonRecord(
                customer_id=i,
                x=x,
                y=y,
                demand=demand,
                ready_time=ready,
                due_date=due,
                service_time=service,
            )
        )

    return records, vehicle_capacity


# ---------------------------------------------------------------------------
# Transformation logic
# ---------------------------------------------------------------------------


def build_trucks(
    depot: SolomonRecord,
    vehicle_capacity: int,
    num_trucks: int,
    min_x: float,
    max_x: float,
    min_y: float,
    max_y: float,
    jitter: float = 0.006,
    seed: int = 42,
) -> List[Truck]:
    """
    Generate truck resources from depot information.

    Trucks start near the depot. A slight location jitter is added so that
    markers do not overlap completely in the UI.
    """
    random.seed(seed)

    depot_lat, depot_lon = scale_to_geo(
        depot.x,
        depot.y,
        min_x=min_x,
        max_x=max_x,
        min_y=min_y,
        max_y=max_y,
    )

    trucks: List[Truck] = []
    capacity_variants = [
        int(vehicle_capacity * 0.75),
        int(vehicle_capacity),
        int(vehicle_capacity * 1.25),
    ]

    for i in range(1, num_trucks + 1):
        capacity = capacity_variants[(i - 1) % len(capacity_variants)]
        truck_type = classify_truck_type(capacity)

        capabilities = ["standard_delivery", "dry_goods"]
        if truck_type == "heavy":
            capabilities.append("heavy_delivery")

        lat = round(depot_lat + random.uniform(-jitter, jitter), 6)
        lon = round(depot_lon + random.uniform(-jitter, jitter), 6)

        available_from_min = int(depot.ready_time)
        available_to_min = int(depot.due_date)

        trucks.append(
            Truck(
                truck_id=f"T{i:03d}",
                current_lat=lat,
                current_lon=lon,
                capacity_kg=capacity,
                available_from_min=available_from_min,
                available_to_min=available_to_min,
                available_from=minutes_to_hhmm(available_from_min),
                available_to=minutes_to_hhmm(available_to_min),
                capabilities=capabilities,
                truck_type=truck_type,
                status="available",
            )
        )

    return trucks


def build_orders(
    records: List[SolomonRecord],
    depot: SolomonRecord,
    max_orders: int,
    min_x: float,
    max_x: float,
    min_y: float,
    max_y: float,
) -> List[DeliveryOrder]:
    """
    Convert Solomon customer records into delivery orders.
    """
    pickup_lat, pickup_lon = scale_to_geo(
        depot.x,
        depot.y,
        min_x=min_x,
        max_x=max_x,
        min_y=min_y,
        max_y=max_y,
    )

    customers = [r for r in records if r.customer_id != 0]
    customers = customers[:max_orders]

    orders: List[DeliveryOrder] = []

    for customer in customers:
        drop_lat, drop_lon = scale_to_geo(
            customer.x,
            customer.y,
            min_x=min_x,
            max_x=max_x,
            min_y=min_y,
            max_y=max_y,
        )

        weight = int(customer.demand)
        earliest = int(customer.ready_time)
        latest = int(customer.due_date)

        orders.append(
            DeliveryOrder(
                order_id=f"O{customer.customer_id:03d}",
                pickup_lat=pickup_lat,
                pickup_lon=pickup_lon,
                drop_lat=drop_lat,
                drop_lon=drop_lon,
                weight_kg=weight,
                earliest_delivery_min=earliest,
                latest_delivery_min=latest,
                earliest_delivery_time=minutes_to_hhmm(earliest),
                latest_delivery_time=minutes_to_hhmm(latest),
                service_time_minutes=int(customer.service_time),
                required_capability=capability_for_weight(weight),
                priority=priority_from_time_window(earliest, latest),
            )
        )

    return orders


def prepare_dataset(
    input_path: Optional[Path],
    output_dir: Path,
    num_trucks: int,
    max_orders: int,
    demo: bool,
    seed: int,
) -> None:
    """
    Main data preparation function.
    """
    if demo:
        records, vehicle_capacity = generate_demo_solomon_like_records(max_orders=max_orders, seed=seed)
        source_name = "generated_demo_data"
    else:
        if input_path is None:
            raise ValueError("input_path is required unless --demo is used.")
        records, vehicle_capacity = parse_solomon_file(input_path)
        source_name = str(input_path)

    depot = next(r for r in records if r.customer_id == 0)

    min_x = min(r.x for r in records)
    max_x = max(r.x for r in records)
    min_y = min(r.y for r in records)
    max_y = max(r.y for r in records)

    trucks = build_trucks(
        depot=depot,
        vehicle_capacity=vehicle_capacity,
        num_trucks=num_trucks,
        min_x=min_x,
        max_x=max_x,
        min_y=min_y,
        max_y=max_y,
        seed=seed,
    )

    orders = build_orders(
        records=records,
        depot=depot,
        max_orders=max_orders,
        min_x=min_x,
        max_x=max_x,
        min_y=min_y,
        max_y=max_y,
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    trucks_path = output_dir / "trucks.json"
    orders_path = output_dir / "orders.json"
    metadata_path = output_dir / "dataset_metadata.json"

    trucks_path.write_text(
        json.dumps([asdict(t) for t in trucks], indent=2),
        encoding="utf-8",
    )

    orders_path.write_text(
        json.dumps([asdict(o) for o in orders], indent=2),
        encoding="utf-8",
    )

    metadata = {
        "dataset_source": source_name,
        "domain": "Delivery Fleet - Trucks assigned to delivery orders",
        "resource_entity": "Truck",
        "request_entity": "DeliveryOrder",
        "assignment_entity": "Generated later by allocation algorithms",
        "num_trucks": len(trucks),
        "num_orders": len(orders),
        "vehicle_capacity_from_source": vehicle_capacity,
        "coordinate_note": (
            "Solomon x/y coordinates were scaled into an approximate Bangalore "
            "latitude/longitude bounding box for local map visualization."
        ),
        "important_scope_note": (
            "This dataset supports truck-to-order allocation. It does not represent "
            "full multi-stop route optimization."
        ),
    }

    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("Data preparation completed successfully.")
    print(f"Trucks written to:   {trucks_path}")
    print(f"Orders written to:   {orders_path}")
    print(f"Metadata written to: {metadata_path}")
    print()
    print(f"Number of trucks: {len(trucks)}")
    print(f"Number of orders: {len(orders)}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare Delivery Fleet dataset from Solomon VRPTW or generated demo data."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Path to raw Solomon VRPTW .txt file. Not required when --demo is used.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("backend/data"),
        help="Directory where trucks.json, orders.json, and metadata will be written.",
    )

    parser.add_argument(
        "--num-trucks",
        type=int,
        default=10,
        help="Number of truck resources to generate.",
    )

    parser.add_argument(
        "--max-orders",
        type=int,
        default=40,
        help="Maximum number of customer records to convert into delivery orders.",
    )

    parser.add_argument(
        "--demo",
        action="store_true",
        help="Generate deterministic demo data instead of reading a Solomon file.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed used for demo data and truck marker jitter.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.num_trucks <= 0:
        raise ValueError("--num-trucks must be greater than zero.")

    if args.max_orders <= 0:
        raise ValueError("--max-orders must be greater than zero.")

    prepare_dataset(
        input_path=args.input,
        output_dir=args.output_dir,
        num_trucks=args.num_trucks,
        max_orders=args.max_orders,
        demo=args.demo,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
