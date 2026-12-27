"""Headless AppTest checks for the Zippto Night Owl dashboard.

Run from the project root with::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP_PATH = str(ROOT / "app.py")


def metric_map(at: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in at.metric}


def find_dataframe(at: AppTest, required_columns: list[str]):
    for dataframe in at.dataframe:
        if all(column in dataframe.value.columns for column in required_columns):
            return dataframe.value
    raise AssertionError(f"No dataframe with columns {required_columns}")


class TestNightOwlDashboard(unittest.TestCase):
    def setUp(self) -> None:
        self.at = AppTest.from_file(APP_PATH, default_timeout=30).run()
        self.assertFalse(self.at.exception, [str(e) for e in self.at.exception])

    def test_default_dashboard_matches_validated_headlines(self) -> None:
        metrics = metric_map(self.at)
        self.assertEqual(metrics["Delivered orders"], "1,73,726")
        self.assertEqual(metrics["Night order share"], "16.89%")
        self.assertEqual(metrics["Net GMV (after refunds)"], "₹9,51,21,024")
        self.assertEqual(metrics["Variable contribution / order (pre-fixed)"], "₹86.60")
        self.assertEqual(metrics["On-time delivery"], "68.90%")
        self.assertEqual(metrics["Repeat customer rate (filtered)"], "84.40%")
        self.assertEqual(metrics["Refund rate (filtered)"], "1.94%")

        self.assertEqual(metrics["Order frequency lift"], "+14.85%")
        self.assertEqual(metrics["Night conversion difference"], "+0.35 pp")
        self.assertEqual(
            metrics["Variable contribution / user difference"], "-₹12.73"
        )

        # Validated day/night fully loaded comparison table
        day_night = find_dataframe(self.at, ["Fully loaded contribution / order (₹)"])
        band_rows = day_night.set_index("Hour band")
        self.assertEqual(int(band_rows.loc["Day", "Delivered orders"]), 144383)
        self.assertEqual(int(band_rows.loc["Night", "Delivered orders"]), 29343)
        self.assertAlmostEqual(
            float(band_rows.loc["Day", "Fully loaded contribution / order (₹)"]), 94.88, places=2
        )
        self.assertAlmostEqual(
            float(band_rows.loc["Night", "Fully loaded contribution / order (₹)"]), -24.36, places=2
        )
        self.assertAlmostEqual(float(band_rows.loc["Night", "Night-store fixed cost (₹)"]), 2060800.0, places=0)

        # Validated night city fully loaded table
        city_table = find_dataframe(self.at, ["City", "Night orders", "Night-store fixed cost (₹)"])
        city_rows = city_table.set_index("City")
        expected_city = {
            "Bengaluru": (10070, -4.69),
            "Mumbai": (8973, -12.34),
            "Gurugram": (5239, -53.49),
            "Hyderabad": (5061, -54.67),
        }
        for city, (orders, margin) in expected_city.items():
            self.assertEqual(int(city_rows.loc[city, "Night orders"]), orders)
            self.assertAlmostEqual(
                float(city_rows.loc[city, "Fully loaded contribution / order (₹)"]),
                margin,
                places=2,
            )

        # Experiment table uses all 42,000 assigned customers
        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"])
        experiment_rows = experiment.set_index("Metric")
        self.assertEqual(experiment_rows.loc["Assigned customers (randomized)", "Control"], "20,902")
        self.assertEqual(experiment_rows.loc["Assigned customers (randomized)", "Free delivery"], "21,098")
        self.assertEqual(experiment_rows.loc["Post-launch night orders", "Control"], "13,589")
        self.assertEqual(experiment_rows.loc["Post-launch night orders", "Free delivery"], "15,754")
        self.assertEqual(experiment_rows.loc["Customers with zero night orders", "Control"], "16,476")
        self.assertEqual(experiment_rows.loc["Customers with zero night orders", "Free delivery"], "16,556")
        self.assertEqual(experiment_rows.loc["Night conversion rate", "Control"], "21.18%")
        self.assertEqual(experiment_rows.loc["Night conversion rate", "Free delivery"], "21.53%")
        self.assertEqual(experiment_rows.loc["Night orders per assigned customer", "Control"], "0.650")
        self.assertEqual(experiment_rows.loc["Night orders per assigned customer", "Free delivery"], "0.747")
        self.assertEqual(experiment_rows.loc["Night AOV (gross GMV)", "Control"], "₹474.54")
        self.assertEqual(experiment_rows.loc["Night AOV (gross GMV)", "Free delivery"], "₹475.54")
        self.assertEqual(experiment_rows.loc["Variable contribution per assigned customer", "Control"], "₹38.44")
        self.assertEqual(experiment_rows.loc["Variable contribution per assigned customer", "Free delivery"], "₹25.71")
        self.assertEqual(experiment_rows.loc["Fully loaded contribution per assigned customer", "Control"], "-₹7.22")
        self.assertEqual(experiment_rows.loc["Fully loaded contribution per assigned customer", "Free delivery"], "-₹26.73")

        # Charts rendered (dashboard uses ECharts for every chart)
        self.assertEqual(len(self.at.echarts_chart), 7)

        # Validated Q12 reference table has all 12 questions
        answers = find_dataframe(self.at, ["Question", "Business question", "Validated answer"])
        self.assertEqual(list(answers["Question"]), [f"Q{i}" for i in range(1, 13)])

    def test_since_launch_toggle_changes_orders_not_experiment(self) -> None:
        self.at.checkbox(key="filter_since_launch").uncheck().run()
        self.assertFalse(self.at.exception)
        metrics = metric_map(self.at)
        self.assertEqual(metrics["Delivered orders"], "3,16,981")
        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"]).set_index("Metric")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Control"], "20,902")
        self.assertEqual(experiment.loc["Night orders per assigned customer", "Control"], "0.650")

    def test_city_filter_is_independent_of_experiment_and_validated_day_night(self) -> None:
        self.at.multiselect(key="filter_city").set_value(["Hyderabad"]).run()
        self.assertFalse(self.at.exception)
        metrics = metric_map(self.at)
        self.assertEqual(metrics["Delivered orders"], "30,642")

        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"]).set_index("Metric")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Control"], "20,902")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Free delivery"], "21,098")
        self.assertEqual(experiment.loc["Post-launch night orders", "Free delivery"], "15,754")

        day_night = find_dataframe(self.at, ["Fully loaded contribution / order (₹)"]).set_index("Hour band")
        self.assertEqual(int(day_night.loc["Night", "Delivered orders"]), 29343)

        city_table = find_dataframe(self.at, ["City", "Night orders", "Night-store fixed cost (₹)"])
        self.assertEqual(set(city_table["City"]), {"Hyderabad"})
        self.assertAlmostEqual(
            float(city_table["Fully loaded contribution / order (₹)"].iloc[0]), -54.67, places=2
        )

    def test_hour_band_filter(self) -> None:
        self.at.multiselect(key="filter_hour_band").set_value(["Night"]).run()
        self.assertFalse(self.at.exception)
        metrics = metric_map(self.at)
        self.assertEqual(metrics["Delivered orders"], "29,343")
        self.assertEqual(metrics["Night order share"], "100.00%")
        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"]).set_index("Metric")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Free delivery"], "21,098")

    def test_experiment_group_filter_does_not_change_experiment_denominator(self) -> None:
        self.at.multiselect(key="filter_experiment_group").set_value(["control"]).run()
        self.assertFalse(self.at.exception)
        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"]).set_index("Metric")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Control"], "20,902")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Free delivery"], "21,098")

    def test_empty_order_filter_still_shows_independent_sections(self) -> None:
        self.at.multiselect(key="filter_week").set_value([]).run()
        self.assertFalse(self.at.exception)
        self.assertTrue(self.at.warning, "Expected a no-orders warning")
        experiment = find_dataframe(self.at, ["Metric", "Control", "Free delivery"]).set_index("Metric")
        self.assertEqual(experiment.loc["Assigned customers (randomized)", "Control"], "20,902")
        day_night = find_dataframe(self.at, ["Fully loaded contribution / order (₹)"]).set_index("Hour band")
        self.assertEqual(int(day_night.loc["Night", "Delivered orders"]), 29343)

    def test_customer_search_drilldown(self) -> None:
        self.at.text_input(key="explorer_search").set_value("C000552").run()
        self.assertFalse(self.at.exception)
        metrics = metric_map(self.at)
        self.assertIn("Filtered orders", metrics)
        self.assertIn("Variable contribution", metrics)
        self.assertTrue(
            any("Customer drilldown: C000552" in markdown.value for markdown in self.at.markdown)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
