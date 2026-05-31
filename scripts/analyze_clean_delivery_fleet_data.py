#!/usr/bin/env python3
"""
analyze_clean_delivery_fleet_data.py

Perform exploratory data analysis (EDA), cleaning, and produce visualization-ready
JSON artifacts for the Delivery Fleet project.

Outputs (written to --output-dir):
 - trucks_clean.json
 - orders_clean.json
 - eda_summary.json
 - chart_data.json
 - map_layers.json

This script produces JSON artifacts the frontend can load to render charts and map layers.
"""

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def load_json_table(path: Path) -> pd.DataFrame:
    data = json.loads(path.read_text(encoding="utf-8"))
    return pd.DataFrame(data)


def clean_trucks(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "truck_id" in df.columns:
        df = df.drop_duplicates(subset=["truck_id"])
    for col in ["current_lat", "current_lon", "capacity_kg", "available_from_min", "available_to_min"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "current_lat" in df.columns and df["current_lat"].isna().any():
        df["current_lat"] = df["current_lat"].fillna(df["current_lat"].mean())
    if "current_lon" in df.columns and df["current_lon"].isna().any():
        df["current_lon"] = df["current_lon"].fillna(df["current_lon"].mean())
    return df


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "order_id" in df.columns:
        df = df.drop_duplicates(subset=["order_id"])
    for col in ["drop_lat", "drop_lon", "weight_kg", "earliest_delivery_min", "latest_delivery_min", "service_time_minutes"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if set(["drop_lat", "drop_lon"]).issubset(df.columns):
        df = df.dropna(subset=["drop_lat", "drop_lon"])
    return df


def build_summary(trucks: pd.DataFrame, orders: pd.DataFrame) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}
    summary["num_trucks"] = int(len(trucks))
    summary["num_orders"] = int(len(orders))
    dq = {}
    dq["trucks_missing_capacity"] = int(trucks.get("capacity_kg", pd.Series()).isna().sum())
    dq["orders_missing_weight"] = int(orders.get("weight_kg", pd.Series()).isna().sum())
    if set(["earliest_delivery_min", "latest_delivery_min"]).issubset(orders.columns):
        dq["orders_with_invalid_time_window"] = int((orders["latest_delivery_min"] < orders["earliest_delivery_min"]).sum())
    else:
        dq["orders_with_invalid_time_window"] = 0
    summary["data_quality"] = dq
    stats = {}
    if "capacity_kg" in trucks.columns and len(trucks) > 0:
        stats["truck_capacity_mean"] = float(trucks["capacity_kg"].mean())
        stats["truck_capacity_std"] = float(trucks["capacity_kg"].std())
        stats["truck_capacity_min"] = float(trucks["capacity_kg"].min())
        stats["truck_capacity_max"] = float(trucks["capacity_kg"].max())
    if "weight_kg" in orders.columns and len(orders) > 0:
        stats["order_weight_mean"] = float(orders["weight_kg"].mean())
        stats["order_weight_std"] = float(orders["weight_kg"].std())
        stats["order_weight_min"] = float(orders["weight_kg"].min())
        stats["order_weight_max"] = float(orders["weight_kg"].max())
    summary["stats"] = stats
    return summary


def build_chart_data(trucks: pd.DataFrame, orders: pd.DataFrame) -> Dict[str, Any]:
    chart_data: Dict[str, Any] = {}
    if "capacity_kg" in trucks.columns and len(trucks) > 0:
        hist, bins = np.histogram(trucks["capacity_kg"].dropna(), bins="auto")
        chart_data["truck_capacity_hist"] = {"bins": bins.tolist(), "counts": hist.tolist()}
    if "weight_kg" in orders.columns and len(orders) > 0:
        hist, bins = np.histogram(orders["weight_kg"].dropna(), bins="auto")
        chart_data["order_weight_hist"] = {"bins": bins.tolist(), "counts": hist.tolist()}
    if "priority" in orders.columns:
        chart_data["priority_counts"] = orders["priority"].value_counts().to_dict()
    if set(["earliest_delivery_min", "latest_delivery_min"]).issubset(orders.columns):
        window = (orders["latest_delivery_min"] - orders["earliest_delivery_min"]).clip(lower=0)
        hist, bins = np.histogram(window.dropna(), bins=[0,60,120,180,300,600])
        chart_data["time_window_hist_minutes"] = {"bins": [0,60,120,180,300,600], "counts": hist.tolist()}
    return chart_data


def build_map_layers(trucks: pd.DataFrame, orders: pd.DataFrame) -> Dict[str, Any]:
    def truck_feature(row):
        return {
            "type": "Feature",
            "properties": {
                "id": row.get("truck_id"),
                "capacity_kg": int(row.get("capacity_kg")) if pd.notna(row.get("capacity_kg")) else None,
                "truck_type": row.get("truck_type"),
                "status": row.get("status"),
            },
            "geometry": {"type": "Point", "coordinates": [row.get("current_lon"), row.get("current_lat")]},
        }
    def order_feature(row):
        return {
            "type": "Feature",
            "properties": {
                "id": row.get("order_id"),
                "weight_kg": int(row.get("weight_kg")) if pd.notna(row.get("weight_kg")) else None,
                "earliest_delivery_min": int(row.get("earliest_delivery_min")) if pd.notna(row.get("earliest_delivery_min")) else None,
                "latest_delivery_min": int(row.get("latest_delivery_min")) if pd.notna(row.get("latest_delivery_min")) else None,
                "priority": row.get("priority"),
            },
            "geometry": {"type": "Point", "coordinates": [row.get("drop_lon"), row.get("drop_lat")]},
        }
    trucks_fc = {"type": "FeatureCollection", "features": [truck_feature(r) for r in trucks.to_dict(orient="records")]}
    orders_fc = {"type": "FeatureCollection", "features": [order_feature(r) for r in orders.to_dict(orient="records")]}
    return {"trucks": trucks_fc, "orders": orders_fc}


# ------------------ Additional validations and flags ---------------------
REQUIRED_TRUCK_FIELDS = {
    "truck_id", "current_lat", "current_lon", "capacity_kg", "available_from_min", "available_to_min",
}

REQUIRED_ORDER_FIELDS = {
    "order_id", "pickup_lat", "pickup_lon", "drop_lat", "drop_lon", "weight_kg", "earliest_delivery_min", "latest_delivery_min",
}


def validate_schema_and_ranges(trucks: pd.DataFrame, orders: pd.DataFrame) -> Dict[str, Any]:
    issues = {"trucks": [], "orders": []}

    # Truck schema
    for i, row in trucks.iterrows():
        miss = [f for f in REQUIRED_TRUCK_FIELDS if f not in row or pd.isna(row.get(f))]
        if miss:
            issues["trucks"].append({"truck_id": row.get("truck_id"), "missing_fields": miss})
        # range checks
        lat = row.get("current_lat")
        lon = row.get("current_lon")
        if pd.notna(lat) and not (5.0 <= lat <= 20.0):
            issues["trucks"].append({"truck_id": row.get("truck_id"), "lat_out_of_range": lat})
        if pd.notna(lon) and not (60.0 <= lon <= 90.0):
            issues["trucks"].append({"truck_id": row.get("truck_id"), "lon_out_of_range": lon})

    # Order schema
    for i, row in orders.iterrows():
        miss = [f for f in REQUIRED_ORDER_FIELDS if f not in row or pd.isna(row.get(f))]
        if miss:
            issues["orders"].append({"order_id": row.get("order_id"), "missing_fields": miss})
        lat = row.get("drop_lat")
        lon = row.get("drop_lon")
        if pd.notna(lat) and not (5.0 <= lat <= 20.0):
            issues["orders"].append({"order_id": row.get("order_id"), "lat_out_of_range": lat})
        if pd.notna(lon) and not (60.0 <= lon <= 90.0):
            issues["orders"].append({"order_id": row.get("order_id"), "lon_out_of_range": lon})

    return issues


def compute_capacity_capability_flags(trucks: pd.DataFrame, orders: pd.DataFrame) -> (pd.DataFrame, pd.DataFrame, Dict[str, Any]):
    trucks = trucks.copy()
    orders = orders.copy()
    flags = {"unassignable_orders": []}

    max_truck_capacity = int(trucks["capacity_kg"].max()) if "capacity_kg" in trucks.columns and len(trucks) > 0 else 0

    # For each order, check if any truck can carry it and if any truck has required capability
    order_flags = []
    utilization_list = []
    for _, order in orders.iterrows():
        oflags = []
        w = order.get("weight_kg")
        req_cap = order.get("required_capability")
        feasible_by_capacity = False
        feasible_by_capability = False
        best_util = None
        if pd.notna(w):
            for _, t in trucks.iterrows():
                cap = t.get("capacity_kg")
                if pd.notna(cap) and cap >= w:
                    feasible_by_capacity = True
                    util = float(w) / float(cap)
                    if best_util is None or util > best_util:
                        best_util = util
                # capability check
                caps = t.get("capabilities") or []
                if req_cap and req_cap in caps:
                    feasible_by_capability = True

        if not feasible_by_capacity:
            oflags.append("no_truck_with_sufficient_capacity")
            flags["unassignable_orders"].append(order.get("order_id"))
        if req_cap and not feasible_by_capability:
            oflags.append("no_truck_with_required_capability")

        utilization_list.append(best_util if best_util is not None else None)
        order_flags.append(oflags)

    orders = orders.assign(capability_feasible=[len(f)==0 for f in order_flags],
                           qa_flags=order_flags,
                           best_utilization=utilization_list)

    # For trucks, mark if they have any odd capacities
    truck_flags = []
    for _, t in trucks.iterrows():
        tflags = []
        cap = t.get("capacity_kg")
        if pd.isna(cap) or cap <= 0:
            tflags.append("invalid_capacity")
        truck_flags.append(tflags)
    trucks = trucks.assign(qa_flags=truck_flags)

    return trucks, orders, flags


def detect_outliers(trucks: pd.DataFrame, orders: pd.DataFrame) -> (pd.DataFrame, pd.DataFrame, Dict[str, Any]):
    trucks = trucks.copy()
    orders = orders.copy()
    outlier_summary = {}

    # For numeric columns, use z-score
    if "capacity_kg" in trucks.columns and len(trucks) > 0:
        cap_mean = trucks["capacity_kg"].mean()
        cap_std = trucks["capacity_kg"].std()
        trucks["capacity_zscore"] = (trucks["capacity_kg"] - cap_mean) / (cap_std if cap_std!=0 else 1)
        trucks["is_capacity_outlier"] = trucks["capacity_zscore"].abs() > 3
        outlier_summary["truck_capacity_outliers"] = int(trucks["is_capacity_outlier"].sum())

    if "weight_kg" in orders.columns and len(orders) > 0:
        wmean = orders["weight_kg"].mean()
        wstd = orders["weight_kg"].std()
        orders["weight_zscore"] = (orders["weight_kg"] - wmean) / (wstd if wstd!=0 else 1)
        orders["is_weight_outlier"] = orders["weight_zscore"].abs() > 3
        outlier_summary["order_weight_outliers"] = int(orders["is_weight_outlier"].sum())

    return trucks, orders, outlier_summary



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trucks", type=Path, required=True)
    parser.add_argument("--orders", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=False)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    trucks_df = load_json_table(args.trucks)
    orders_df = load_json_table(args.orders)

    trucks_clean = clean_trucks(trucks_df)
    orders_clean = clean_orders(orders_df)

    if not trucks_clean.empty and not orders_clean.empty:
        truck_coords = trucks_clean[["current_lat", "current_lon"]].to_numpy()
        nearest = []
        for _, order in orders_clean.iterrows():
            pick_lat = order.get("pickup_lat") if "pickup_lat" in order else order.get("drop_lat")
            pick_lon = order.get("pickup_lon") if "pickup_lon" in order else order.get("drop_lon")
            dists = [haversine_km(tr[0], tr[1], pick_lat, pick_lon) for tr in truck_coords]
            nearest.append(float(np.nanmin(dists)))
        orders_clean = orders_clean.assign(nearest_truck_km=nearest)
    # Schema and range validation
    schema_issues = validate_schema_and_ranges(trucks_clean, orders_clean)

    # Capacity and capability feasibility checks; add per-order flags and best_utilization
    trucks_flagged, orders_flagged, feasibility_flags = compute_capacity_capability_flags(trucks_clean, orders_clean)

    # Outlier detection
    trucks_flagged, orders_flagged, outlier_summary = detect_outliers(trucks_flagged, orders_flagged)

    # Compute additional chart data: nearest distance distribution and utilization distribution
    chart_data = build_chart_data(trucks_flagged, orders_flagged)
    if "nearest_truck_km" in orders_flagged.columns:
        hist, bins = np.histogram(orders_flagged["nearest_truck_km"].dropna(), bins="auto")
        chart_data["nearest_truck_km_hist"] = {"bins": bins.tolist(), "counts": hist.tolist()}

    if "best_utilization" in orders_flagged.columns:
        util_vals = [u for u in orders_flagged["best_utilization"].tolist() if u is not None]
        if util_vals:
            hist, bins = np.histogram(util_vals, bins=[0,0.25,0.5,0.75,1.0])
            chart_data["best_utilization_hist"] = {"bins": [0,0.25,0.5,0.75,1.0], "counts": hist.tolist()}

    eda_summary = build_summary(trucks_flagged, orders_flagged)
    # augment eda summary with validation and outlier info
    eda_summary.setdefault("validation", {})
    eda_summary["validation"]["schema_issues"] = schema_issues
    eda_summary["validation"]["feasibility_flags"] = feasibility_flags
    eda_summary["validation"]["outlier_summary"] = outlier_summary

    map_layers = build_map_layers(trucks_flagged, orders_flagged)

    # Write cleaned datasets and artifacts using JSON dumps from records
    (args.output_dir / "trucks_clean.json").write_text(json.dumps(trucks_flagged.to_dict(orient="records"), indent=2), encoding="utf-8")
    (args.output_dir / "orders_clean.json").write_text(json.dumps(orders_flagged.to_dict(orient="records"), indent=2), encoding="utf-8")
    (args.output_dir / "eda_summary.json").write_text(json.dumps(eda_summary, indent=2), encoding="utf-8")
    (args.output_dir / "chart_data.json").write_text(json.dumps(chart_data, indent=2), encoding="utf-8")
    (args.output_dir / "map_layers.json").write_text(json.dumps(map_layers, indent=2), encoding="utf-8")

    print("EDA and cleaning complete. Outputs written to:")
    for p in ["trucks_clean.json", "orders_clean.json", "eda_summary.json", "chart_data.json", "map_layers.json"]:
        print(" -", args.output_dir / p)


if __name__ == "__main__":
    main()
