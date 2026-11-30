"""
CitySupply Week 3: repeatable data pipeline and baseline metrics.

Run from the project root:
    python run_pipeline.py

The script reads the three CSV files from ./data, validates them, calculates
overall, supplier, monthly and route-level metrics, and writes reports to
./outputs.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "outputs"

REQUIRED_COLUMNS = {
    "routes": {
        "route_id", "route_name", "supplier_id", "source_city",
        "destination_city", "distance_km", "standard_transit_days",
        "carrier_type",
    },
    "journeys": {
        "record_id", "po_number", "route_id", "supplier_id",
        "order_date", "quantity_ordered", "quantity_delivered",
        "is_on_time", "is_in_full", "otif", "defect_rate",
        "lead_time_days", "variance_days",
    },
    "summary": {
        "supplier_id", "supplier_name", "month_year", "total_shipments",
        "otif_count", "otif_rate", "avg_lead_time_days",
        "avg_variance_days", "defect_count", "defect_rate",
    },
}

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)
logger = logging.getLogger("citysupply_pipeline")


def load_data(data_dir: Path = DATA_DIR) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read the route, journey and supplier-summary CSV files."""
    files = {
        "routes": data_dir / "da_bus_routes.csv",
        "journeys": data_dir / "da_journey_records.csv",
        "summary": data_dir / "da_ridership_summary.csv",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Required dataset file(s) not found: " + ", ".join(missing)
            + ". Place all three CSV files in the data/ folder."
        )

    routes = pd.read_csv(files["routes"])
    journeys = pd.read_csv(files["journeys"])
    summary = pd.read_csv(files["summary"])

    journeys["order_date"] = pd.to_datetime(
        journeys["order_date"], errors="coerce"
    )
    return routes, journeys, summary


