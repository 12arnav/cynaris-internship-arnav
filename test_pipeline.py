"""Unit tests for CitySupply pipeline calculations and validation."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from run_pipeline import (
    build_monthly_metrics,
    build_route_metrics,
    build_supplier_metrics,
    calculate_overall_metrics,
    load_data,
    run_pipeline,
    validate_data,
)


class CitySupplyPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project_dir = Path(__file__).resolve().parents[1]
        cls.routes, cls.journeys, cls.summary = load_data(
            cls.project_dir / "data"
        )

    def test_source_datasets_load(self):
        self.assertEqual(len(self.routes), 20)
        self.assertEqual(len(self.journeys), 110)
        self.assertEqual(len(self.summary), 90)

    def test_all_journey_routes_have_reference(self):
        checks = validate_data(self.routes, self.journeys, self.summary)
        self.assertEqual(checks["unmatched_journey_route_rows"], 0)

    def test_overall_otif_baseline(self):
        metrics = calculate_overall_metrics(self.journeys)
        self.assertEqual(metrics["total_orders"], 110)
        self.assertAlmostEqual(metrics["otif_rate_pct"], 70.0, places=2)

    def test_supplier_metrics_cover_all_journey_suppliers(self):
        result = build_supplier_metrics(self.journeys)
        self.assertEqual(result["supplier_id"].nunique(), 10)

    def test_monthly_metrics_have_month_column(self):
        result = build_monthly_metrics(self.journeys)
        self.assertIn("Month", result.columns)
        self.assertGreater(len(result), 0)

    def test_route_metrics_have_route_details(self):
        result = build_route_metrics(self.routes, self.journeys)
        self.assertIn("route_name", result.columns)
        self.assertEqual(result["route_id"].nunique(), self.journeys["route_id"].nunique())

    def test_pipeline_writes_expected_reports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "outputs"
            run_pipeline(self.project_dir / "data", output_dir)
            expected = {
                "baseline_metrics.csv",
                "baseline_metrics.json",
                "data_quality_checks.json",
                "supplier_baseline_metrics.csv",
                "monthly_baseline_metrics.csv",
                "route_baseline_metrics.csv",
                "supplier_monthly_source_summary.csv",
            }
            self.assertTrue(expected.issubset({p.name for p in output_dir.iterdir()}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
