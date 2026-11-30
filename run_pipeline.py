"""
CitySupply Week 3: Data Pipeline and Baseline Metrics

Expected project structure:
citysupply-analytics/
├── data/
│   ├── da_bus_routes.csv
│   ├── da_journey_records.csv
│   └── da_ridership_summary.csv
├── outputs/
└── run_pipeline.py

Run from the project root:
    python run_pipeline.py
"""

from pathlib import Path
import json
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "outputs"


def load_data():
    """Load the three source datasets."""
    routes = pd.read_csv(DATA_DIR / "da_bus_routes.csv")
    journeys = pd.read_csv(DATA_DIR / "da_journey_records.csv")
    summary = pd.read_csv(DATA_DIR / "da_ridership_summary.csv")

    journeys["order_date"] = pd.to_datetime(
        journeys["order_date"], errors="coerce"
    )
    return routes, journeys, summary


def validate_data(routes, journeys, summary):
    """Run basic completeness, duplication and relationship checks."""
    checks = {
        "routes_rows": int(len(routes)),
        "journeys_rows": int(len(journeys)),
        "summary_rows": int(len(summary)),
        "routes_missing_values": int(routes.isna().sum().sum()),
        "journeys_missing_values": int(journeys.isna().sum().sum()),
        "summary_missing_values": int(summary.isna().sum().sum()),
        "routes_duplicate_rows": int(routes.duplicated().sum()),
        "journeys_duplicate_rows": int(journeys.duplicated().sum()),
        "summary_duplicate_rows": int(summary.duplicated().sum()),
        "unmatched_journey_route_ids": int(
            (~journeys["route_id"].isin(routes["route_id"])).sum()
        ),
        "journey_supplier_count": int(journeys["supplier_id"].nunique()),
        "summary_supplier_count": int(summary["supplier_id"].nunique()),
        "suppliers_in_journeys_missing_from_summary": sorted(
            set(journeys["supplier_id"].dropna())
            - set(summary["supplier_id"].dropna())
        ),
    }
    return checks


def calculate_overall_metrics(journeys):
    """Calculate overall delivery and fulfilment baseline metrics."""
    total_orders = len(journeys)
    total_ordered = journeys["quantity_ordered"].sum()
    total_delivered = journeys["quantity_delivered"].sum()

    metrics = {
        "total_orders": int(total_orders),
        "otif_orders": int(journeys["otif"].sum()),
        "otif_rate_pct": round(float(journeys["otif"].mean() * 100), 2),
        "on_time_orders": int(journeys["is_on_time"].sum()),
        "on_time_rate_pct": round(
            float(journeys["is_on_time"].mean() * 100), 2
        ),
        "in_full_orders": int(journeys["is_in_full"].sum()),
        "in_full_rate_pct": round(
            float(journeys["is_in_full"].mean() * 100), 2
        ),
        "quantity_ordered": int(total_ordered),
        "quantity_delivered": int(total_delivered),
        "quantity_fulfilment_pct": round(
            float(total_delivered / total_ordered * 100), 2
        ) if total_ordered else None,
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
    return metrics


def build_supplier_metrics(journeys):
    """Aggregate delivery performance by supplier."""
    result = journeys.groupby("supplier_id").agg(
        total_orders=("record_id", "count"),
        OTIF_Rate=("otif", "mean"),
        On_Time_Rate=("is_on_time", "mean"),
        In_Full_Rate=("is_in_full", "mean"),
        Avg_Lead_Time_Days=("lead_time_days", "mean"),
        Avg_Defect_Rate=("defect_rate", "mean"),
    ).reset_index()

    rate_columns = ["OTIF_Rate", "On_Time_Rate", "In_Full_Rate"]
    result[rate_columns] = (result[rate_columns] * 100).round(2)
    result[["Avg_Lead_Time_Days", "Avg_Defect_Rate"]] = (
        result[["Avg_Lead_Time_Days", "Avg_Defect_Rate"]].round(2)
    )
    return result


def build_monthly_metrics(journeys):
    """Aggregate delivery performance by order month."""
    monthly = journeys.dropna(subset=["order_date"]).copy()
    monthly["Month"] = monthly["order_date"].dt.to_period("M").astype(str)

    result = monthly.groupby("Month").agg(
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


def build_route_metrics(routes, journeys):
    """Aggregate journey performance by route and attach route details."""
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

    route_columns = [
        "route_id", "route_name", "source_city", "destination_city",
        "distance_km", "carrier_type"
    ]
    result = result.merge(
        routes[route_columns],
        on="route_id",
        how="left",
        validate="many_to_one"
    )
    return result.round(2).sort_values("OTIF_Rate", ascending=False)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("CitySupply Week 3 Data Pipeline")
    print("--------------------------------")

    routes, journeys, summary = load_data()
    print("Loaded datasets:")
    print(f"  Routes: {routes.shape}")
    print(f"  Journeys: {journeys.shape}")
    print(f"  Monthly summary: {summary.shape}")

    checks = validate_data(routes, journeys, summary)
    metrics = calculate_overall_metrics(journeys)
    supplier_metrics = build_supplier_metrics(journeys)
    monthly_metrics = build_monthly_metrics(journeys)
    route_metrics = build_route_metrics(routes, journeys)

    # Save machine-readable validation and KPI results.
    (OUTPUT_DIR / "data_quality_checks.json").write_text(
        json.dumps(checks, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "baseline_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )

    # Save tabular reports.
    pd.DataFrame(
        [{"Metric": key, "Value": value} for key, value in metrics.items()]
    ).to_csv(OUTPUT_DIR / "baseline_metrics.csv", index=False)

    supplier_metrics.to_csv(
        OUTPUT_DIR / "supplier_baseline_metrics.csv", index=False
    )
    monthly_metrics.to_csv(
        OUTPUT_DIR / "monthly_baseline_metrics.csv", index=False
    )
    route_metrics.to_csv(
        OUTPUT_DIR / "route_baseline_metrics.csv", index=False
    )

    # Add route attributes to the journey-level records.
    enriched = journeys.merge(
        routes[
            ["route_id", "route_name", "source_city", "destination_city",
             "distance_km", "standard_transit_days", "carrier_type"]
        ],
        on="route_id",
        how="left",
        validate="many_to_one"
    )
    enriched.to_csv(OUTPUT_DIR / "journeys_enriched.csv", index=False)

    print("\nOverall baseline metrics:")
    for name, value in metrics.items():
        print(f"  {name}: {value}")

    print("\nData-quality checks:")
    print(json.dumps(checks, indent=2))

    print("\nPIPELINE COMPLETE")
    print(f"Reports saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