def validate_required_columns(
    routes: pd.DataFrame,
    journeys: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    """Fail early if a source file is missing a field used by the pipeline."""
    datasets = {"routes": routes, "journeys": journeys, "summary": summary}
    problems = []
    for name, frame in datasets.items():
        missing = REQUIRED_COLUMNS[name] - set(frame.columns)
        if missing:
            problems.append(f"{name}: {sorted(missing)}")
    if problems:
        raise ValueError("Missing required column(s): " + "; ".join(problems))


def validate_data(
    routes: pd.DataFrame,
    journeys: pd.DataFrame,
    summary: pd.DataFrame,
) -> Dict:
    """Return completeness, duplicate, key-coverage and range checks."""
    validate_required_columns(routes, journeys, summary)

    unmatched_route_rows = journeys.loc[
        ~journeys["route_id"].isin(routes["route_id"])
    ]
    suppliers_in_journeys = set(journeys["supplier_id"].dropna())
    suppliers_in_summary = set(summary["supplier_id"].dropna())

    checks = {
        "dataset_rows": {
            "routes": int(len(routes)),
            "journeys": int(len(journeys)),
            "supplier_monthly_summary": int(len(summary)),
        },
        "missing_values": {
            "routes": int(routes.isna().sum().sum()),
            "journeys": int(journeys.isna().sum().sum()),
            "supplier_monthly_summary": int(summary.isna().sum().sum()),
        },
        "duplicate_rows": {
            "routes": int(routes.duplicated().sum()),
            "journeys": int(journeys.duplicated().sum()),
            "supplier_monthly_summary": int(summary.duplicated().sum()),
        },
        "unmatched_journey_route_rows": int(len(unmatched_route_rows)),
        "journey_supplier_count": int(len(suppliers_in_journeys)),
        "summary_supplier_count": int(len(suppliers_in_summary)),
        "journey_suppliers_absent_from_summary": sorted(
            suppliers_in_journeys - suppliers_in_summary
        ),
        "invalid_order_dates": int(journeys["order_date"].isna().sum()),
        "nonpositive_order_quantities": int(
            (journeys["quantity_ordered"] <= 0).sum()
        ),
    }
    return checks


def calculate_overall_metrics(journeys: pd.DataFrame) -> Dict:
    """Calculate delivery reliability, quantity fulfilment and lead-time KPIs."""
    total_orders = len(journeys)
    total_ordered = float(journeys["quantity_ordered"].sum())
    total_delivered = float(journeys["quantity_delivered"].sum())

    if total_orders == 0:
        raise ValueError("Journey dataset is empty; baseline metrics cannot be calculated.")

    return {
        "total_orders": int(total_orders),
        "otif_orders": int(journeys["otif"].sum()),
        "otif_rate_pct": round(float(journeys["otif"].mean() * 100), 2),
        "on_time_orders": int(journeys["is_on_time"].sum()),
        "on_time_rate_pct": round(float(journeys["is_on_time"].mean() * 100), 2),
        "in_full_orders": int(journeys["is_in_full"].sum()),
        "in_full_rate_pct": round(float(journeys["is_in_full"].mean() * 100), 2),
        "quantity_ordered": total_ordered,
        "quantity_delivered": total_delivered,
        "quantity_fulfilment_pct": (
            round(total_delivered / total_ordered * 100, 2)
            if total_ordered else None
        ),
        "average_lead_time_days": round(
            float(journeys["lead_time_days"].mean()), 2
        ),
        "average_delivery_variance_days": round(
            float(journeys["variance_days"].mean()), 2
        ),
        "average_recorded_defect_rate": round(
            float(journeys["defect_rate"].mean()), 2
        ),
    }


def build_supplier_metrics(journeys: pd.DataFrame) -> pd.DataFrame:
    """Summarise delivery KPIs by supplier."""
    result = journeys.groupby("supplier_id").agg(
        total_orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        On_Time_Rate=("is_on_time", "mean"),
        In_Full_Rate=("is_in_full", "mean"),
        Avg_Lead_Time_Days=("lead_time_days", "mean"),
        Avg_Defect_Rate=("defect_rate", "mean"),
    ).reset_index()

    rates = ["OTIF_Rate", "On_Time_Rate", "In_Full_Rate"]
    result[rates] = (result[rates] * 100).round(2)
    other = ["Avg_Lead_Time_Days", "Avg_Defect_Rate"]
    result[other] = result[other].round(2)
    return result.sort_values("OTIF_Rate", ascending=False)


def build_monthly_metrics(journeys: pd.DataFrame) -> pd.DataFrame:
    """Summarise delivery KPIs by order month."""
    valid = journeys.dropna(subset=["order_date"]).copy()
    valid["Month"] = valid["order_date"].dt.to_period("M").astype(str)

    result = valid.groupby("Month").agg(
        Total_Orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        On_Time_Rate=("is_on_time", "mean"),
        Avg_Lead_Time_Days=("lead_time_days", "mean"),
        Avg_Defect_Rate=("defect_rate", "mean"),
    ).reset_index()

    result[["OTIF_Rate", "On_Time_Rate"]] = (
        result[["OTIF_Rate", "On_Time_Rate"]] * 100
    ).round(2)
    result[["Avg_Lead_Time_Days", "Avg_Defect_Rate"]] = (
        result[["Avg_Lead_Time_Days", "Avg_Defect_Rate"]].round(2)
    )
    return result


def build_route_metrics(
    routes: pd.DataFrame, journeys: pd.DataFrame
) -> pd.DataFrame:
    """Summarise delivery KPIs by route and append route attributes."""
    result = journeys.groupby("route_id").agg(
        Total_Orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        On_Time_Rate=("is_on_time", "mean"),
        Avg_Lead_Time_Days=("lead_time_days", "mean"),
        Avg_Defect_Rate=("defect_rate", "mean"),
    ).reset_index()

    result[["OTIF_Rate", "On_Time_Rate"]] = (
        result[["OTIF_Rate", "On_Time_Rate"]] * 100
    ).round(2)
    route_fields = [
        "route_id", "route_name", "source_city", "destination_city",
        "distance_km", "standard_transit_days", "carrier_type",
    ]
    return result.merge(
        routes[route_fields],
        on="route_id",
        how="left",
        validate="many_to_one",
    ).sort_values("OTIF_Rate", ascending=False).round(2)


def build_supplier_summary_report(summary: pd.DataFrame) -> pd.DataFrame:
    """Retain the supplied supplier-month summary as a clean output report."""
    return summary.copy()


def save_outputs(
    checks: Dict,
    overall: Dict,
    supplier: pd.DataFrame,
    monthly: pd.DataFrame,
    route: pd.DataFrame,
    summary_report: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Write all validation and analysis outputs to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "data_quality_checks.json").write_text(
        json.dumps(checks, indent=2), encoding="utf-8"
    )
    (output_dir / "baseline_metrics.json").write_text(
        json.dumps(overall, indent=2), encoding="utf-8"
    )
    pd.DataFrame(
        [{"Metric": key, "Value": value} for key, value in overall.items()]
    ).to_csv(output_dir / "baseline_metrics.csv", index=False)

    supplier.to_csv(output_dir / "supplier_baseline_metrics.csv", index=False)
    monthly.to_csv(output_dir / "monthly_baseline_metrics.csv", index=False)
    route.to_csv(output_dir / "route_baseline_metrics.csv", index=False)
    summary_report.to_csv(
        output_dir / "supplier_monthly_source_summary.csv", index=False
    )


def run_pipeline(
    data_dir: Path = DATA_DIR,
    output_dir: Path = OUTPUT_DIR,
) -> Dict:
    """Run ingestion, validation, metric calculations and report export."""
    logger.info("Loading source datasets from %s", data_dir)
    routes, journeys, summary = load_data(data_dir)

    logger.info(
        "Loaded routes=%s, journeys=%s, supplier summary=%s",
        routes.shape, journeys.shape, summary.shape,
    )

    checks = validate_data(routes, journeys, summary)
    overall = calculate_overall_metrics(journeys)
    supplier = build_supplier_metrics(journeys)
    monthly = build_monthly_metrics(journeys)
    route = build_route_metrics(routes, journeys)
    summary_report = build_supplier_summary_report(summary)

    save_outputs(
        checks, overall, supplier, monthly, route, summary_report, output_dir
    )

    logger.info("Overall OTIF: %.2f%%", overall["otif_rate_pct"])
    logger.info("Quantity fulfilment: %.2f%%", overall["quantity_fulfilment_pct"])
    logger.info("Pipeline completed. Reports saved to %s", output_dir)
    return {"checks": checks, "overall": overall}


def main() -> None:
    run_pipeline()


if __name__ == "__main__":
    main()
