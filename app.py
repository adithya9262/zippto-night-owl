"""Zippto Night Owl dashboard.

Run locally with::

    streamlit run app.py

The order-level dataset is built by ``prepare_dashboard_data.py`` from the
cleaned delivered orders and their linked refunds. Validated launch-period
profitability and experiment files are loaded directly from ``cleaned_data``
so dashboard figures always agree with the documented analysis outputs.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "cleaned_data"

st.set_page_config(
    page_title="Zippto Night Owl | Night Delivery Dashboard",
    page_icon="🌙",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def _indian_digits(digits: str) -> str:
    """Group a non-negative integer string using the Indian 2-2-3 system."""
    if len(digits) <= 3:
        return digits
    tail = digits[-3:]
    head = digits[:-3]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail])


def format_indian(
    value: float,
    decimals: int = 2,
    *,
    signed: bool = False,
    prefix: str = "",
    suffix: str = "",
) -> str:
    """Format a number with Indian digit grouping (e.g. 12,34,567.89)."""
    if value is None or pd.isna(value):
        return "–"
    sign = "-" if value < 0 else ("+" if signed and value > 0 else "")
    formatted = f"{abs(float(value)):.{decimals}f}"
    if "." in formatted:
        integer, fraction = formatted.split(".", 1)
    else:
        integer, fraction = formatted, ""
    grouped = _indian_digits(integer)
    body = f"{grouped}.{fraction}" if fraction else grouped
    return f"{sign}{prefix}{body}{suffix}"


def num(value: float, decimals: int = 0, signed: bool = False) -> str:
    """Format a count/metric with Indian digit grouping."""
    return format_indian(value, decimals, signed=signed)


def inr(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Format a number as Indian rupees with Indian digit grouping."""
    return format_indian(value, decimals, signed=signed, prefix="₹")


def pct(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Format a percentage with Indian digit grouping."""
    return format_indian(value, decimals, signed=signed, suffix="%")


def _number_cell(decimals: int = 0, *, signed: bool = False):
    return lambda value: format_indian(value, decimals, signed=signed)


def styled(df: pd.DataFrame, formats: dict[str, object]) -> pd.io.formats.style.Styler:
    """Attach display formatting while keeping numeric values for sorting/tests."""
    return df.style.format(formats, na_rep="–")


def format_p(p_value: float) -> str:
    if p_value < 0.001:
        return f"{p_value:.2e}"
    return f"{p_value:.3f}"


def two_proportion_test(x_free: int, n_free: int, x_control: int, n_control: int):
    """Two-sided two-proportion z-test and 95% CI for free minus control.

    Matches the method in ``analysis_q12_stats.py`` and is computed from the
    validated group counts, not typed in by hand.
    """
    p_free = x_free / n_free
    p_control = x_control / n_control
    pooled = (x_free + x_control) / (n_free + n_control)
    se_test = math.sqrt(pooled * (1 - pooled) * (1 / n_free + 1 / n_control))
    z_score = (p_free - p_control) / se_test
    p_value = math.erfc(abs(z_score) / math.sqrt(2))
    se_ci = math.sqrt(
        p_free * (1 - p_free) / n_free + p_control * (1 - p_control) / n_control
    )
    difference = p_free - p_control
    return p_value, difference - 1.96 * se_ci, difference + 1.96 * se_ci


# ---------------------------------------------------------------------------
# Cached data loaders
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def load_dashboard_data() -> pd.DataFrame:
    path = DATA_DIR / "dashboard_orders.parquet"
    if not path.exists():
        raise FileNotFoundError(
            "cleaned_data/dashboard_orders.parquet is missing. "
            "Run `python prepare_dashboard_data.py` first."
        )
    df = pd.read_parquet(path)
    required = {
        "order_id",
        "customer_id",
        "city",
        "gmv",
        "discount",
        "refund_gmv",
        "net_gmv",
        "delivery_fee",
        "rider_cost",
        "packaging_cost",
        "variable_contribution",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "since_launch",
        "promised_minutes",
        "delivered_minutes",
        "on_time",
        "week",
        "hour_band",
        "experiment_group",
    }
    missing = required - set(df.columns)
    if missing:
        raise RuntimeError(
            "Dashboard data is out of date and is missing columns: "
            f"{', '.join(sorted(missing))}. "
            "Run `python prepare_dashboard_data.py` to rebuild it."
        )
    df["order_date_ist"] = pd.to_datetime(df["order_date_ist"])
    df["week_label"] = pd.to_datetime(df["week"].astype(str)).dt.strftime("%d %b %Y")
    return df


@st.cache_data(show_spinner=False)
def load_validated_outputs() -> dict[str, pd.DataFrame | dict[str, float]]:
    day_night = pd.read_csv(DATA_DIR / "contribution_margin_day_night.csv")
    night_city = pd.read_csv(DATA_DIR / "contribution_margin_by_city.csv")
    experiment = pd.read_csv(DATA_DIR / "experiment_economics_summary.csv")
    tests = pd.read_csv(DATA_DIR / "experiment_economics_tests.csv")
    weekly = pd.read_csv(DATA_DIR / "experiment_weekly_summary.csv")
    weekly_lift = pd.read_csv(DATA_DIR / "experiment_weekly_lift.csv")
    audit = pd.read_csv(DATA_DIR / "data_quality_audit.csv")
    return {
        "day_night": day_night,
        "night_city": night_city,
        "experiment": experiment,
        "tests": tests,
        "weekly": weekly,
        "weekly_lift": weekly_lift,
        "audit": audit,
    }


# ---------------------------------------------------------------------------
# Chart helpers (Apache ECharts through Streamlit's native chart command)
# ---------------------------------------------------------------------------

def vertical_bar(
    source: pd.DataFrame,
    x_col: str,
    y_col: str,
    *,
    x_title: str,
    y_title: str,
    alt: str,
    value_formatter: str = "%.2f",
    show_labels: bool = True,
    height: int = 320,
) -> None:
    data = source[[x_col, y_col]].reset_index(drop=True).copy()
    decimals = 3 if ".3f" in value_formatter else (2 if ".2f" in value_formatter else 0)
    data["__label__"] = [format_indian(value, decimals) for value in data[y_col]]
    series: dict = {
        "type": "bar",
        "encode": {"x": x_col, "y": y_col},
    }
    if show_labels:
        series["label"] = {
            "show": True,
            "position": "top",
            "formatter": "{@__label__}",
        }
    option = {
        "dataset": {"source": data},
        "tooltip": {"trigger": "axis", "valueFormatter": value_formatter},
        "grid": {"left": 24, "right": 24, "top": 58, "bottom": 62, "containLabel": True},
        "xAxis": {
            "type": "category",
            "name": x_title,
            "nameLocation": "middle",
            "nameGap": 34,
            "axisLabel": {"interval": 0},
        },
        "yAxis": {
            "type": "value",
            "name": y_title,
            "nameLocation": "end",
            "nameGap": 18,
            "nameTextStyle": {"align": "left", "padding": [0, 0, 6, 0]},
            "axisLabel": {"formatter": value_formatter},
        },
        "series": [series],
    }
    st.echarts_chart(option, alt=alt, height=height)


def horizontal_bar(
    source: pd.DataFrame,
    category_col: str,
    value_col: str,
    *,
    value_title: str,
    alt: str,
    value_formatter: str = "%.2f",
    height: int | None = None,
) -> None:
    option = {
        "dataset": {
            "source": source[[category_col, value_col]].reset_index(drop=True)
        },
        "tooltip": {"trigger": "axis", "valueFormatter": value_formatter},
        "grid": {"left": 16, "right": 36, "top": 24, "bottom": 62, "containLabel": True},
        "xAxis": {
            "type": "value",
            "name": value_title,
            "nameLocation": "middle",
            "nameGap": 36,
            "axisLabel": {"formatter": value_formatter},
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
        },
        "series": [
            {
                "type": "bar",
                "encode": {"x": value_col, "y": category_col},
                "markLine": {
                    "silent": True,
                    "symbol": "none",
                    "data": [{"xAxis": 0}],
                },
            }
        ],
    }
    st.echarts_chart(
        option,
        alt=alt,
        height=height or max(260, 96 + 46 * len(source)),
    )


def grouped_bar(
    source: pd.DataFrame,
    x_col: str,
    series_cols: list[str],
    labels: list[str],
    *,
    x_title: str,
    y_title: str,
    alt: str,
    value_formatter: str = "%.2f",
    height: int = 360,
) -> None:
    series = []
    for index, (column, label) in enumerate(zip(series_cols, labels)):
        item: dict = {
            "type": "bar",
            "name": label,
            "encode": {"x": x_col, "y": column},
        }
        if index == 0:
            item["markLine"] = {
                "silent": True,
                "symbol": "none",
                "data": [{"yAxis": 0}],
            }
        series.append(item)
    option = {
        "dataset": {"source": source.reset_index(drop=True)},
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis", "valueFormatter": value_formatter},
        "grid": {"left": 24, "right": 24, "top": 76, "bottom": 58, "containLabel": True},
        "xAxis": {
            "type": "category",
            "name": x_title,
            "nameLocation": "middle",
            "nameGap": 34,
        },
        "yAxis": {
            "type": "value",
            "name": y_title,
            "nameLocation": "end",
            "nameGap": 18,
            "nameTextStyle": {"align": "left", "padding": [0, 0, 6, 0]},
            "axisLabel": {"formatter": value_formatter},
        },
        "series": series,
    }
    st.echarts_chart(option, alt=alt, height=height)


def line_chart(
    source: pd.DataFrame,
    x_col: str,
    series_cols: list[str],
    labels: list[str],
    *,
    x_title: str,
    y_title: str,
    alt: str,
    value_formatter: str = "%.0f",
    rotate_labels: int = 0,
    height: int = 340,
) -> None:
    series = [
        {
            "type": "line",
            "name": label,
            "encode": {"x": x_col, "y": column},
            "symbolSize": 6,
        }
        for column, label in zip(series_cols, labels)
    ]
    option = {
        "dataset": {"source": source.reset_index(drop=True)},
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis", "valueFormatter": value_formatter},
        "grid": {"left": 24, "right": 24, "top": 74, "bottom": 74, "containLabel": True},
        "xAxis": {
            "type": "category",
            "name": x_title,
            "nameLocation": "middle",
            "nameGap": 44,
            "axisLabel": {"interval": 0, "rotate": rotate_labels},
        },
        "yAxis": {
            "type": "value",
            "name": y_title,
            "nameLocation": "end",
            "nameGap": 18,
            "nameTextStyle": {"align": "left", "padding": [0, 0, 6, 0]},
            "axisLabel": {"formatter": value_formatter},
        },
        "series": series,
    }
    st.echarts_chart(option, alt=alt, height=height)


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

df = load_dashboard_data()
validated = load_validated_outputs()
day_night = validated["day_night"]
night_city = validated["night_city"]
experiment = validated["experiment"]
experiment_tests = validated["tests"]
experiment_weekly = validated["weekly"]
experiment_weekly_lift = validated["weekly_lift"]
audit = validated["audit"]
launch_night_store_cost = float(
    day_night.loc[day_night["is_night"], "night_store_cost"].iloc[0]
)

# ---------------------------------------------------------------------------
# Header and definitions
# ---------------------------------------------------------------------------

st.title("Zippto Night Owl")
st.caption(
    "Night delivery performance (00:00–04:00 IST) · Launch date: 28 September 2026 · "
    "Delivered orders only · Refunds linked to original orders"
)

with st.container(border=True):
    st.markdown("**How contribution is measured**")
    left_def, right_def = st.columns(2)
    with left_def:
        st.markdown(
            "**Variable contribution per order** = 22% of (GMV after refunds − "
            "discount) + delivery fee − rider cost − ₹7 packaging. "
            "It includes linked refunds and **excludes fixed night-store costs**."
        )
    with right_def:
        st.markdown(
            "**Fully loaded contribution per order** = variable contribution − "
            "allocated fixed night-store cost (₹2,300 per night-enabled store per "
            f"night; 16 stores × 56 nights = 896 store-nights = {inr(launch_night_store_cost, 0)}). "
            "The calendar grid includes zero-order store-nights; on this dataset all 896 "
            "had at least one order. In the validated comparison, only night orders carry "
            "this fixed cost, subtracted once."
        )

# ---------------------------------------------------------------------------
# Sidebar filters (order-level sections only)
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Dashboard filters")
    include_launch = st.checkbox(
        "Since night-delivery launch only (28 Sep 2026 onward)",
        value=True,
        key="filter_since_launch",
        help=(
            "When checked, order-level sections use post-launch delivered orders "
            "only. The experiment section and validated launch-period profitability "
            "tables are always independent of this filter."
        ),
    )

    all_cities = sorted(df["city"].astype(str).unique())
    selected_cities = st.multiselect(
        "City",
        all_cities,
        default=all_cities,
        key="filter_city",
    )

    all_bands = ["Day", "Night"]
    selected_bands = st.multiselect(
        "Hour band",
        all_bands,
        default=all_bands,
        key="filter_hour_band",
        help="Night = 00:00–04:00 IST. Day = all other hours.",
    )

    all_weeks = sorted(df["week"].astype(str).unique())
    selected_weeks = st.multiselect(
        "Week (week starting)",
        all_weeks,
        default=all_weeks,
        format_func=lambda value: pd.to_datetime(value).strftime("%d %b %Y"),
        key="filter_week",
        help="Weeks start on Monday. Launch was in the week starting 28 Sep 2026.",
    )

    all_groups = sorted(df["experiment_group"].astype(str).unique())
    selected_groups = st.multiselect(
        "Experiment group",
        all_groups,
        default=all_groups,
        key="filter_experiment_group",
    )

    st.caption(
        "Sidebar filters affect the order-level sections only. The free-delivery "
        "experiment always uses all randomized customers, and validated day/night "
        "profitability always covers the full launch period across all cities."
    )

base = df[df["since_launch"]] if include_launch else df
filtered = base[
    base["city"].astype(str).isin(selected_cities)
    & base["hour_band"].astype(str).isin(selected_bands)
    & base["week"].astype(str).isin(selected_weeks)
    & base["experiment_group"].astype(str).isin(selected_groups)
].copy()

# ---------------------------------------------------------------------------
# Performance overview KPIs (filtered scope)
# ---------------------------------------------------------------------------

st.subheader("Performance overview")
st.caption(
    f"Scope: {'since launch' if include_launch else 'all 16 weeks'} · "
    f"{len(selected_cities)} of {len(all_cities)} cities · "
    f"{len(selected_bands)} of 2 hour bands · "
    f"{len(selected_weeks)} of {len(all_weeks)} weeks · "
    f"{len(selected_groups)} of {len(all_groups)} experiment groups"
)

if filtered.empty:
    st.warning(
        "No delivered orders match the selected filters. Adjust the sidebar "
        "filters to see order-level metrics. The validated profitability and "
        "experiment sections below are still available."
    )
else:
    total_orders = len(filtered)
    night_orders_filtered = int(filtered["is_night"].sum())
    night_share_filtered = filtered["is_night"].mean() * 100
    net_gmv_filtered = filtered["net_gmv"].sum()
    aov_filtered = filtered["gmv"].mean()
    contribution_filtered = filtered["variable_contribution"].mean()
    on_time_filtered = filtered["on_time"].mean() * 100
    customer_order_counts = filtered.groupby("customer_id", observed=True).size()
    repeat_filtered = (
        (customer_order_counts >= 2).mean() * 100
        if len(customer_order_counts)
        else np.nan
    )
    refund_rate_filtered = (
        -filtered["refund_gmv"].sum() / filtered["gmv"].sum() * 100
        if filtered["gmv"].sum()
        else np.nan
    )

    kpis = [
        (
            "Delivered orders",
            num(total_orders),
            f"Delivered orders in the current filters. All 16 weeks: {num(316981)} "
            "delivered orders (validated Q1).",
        ),
        (
            "Night order share",
            pct(night_share_filtered),
            "Night orders (00:00–04:00 IST) divided by all delivered orders in "
            "the current filters.",
        ),
        (
            "Net GMV (after refunds)",
            inr(net_gmv_filtered, 0),
            "GMV of delivered orders minus linked refunds. This is the validated "
            "net GMV definition (Q2). Discounts are not subtracted here; they are "
            "included inside contribution.",
        ),
        (
            "Average order value (AOV)",
            inr(aov_filtered),
            "Mean gross GMV per delivered order. Validated since-launch averages: "
            "Day ₹575.30, Night ₹475.08 (Q4).",
        ),
        (
            "Variable contribution / order (pre-fixed)",
            inr(contribution_filtered),
            "Refund-inclusive contribution before fixed night-store costs. "
            "See the fully loaded day/night comparison below for fixed costs.",
        ),
        (
            "On-time delivery",
            pct(on_time_filtered),
            "Share of delivered orders completed within promised minutes. "
            "Validated since-launch: Day 66.58%, Night 80.31% (Q5).",
        ),
        (
            "Repeat customer rate (filtered)",
            pct(repeat_filtered),
            "Customers with 2+ delivered orders in the current filters divided "
            "by customers with at least 1. The validated night-only repeat rate "
            "since launch is 85.72% (Q8).",
        ),
        (
            "Refund rate (filtered)",
            pct(refund_rate_filtered),
            "Refunded GMV divided by gross GMV for delivered orders in the "
            "current filters. Validated since-launch: Day 1.81%, Night 2.72% (Q9).",
        ),
    ]

    for row_start in (0, 4):
        columns = st.columns(4)
        for column, (label, value, help_text) in zip(
            columns, kpis[row_start : row_start + 4]
        ):
            with column:
                st.metric(label, value, border=True, help=help_text, height="stretch")

    st.caption(
        "Refund-inclusive variable contribution is higher than the fully loaded "
        "night result because fixed night-store costs are shown separately below. "
        "Repeat and refund rates above follow the current filter scope, not the "
        "night-only validated definitions."
    )

st.divider()

# ---------------------------------------------------------------------------
# Day vs night (filtered performance + validated fully loaded profitability)
# ---------------------------------------------------------------------------

st.subheader("Day vs night performance")

if filtered.empty:
    st.info("No order-level day/night performance to show for the current filters.")
else:
    band_summary = (
        filtered.groupby("hour_band", observed=True)
        .agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            variable_contribution_per_order=("variable_contribution", "mean"),
            on_time_rate=("on_time", "mean"),
            refund_gmv=("refund_gmv", "sum"),
            gmv=("gmv", "sum"),
        )
        .reindex(["Day", "Night"])
        .dropna(how="all")
        .reset_index()
    )
    band_summary["variable_contribution_per_order"] = band_summary[
        "variable_contribution_per_order"
    ].round(2)
    band_summary["on_time_rate"] = (band_summary["on_time_rate"] * 100).round(2)
    band_summary["aov"] = band_summary["aov"].round(2)
    band_summary["net_gmv"] = band_summary["net_gmv"].round(2)
    band_summary["refund_rate"] = (
        (-band_summary["refund_gmv"] / band_summary["gmv"] * 100).round(2)
    )
    band_display = band_summary[
        [
            "hour_band",
            "orders",
            "net_gmv",
            "aov",
            "variable_contribution_per_order",
            "on_time_rate",
            "refund_rate",
        ]
    ].rename(
        columns={
            "hour_band": "Hour band",
            "orders": "Delivered orders",
            "net_gmv": "Net GMV (₹)",
            "aov": "AOV (₹)",
            "variable_contribution_per_order": "Variable contribution / order (₹)",
            "on_time_rate": "On-time rate (%)",
            "refund_rate": "Refund rate (%)",
        }
    )

    band_chart_data = band_summary[["hour_band", "orders"]].copy()
    chart_left, chart_right = st.columns(2)
    with chart_left:
        vertical_bar(
            band_chart_data,
            "hour_band",
            "orders",
            x_title="Hour band",
            y_title="Delivered orders",
            alt=(
                "Delivered orders in the current filters by hour band: "
                + ", ".join(
                    f"{row.hour_band} {num(row.orders)}"
                    for row in band_summary.itertuples()
                )
            ),
            value_formatter="%.0f",
        )
    with chart_right:
        vertical_bar(
            band_summary,
            "hour_band",
            "variable_contribution_per_order",
            x_title="Hour band",
            y_title="₹ / order (pre-fixed)",
            alt=(
                "Refund-inclusive variable contribution per order before fixed "
                "night-store costs by hour band: "
                + ", ".join(
                    f"{row.hour_band} {inr(row.variable_contribution_per_order)}"
                    for row in band_summary.itertuples()
                )
            ),
            show_labels=True,
            value_formatter="%.2f",
        )

    band_table = band_display.copy()
    st.dataframe(
        styled(
            band_table,
            {
                "Delivered orders": _number_cell(0),
                "Net GMV (₹)": _number_cell(2),
                "AOV (₹)": _number_cell(2),
                "Variable contribution / order (₹)": _number_cell(2),
                "On-time rate (%)": _number_cell(2),
                "Refund rate (%)": _number_cell(2),
            },
        ),
        hide_index=True,
        width="stretch",
        alt="Table of filtered day and night orders, net GMV, AOV, refund-inclusive variable contribution per order, on-time rate and refund rate.",
    )
    st.caption(
        "Current-filter table: contribution is refund-inclusive variable "
        "contribution before fixed night-store costs. It is not the same as the "
        "fully loaded contribution in the validated table below."
    )

st.markdown("##### Validated day vs night profitability (since launch, all cities)")

validated_dn = day_night.copy()
validated_dn["hour_band"] = np.where(validated_dn["is_night"], "Night", "Day")
validated_dn["variable_contribution_per_order"] = (
    validated_dn["contribution_before_store_cost"] / validated_dn["orders"]
)
validated_dn = validated_dn.set_index("hour_band").reindex(["Day", "Night"]).reset_index()

day_row = validated_dn.loc[validated_dn["hour_band"] == "Day"].iloc[0]
night_row = validated_dn.loc[validated_dn["hour_band"] == "Night"].iloc[0]

validated_dn_chart = validated_dn[
    ["hour_band", "variable_contribution_per_order", "contribution_margin_per_order"]
].rename(
    columns={
        "variable_contribution_per_order": "Variable contribution (before fixed cost)",
        "contribution_margin_per_order": "Fully loaded contribution (after fixed cost)",
    }
)
grouped_bar(
    validated_dn_chart,
    "hour_band",
    [
        "Variable contribution (before fixed cost)",
        "Fully loaded contribution (after fixed cost)",
    ],
    [
        "Variable contribution (before fixed cost)",
        "Fully loaded contribution (after fixed cost)",
    ],
    x_title="Hour band",
    y_title="₹ per delivered order",
    alt=(
        "Validated day versus night contribution per order. Day orders are "
        f"{inr(day_row['variable_contribution_per_order'])} variable and fully "
        f"loaded. Night orders are {inr(night_row['variable_contribution_per_order'])} "
        f"variable before fixed store cost and {inr(night_row['contribution_margin_per_order'])} "
        "fully loaded after fixed night-store cost."
    ),
)

validated_dn_table = pd.DataFrame(
    {
        "Hour band": validated_dn["hour_band"],
        "Delivered orders": validated_dn["orders"],
        "Variable contribution (₹)": validated_dn[
            "contribution_before_store_cost"
        ].round(2),
        "Night-store fixed cost (₹)": validated_dn["night_store_cost"].round(2),
        "Total contribution (₹)": validated_dn["total_contribution"].round(2),
        "Variable contribution / order (₹)": validated_dn[
            "variable_contribution_per_order"
        ].round(2),
        "Fully loaded contribution / order (₹)": validated_dn[
            "contribution_margin_per_order"
        ].round(2),
    }
)
st.dataframe(
    styled(
        validated_dn_table,
        {
            "Delivered orders": _number_cell(0),
            "Variable contribution (₹)": _number_cell(2),
            "Night-store fixed cost (₹)": _number_cell(2),
            "Total contribution (₹)": _number_cell(2),
            "Variable contribution / order (₹)": _number_cell(2),
            "Fully loaded contribution / order (₹)": _number_cell(2),
        },
    ),
    hide_index=True,
    width="stretch",
    alt="Validated Q6 table of day versus night orders, variable contribution, night-store fixed cost, total contribution and variable versus fully loaded contribution per order.",
)

night_fixed_cost_total = night_row["night_store_cost"]
night_fixed_cost_per_order = night_fixed_cost_total / night_row["orders"]
st.markdown(
    f"- **Variable contribution (before fixed cost):** Day {inr(day_row['variable_contribution_per_order'])}/order · "
    f"Night {inr(night_row['variable_contribution_per_order'])}/order.\n"
    f"- **Fully loaded contribution (after fixed cost):** Day {inr(day_row['contribution_margin_per_order'])}/order · "
    f"Night {inr(night_row['contribution_margin_per_order'])}/order.\n"
    f"- **Fixed night-store cost:** {inr(night_fixed_cost_total, 0)} in total "
    f"(₹2,300 × 16 stores × 56 nights = 896 store-nights; {inr(night_fixed_cost_per_order)} per night order), "
    "all allocated to night orders in the validated analysis. Day orders carry no "
    "night-store fixed cost, so their fully loaded and variable contribution are equal."
)
st.caption(
    "Source: validated Q6 output `cleaned_data/contribution_margin_day_night.csv`. "
    "This comparison is independent of the sidebar filters and includes refunds and "
    "fixed night-store costs. Fixed cost is built on the full calendar grid including "
    "zero-order store-nights (all 896 store-nights had at least one order here)."
)

st.divider()

# ---------------------------------------------------------------------------
# Weekly order trend (filtered)
# ---------------------------------------------------------------------------

st.subheader("Weekly order trend")

if filtered.empty:
    st.info("No order-level weekly trend to show for the current filters.")
else:
    weekly_filtered = (
        filtered.groupby(["week", "week_label", "hour_band"], observed=True)
        .agg(orders=("order_id", "count"))
        .reset_index()
    )
    week_order = (
        weekly_filtered[["week", "week_label"]]
        .drop_duplicates()
        .sort_values("week")
    )
    bands_present = [
        band
        for band in ["Day", "Night"]
        if band in set(weekly_filtered["hour_band"].astype(str))
    ]
    weekly_pivot = (
        weekly_filtered.pivot_table(
            index=["week", "week_label"],
            columns="hour_band",
            values="orders",
            aggfunc="sum",
            observed=True,
        )
        .fillna(0)
        .reset_index()
    )
    weekly_pivot = weekly_pivot.sort_values("week")
    for band in ["Day", "Night"]:
        if band not in weekly_pivot.columns:
            weekly_pivot[band] = 0
    weekly_pivot = week_order.merge(
        weekly_pivot[["week", "week_label"] + bands_present],
        on=["week", "week_label"],
        how="left",
    ).fillna(0)

    line_chart(
        weekly_pivot,
        "week_label",
        bands_present,
        bands_present,
        x_title="Week starting",
        y_title="Delivered orders",
        alt=(
            "Weekly delivered orders in the current filters by hour band. "
            + ", ".join(
                f"week of {row.week_label}: "
                + ", ".join(
                    f"{band} {num(getattr(row, band))}" for band in bands_present
                )
                for row in weekly_pivot.itertuples()
            )
        ),
        rotate_labels=30 if len(weekly_pivot) > 8 else 0,
    )
    st.caption(
        "Weekly trend follows the sidebar filters. Week labels show the Monday "
        "week start; launch was in the week starting 28 September 2026."
    )

st.divider()

# ---------------------------------------------------------------------------
# City performance (filtered) + validated fully loaded night contribution
# ---------------------------------------------------------------------------

st.subheader("City performance")

if filtered.empty:
    st.info("No order-level city performance to show for the current filters.")
else:
    city_summary = (
        filtered.groupby("city", observed=True)
        .agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            variable_contribution_per_order=("variable_contribution", "mean"),
            on_time_rate=("on_time", "mean"),
        )
        .reset_index()
        .sort_values("orders", ascending=False)
    )
    city_summary["net_gmv"] = city_summary["net_gmv"].round(2)
    city_summary["aov"] = city_summary["aov"].round(2)
    city_summary["variable_contribution_per_order"] = city_summary[
        "variable_contribution_per_order"
    ].round(2)
    city_summary["on_time_rate"] = (city_summary["on_time_rate"] * 100).round(2)

    city_left, city_right = st.columns([2, 3])
    with city_left:
        vertical_bar(
            city_summary.sort_values("orders", ascending=True),
            "city",
            "orders",
            x_title="City",
            y_title="Delivered orders",
            alt=(
                "Delivered orders by city in the current filters: "
                + ", ".join(
                    f"{row.city} {num(row.orders)}" for row in city_summary.itertuples()
                )
            ),
            value_formatter="%.0f",
        )
    with city_right:
        city_display = city_summary.rename(
            columns={
                "city": "City",
                "orders": "Delivered orders",
                "net_gmv": "Net GMV (₹)",
                "aov": "AOV (₹)",
                "variable_contribution_per_order": "Variable contribution / order (₹)",
                "on_time_rate": "On-time rate (%)",
            }
        )
        st.dataframe(
            styled(
                city_display,
                {
                    "Delivered orders": _number_cell(0),
                    "Net GMV (₹)": _number_cell(2),
                    "AOV (₹)": _number_cell(2),
                    "Variable contribution / order (₹)": _number_cell(2),
                    "On-time rate (%)": _number_cell(2),
                },
            ),
            hide_index=True,
            width="stretch",
            alt="Filtered city summary of delivered orders, net GMV, AOV, refund-inclusive variable contribution per order and on-time rate.",
        )
    st.caption(
        "Current-filter city table uses refund-inclusive variable contribution "
        "before fixed night-store costs."
    )

st.markdown(
    "##### Fully loaded night contribution per order by city (validated, since launch)"
)

night_city_view = night_city[night_city["city"].isin(selected_cities)].copy()
if night_city_view.empty:
    st.info("Select at least one city to see the validated night city contribution chart.")
else:
    night_city_view["variable_contribution_per_order"] = (
        night_city_view["contribution_before_store_cost"] / night_city_view["orders"]
    )
    night_city_view = night_city_view.sort_values(
        "contribution_margin_per_order", ascending=True
    )
    worst_city = night_city_view.iloc[0]

    horizontal_bar(
        night_city_view,
        "city",
        "contribution_margin_per_order",
        value_title="₹ per night order (fully loaded)",
        alt=(
            "Fully loaded night contribution per order by city, from most negative "
            "to least negative: "
            + ", ".join(
                f"{row.city} {inr(row.contribution_margin_per_order)}"
                for row in night_city_view.itertuples()
            )
        ),
        value_formatter="%.2f",
    )

    city_store_costs = sorted(night_city_view["night_store_cost"].round(2).unique())
    city_store_text = ", ".join(inr(value, 0) for value in city_store_costs)
    city_loaded_table = pd.DataFrame(
        {
            "City": night_city_view["city"],
            "Night orders": night_city_view["orders"],
            "Variable contribution (₹)": night_city_view[
                "contribution_before_store_cost"
            ].round(2),
            "Night-store fixed cost (₹)": night_city_view["night_store_cost"].round(2),
            "Total contribution (₹)": night_city_view["total_contribution"].round(2),
            "Variable contribution / order (₹)": night_city_view[
                "variable_contribution_per_order"
            ].round(2),
            "Fully loaded contribution / order (₹)": night_city_view[
                "contribution_margin_per_order"
            ].round(2),
        }
    )
    st.dataframe(
        styled(
            city_loaded_table,
            {
                "Night orders": _number_cell(0),
                "Variable contribution (₹)": _number_cell(2),
                "Night-store fixed cost (₹)": _number_cell(2),
                "Total contribution (₹)": _number_cell(2),
                "Variable contribution / order (₹)": _number_cell(2),
                "Fully loaded contribution / order (₹)": _number_cell(2),
            },
        ),
        hide_index=True,
        width="stretch",
        alt="Validated Q7 table of night orders, variable contribution, fixed cost, total contribution and fully loaded night contribution per order by city.",
    )
    st.caption(
        f"Worst selected city: **{worst_city['city']}** at {inr(worst_city['contribution_margin_per_order'])} "
        f"fully loaded per night order. Includes refunds and allocated fixed night-store "
        f"costs ({city_store_text} per city = 4 stores × 56 nights × ₹2,300; total "
        f"{inr(launch_night_store_cost, 0)}). The fixed-cost calendar grid includes "
        "zero-order store-nights (all 896 store-nights had at least one order here). "
        "This validated chart follows only the City filter; it ignores the Hour band, "
        "Week and Experiment group filters."
    )

st.divider()

# ---------------------------------------------------------------------------
# Free delivery experiment (validated, independent of all dashboard filters)
# ---------------------------------------------------------------------------

st.subheader("Free delivery experiment (validated, independent of filters)")

experiment_lookup = experiment.set_index("experiment_group")
control_row = experiment_lookup.loc["control"]
free_row = experiment_lookup.loc["free_delivery"]
tests_lookup = experiment_tests.set_index("metric")

assigned_control = int(control_row["assigned_users"])
assigned_free = int(free_row["assigned_users"])
total_assigned = assigned_control + assigned_free
zero_order_control = assigned_control - int(control_row["customers_with_night_orders"])
zero_order_free = assigned_free - int(free_row["customers_with_night_orders"])
zero_order_total = zero_order_control + zero_order_free
total_night_orders = int(control_row["night_orders"]) + int(free_row["night_orders"])

st.markdown(
    f"This section always uses the full randomized experiment: **{num(total_assigned)} "
    f"assigned customers** ({num(assigned_control)} control; {num(assigned_free)} free delivery), "
    f"including **{num(zero_order_total)} customers with zero post-launch night orders** "
    f"({num(zero_order_control)} control; {num(zero_order_free)} free delivery). Orders are "
    f"**post-launch night orders only**: {num(int(control_row['night_orders']))} control and "
    f"{num(int(free_row['night_orders']))} free delivery, totalling "
    f"{num(total_night_orders)} (all validated Q3 night orders since launch)."
)
st.caption(
    "Sidebar filters do not change any number in this section. Zero-order assigned "
    "customers stay in the denominator of conversion and orders-per-user metrics."
)

# Highlight cards with validated test results
orders_test = tests_lookup.loc["orders_per_user"]
vc_test = tests_lookup.loc["variable_contribution_per_user"]
aov_test = tests_lookup.loc["order_level_aov"]
lift = (
    free_row["orders_per_assigned_user"] / control_row["orders_per_assigned_user"] - 1
) * 100
conversion_p, conversion_ci_low, conversion_ci_high = two_proportion_test(
    int(free_row["customers_with_night_orders"]),
    assigned_free,
    int(control_row["customers_with_night_orders"]),
    assigned_control,
)
conversion_diff_pp = (
    free_row["conversion_rate"] - control_row["conversion_rate"]
) * 100
fully_loaded_per_user_control = (
    control_row["fully_loaded_contribution"] / assigned_control
)
fully_loaded_per_user_free = free_row["fully_loaded_contribution"] / assigned_free
fully_loaded_per_user_diff = (
    fully_loaded_per_user_free - fully_loaded_per_user_control
)

metric_columns = st.columns(4)
with metric_columns[0]:
    st.metric(
        "Night orders / user (free vs control)",
        f"{free_row['orders_per_assigned_user']:.3f} vs {control_row['orders_per_assigned_user']:.3f}",
        border=True,
        help=(
            "Free delivery 0.747 vs control 0.650 night orders per assigned user. "
            f"Lift = +{lift:.2f}%. 95% CI for difference: "
            f"{orders_test['ci_95_lower']:.4f} to {orders_test['ci_95_upper']:.4f}; "
            f"Welch p = {format_p(orders_test['p_value'])} (statistically significant)."
        ),
    )
with metric_columns[1]:
    st.metric(
        "Order frequency lift",
        f"+{lift:.2f}%",
        border=True,
        help="Free delivery night orders per assigned user divided by control, minus 1.",
    )
with metric_columns[2]:
    st.metric(
        "Night conversion difference",
        f"+{conversion_diff_pp:.2f} pp" if conversion_diff_pp >= 0 else pct(conversion_diff_pp),
        border=True,
        help=(
            "Free delivery conversion minus control. 95% CI: "
            f"[{conversion_ci_low * 100:.2f}, {conversion_ci_high * 100:.2f}] percentage points; "
            f"two-proportion z-test p = {format_p(conversion_p)} — not statistically significant."
        ),
    )
with metric_columns[3]:
    st.metric(
        "Variable contribution / user difference",
        inr(vc_test["difference_free_minus_control"], 2, signed=True),
        border=True,
        help=(
            "Free delivery minus control variable contribution per assigned user. "
            f"95% CI: {inr(vc_test['ci_95_lower'], 2, signed=True)} to "
            f"{inr(vc_test['ci_95_upper'], 2, signed=True)}; "
            f"Welch p = {format_p(vc_test['p_value'])} (statistically significant decline)."
        ),
    )

st.caption(
    f"**Statistical read-out** (pp = percentage points, free delivery − control): "
    f"order frequency is significantly higher "
    f"(+{lift:.2f}% lift; 95% CI for the difference "
    f"{orders_test['ci_95_lower']:.4f} to {orders_test['ci_95_upper']:.4f}; "
    f"p = {format_p(orders_test['p_value'])}). Conversion is not significantly "
    f"different (+{conversion_diff_pp:.2f} percentage points; 95% CI "
    f"{conversion_ci_low * 100:.2f} to {conversion_ci_high * 100:.2f} pp; "
    f"p = {format_p(conversion_p)}). Night AOV is not significantly different "
    f"(₹{free_row['aov']:.2f} vs ₹{control_row['aov']:.2f}; p = "
    f"{format_p(aov_test['p_value'])}). Variable contribution per assigned user "
    f"is significantly lower ({inr(free_row['variable_contribution_per_user'])} vs "
    f"{inr(control_row['variable_contribution_per_user'])}; difference "
    f"{inr(vc_test['difference_free_minus_control'], 2, signed=True)}; p = "
    f"{format_p(vc_test['p_value'])})."
)

experiment_table = pd.DataFrame(
    {
        "Metric": [
            "Assigned customers (randomized)",
            "Post-launch night orders",
            "Customers with at least 1 night order",
            "Customers with zero night orders",
            "Night conversion rate",
            "Night orders per assigned customer",
            "Night AOV (gross GMV)",
            "Variable contribution per assigned customer",
            "Fully loaded contribution per assigned customer",
            "Fully loaded contribution per night order",
        ],
        "Control": [
            num(assigned_control),
            num(int(control_row["night_orders"])),
            num(int(control_row["customers_with_night_orders"])),
            num(zero_order_control),
            pct(control_row["conversion_rate"] * 100),
            f"{control_row['orders_per_assigned_user']:.3f}",
            inr(control_row["aov"]),
            inr(control_row["variable_contribution_per_user"]),
            inr(fully_loaded_per_user_control),
            inr(control_row["fully_loaded_contribution_per_order"]),
        ],
        "Free delivery": [
            num(assigned_free),
            num(int(free_row["night_orders"])),
            num(int(free_row["customers_with_night_orders"])),
            num(zero_order_free),
            pct(free_row["conversion_rate"] * 100),
            f"{free_row['orders_per_assigned_user']:.3f}",
            inr(free_row["aov"]),
            inr(free_row["variable_contribution_per_user"]),
            inr(fully_loaded_per_user_free),
            inr(free_row["fully_loaded_contribution_per_order"]),
        ],
        "Difference (free − control)": [
            f"{assigned_free - assigned_control:+,}",
            f"{int(free_row['night_orders']) - int(control_row['night_orders']):+,}",
            f"{int(free_row['customers_with_night_orders']) - int(control_row['customers_with_night_orders']):+,}",
            f"{zero_order_free - zero_order_control:+,}",
            f"{conversion_diff_pp:+.2f} pp",
            f"{free_row['orders_per_assigned_user'] - control_row['orders_per_assigned_user']:+.3f} ({lift:+.2f}%)",
            inr(free_row["aov"] - control_row["aov"], 2, signed=True),
            inr(vc_test["difference_free_minus_control"], 2, signed=True),
            inr(fully_loaded_per_user_diff, 2, signed=True),
            inr(
                free_row["fully_loaded_contribution_per_order"]
                - control_row["fully_loaded_contribution_per_order"],
                2,
                signed=True,
            ),
        ],
    }
)
st.dataframe(
    experiment_table,
    hide_index=True,
    width="stretch",
    alt="Validated experiment comparison table: assigned customers, night orders, conversion, orders per user, AOV, variable contribution per user and fully loaded contribution per user for control and free delivery.",
)
st.caption(
    "Variable contribution per user uses refund-inclusive contribution before fixed "
    "night-store costs. Fully loaded contribution per user subtracts allocated fixed "
    "night-store cost (allocated by each group's share of the 29,343 night orders) "
    "and is shown to distinguish it from the variable metric. Source: "
    "`experiment_economics_summary.csv`; all 42,000 assigned customers are included."
)

st.markdown("##### Statistical tests (validated)")
test_label_map = {
    "orders_per_user": "Night orders per assigned user",
    "gross_gmv_per_user": "Gross GMV per assigned user (₹)",
    "variable_contribution_per_user": "Variable contribution per assigned user (₹)",
    "order_level_aov": "Night AOV per order (₹)",
}
tests_display = experiment_tests.copy()
tests_display["Metric"] = tests_display["metric"].map(test_label_map).fillna(
    tests_display["metric"]
)
tests_display = tests_display[
    [
        "Metric",
        "free_mean",
        "control_mean",
        "difference_free_minus_control",
        "ci_95_lower",
        "ci_95_upper",
        "p_value",
    ]
].rename(
    columns={
        "free_mean": "Free delivery mean",
        "control_mean": "Control mean",
        "difference_free_minus_control": "Difference (free − control)",
        "ci_95_lower": "95% CI lower",
        "ci_95_upper": "95% CI upper",
        "p_value": "p-value",
    }
)
tests_display["p-value"] = tests_display["p-value"].map(format_p)
st.dataframe(
    styled(
        tests_display,
        {
            "Free delivery mean": _number_cell(4),
            "Control mean": _number_cell(4),
            "Difference (free − control)": _number_cell(4, signed=True),
            "95% CI lower": _number_cell(4, signed=True),
            "95% CI upper": _number_cell(4, signed=True),
        },
    ),
    hide_index=True,
    width="stretch",
    alt="Validated Welch t-test results for orders per user, gross GMV per user, variable contribution per user and order-level AOV, with 95% confidence intervals and p-values.",
)
st.caption(
    "Welch's t-test comparing free delivery with control across assigned customers "
    "(customer-level metrics) or across night orders (AOV). Conversion test above is "
    "a two-proportion z-test from the validated group counts. AOV is a descriptive "
    "order-level metric, not a randomized customer-level effect. "
    "`experiment_economics_tests.csv` stores the four tests shown in this table."
)

st.markdown("##### Weekly experiment trend (validated, fixed assigned-user denominators)")
weekly_chart_data = (
    experiment_weekly.pivot(
        index="week_start",
        columns="experiment_group",
        values="orders_per_assigned_user",
    )
    .reset_index()
    .sort_values("week_start")
)
weekly_chart_data["week_label"] = pd.to_datetime(
    weekly_chart_data["week_start"]
).dt.strftime("%d %b")
first_week_lift = experiment_weekly_lift.sort_values("week_start").iloc[0][
    "percentage_lift"
]
last_week_lift = experiment_weekly_lift.sort_values("week_start").iloc[-1][
    "percentage_lift"
]
line_chart(
    weekly_chart_data,
    "week_label",
    ["control", "free_delivery"],
    ["Control", "Free delivery"],
    x_title="Week starting",
    y_title="Night orders / assigned user",
    alt=(
        "Weekly post-launch night orders per assigned customer for control and "
        f"free delivery. The percentage lift starts at {first_week_lift:+.2f}% in the "
        f"launch week and ends at {last_week_lift:+.2f}% in the final week."
    ),
    value_formatter="%.3f",
    rotate_labels=30 if len(weekly_chart_data) > 6 else 0,
)
st.caption(
    f"Each week divides night orders by the full group denominator "
    f"({num(assigned_control)} control; {num(assigned_free)} free delivery), including "
    f"zero-order customers. Weekly lift narrowed from {first_week_lift:+.2f}% in the "
    f"week starting {pd.to_datetime(experiment_weekly_lift.sort_values('week_start').iloc[0]['week_start']).strftime('%d %b %Y')} "
    f"to {last_week_lift:+.2f}% in the week starting "
    f"{pd.to_datetime(experiment_weekly_lift.sort_values('week_start').iloc[-1]['week_start']).strftime('%d %b %Y')}."
)

with st.expander("Show weekly experiment summary table"):
    weekly_display = experiment_weekly.copy()
    weekly_display["week_start"] = pd.to_datetime(
        weekly_display["week_start"]
    ).dt.strftime("%d %b %Y")
    weekly_display["experiment_group"] = weekly_display["experiment_group"].map(
        {"control": "Control", "free_delivery": "Free delivery"}
    )
    weekly_display = weekly_display.rename(
        columns={
            "week_start": "Week starting",
            "experiment_group": "Group",
            "total_night_orders": "Night orders",
            "customers_ordering": "Customers ordering",
            "assigned_users": "Assigned users",
            "orders_per_assigned_user": "Night orders / assigned user",
            "conversion_percent": "Conversion (%)",
        }
    )
    weekly_display["Night orders / assigned user"] = weekly_display[
        "Night orders / assigned user"
    ].round(3)
    weekly_display["Conversion (%)"] = weekly_display["Conversion (%)"].round(2)
    st.dataframe(
        styled(
            weekly_display[
                [
                    "Week starting",
                    "Group",
                    "Night orders",
                    "Customers ordering",
                    "Assigned users",
                    "Night orders / assigned user",
                    "Conversion (%)",
                ]
            ],
            {
                "Night orders": _number_cell(0),
                "Customers ordering": _number_cell(0),
                "Assigned users": _number_cell(0),
                "Night orders / assigned user": _number_cell(3),
                "Conversion (%)": _number_cell(2),
            },
        ),
        hide_index=True,
        width="stretch",
        alt="Validated weekly experiment summary table showing night orders, ordering customers, fixed assigned users, orders per assigned user and conversion by group.",
    )

st.divider()

# ---------------------------------------------------------------------------
# Order explorer and customer drilldown
# ---------------------------------------------------------------------------

st.subheader("Order explorer and customer drilldown")

if filtered.empty:
    st.info("No orders match the current filters, so the order explorer is empty.")
else:
    search_term = st.text_input(
        "Search by customer ID or order ID",
        placeholder="e.g. C000123 or O0070731",
        key="explorer_search",
        help="Case-insensitive partial match on customer_id or order_id. Clears to show all filtered orders.",
    )
    details = filtered.copy()
    if search_term.strip():
        term = search_term.strip()
        mask = (
            details["customer_id"].astype(str).str.contains(term, case=False, na=False)
            | details["order_id"].astype(str).str.contains(term, case=False, na=False)
        )
        details = details[mask]

    if search_term.strip() and details.empty:
        st.warning("No orders match that customer or order ID in the current filters.")
    else:
        if search_term.strip():
            exact_customer = details.loc[
                details["customer_id"].astype(str).str.lower() == search_term.strip().lower()
            ]
            if not exact_customer.empty and exact_customer["customer_id"].nunique() == 1:
                customer_id = exact_customer["customer_id"].astype(str).iloc[0]
                customer_night = exact_customer[exact_customer["is_night"]]
                st.markdown(f"##### Customer drilldown: {customer_id}")
                drill_cols = st.columns(5)
                drill_cols[0].metric(
                    "Filtered orders", num(len(exact_customer)), border=True
                )
                drill_cols[1].metric(
                    "Night orders", num(len(customer_night)), border=True
                )
                drill_cols[2].metric(
                    "Gross GMV", inr(exact_customer["gmv"].sum(), 0), border=True
                )
                drill_cols[3].metric(
                    "Refunds",
                    inr(exact_customer["refund_gmv"].sum(), 2),
                    border=True,
                )
                drill_cols[4].metric(
                    "Variable contribution",
                    inr(exact_customer["variable_contribution"].sum()),
                    border=True,
                )
                st.caption(
                    "Drilldown uses the current filters. Experiment group: "
                    + ", ".join(
                        sorted(exact_customer["experiment_group"].astype(str).unique())
                    )
                    + ". Variable contribution includes refunds and excludes fixed "
                    "night-store costs."
                )

        display_columns = [
            "order_id",
            "customer_id",
            "city",
            "order_date_ist",
            "order_hour_ist",
            "hour_band",
            "experiment_group",
            "gmv",
            "discount",
            "refund_gmv",
            "net_gmv",
            "delivery_fee",
            "rider_cost",
            "packaging_cost",
            "variable_contribution",
            "delivered_minutes",
            "promised_minutes",
            "on_time",
        ]
        st.caption(
            f"Showing {num(min(len(details), 500))} of {num(len(details))} matching delivered "
            "orders (first 500 after search, in dataset order). The core table shows "
            "the main economics fields; use the expander for the full field list."
        )
        explorer_source = details[display_columns].head(500).copy()
        explorer_source["order_date_ist"] = pd.to_datetime(
            explorer_source["order_date_ist"]
        ).dt.strftime("%Y-%m-%d")
        explorer_rename = {
            "order_id": "Order ID",
            "customer_id": "Customer ID",
            "city": "City",
            "order_date_ist": "Order date (IST)",
            "order_hour_ist": "Hour (IST)",
            "hour_band": "Hour band",
            "experiment_group": "Experiment group",
            "gmv": "GMV (₹)",
            "discount": "Discount (₹)",
            "refund_gmv": "Refund GMV (₹)",
            "net_gmv": "Net GMV after refunds (₹)",
            "delivery_fee": "Delivery fee (₹)",
            "rider_cost": "Rider cost (₹)",
            "packaging_cost": "Packaging cost (₹)",
            "variable_contribution": "Variable contribution (₹)",
            "delivered_minutes": "Delivered minutes",
            "promised_minutes": "Promised minutes",
            "on_time": "On time?",
        }
        explorer_full = explorer_source.rename(columns=explorer_rename)
        explorer_full["On time?"] = (
            explorer_full["On time?"].map({True: "Yes", False: "No"}).fillna("–")
        )
        core_columns = [
            "Order ID",
            "Customer ID",
            "City",
            "Order date (IST)",
            "Hour (IST)",
            "Hour band",
            "GMV (₹)",
            "Net GMV after refunds (₹)",
            "Variable contribution (₹)",
            "On time?",
        ]
        money_formats = {
            column: _number_cell(2)
            for column in [
                "GMV (₹)",
                "Discount (₹)",
                "Refund GMV (₹)",
                "Net GMV after refunds (₹)",
                "Delivery fee (₹)",
                "Rider cost (₹)",
                "Packaging cost (₹)",
                "Variable contribution (₹)",
            ]
        }
        st.dataframe(
            styled(explorer_full[core_columns], money_formats),
            hide_index=True,
            width="stretch",
            height=420,
            alt=(
                f"Order-level table showing {min(len(details), 500)} of {num(len(details))} "
                "matching delivered orders with date, hour, band, GMV, net GMV after "
                "refunds, refund-inclusive variable contribution and on-time fields."
            ),
        )
        with st.expander("Show full order fields (costs, fees, timing)"):
            st.dataframe(
                styled(explorer_full, money_formats),
                hide_index=True,
                width="stretch",
                height=420,
                alt=(
                    "Complete order-level table with order and customer IDs, city, date, "
                    "hour, group, GMV, discount, linked refund, net GMV, delivery fee, "
                    "rider cost, packaging cost, variable contribution and timing fields."
                ),
            )
        st.caption(
            "Variable contribution per order includes linked refunds and excludes "
            "fixed night-store costs. Fixed night-store cost is allocated only in the "
            "validated day/night, city and experiment tables above; it is not "
            "attached to individual rows here."
        )

st.divider()

# ---------------------------------------------------------------------------
# All 12 validated answers (reference)
# ---------------------------------------------------------------------------

launch_all = df[df["since_launch"]]
night_launch = launch_all[launch_all["is_night"]]
night_customers_series = night_launch.groupby("customer_id", observed=True)[
    "order_id"
].nunique()
night_customers_count = len(night_customers_series)
night_repeat_count = int((night_customers_series >= 2).sum())
night_repeat_rate = (
    night_repeat_count / night_customers_count * 100 if night_customers_count else np.nan
)
aov_by_band = launch_all.groupby("is_night", observed=True)["gmv"].mean()
ontime_by_band = launch_all.groupby("is_night", observed=True)["on_time"].mean() * 100
refund_rate_by_band = (
    -launch_all.groupby("is_night", observed=True)["refund_gmv"].sum()
    / launch_all.groupby("is_night", observed=True)["gmv"].sum()
    * 100
)
q2_net_gmv = (
    launch_all.groupby("city", observed=True)["net_gmv"].sum().sort_values(ascending=False)
)
audit_lookup = audit.set_index("metric")["count"].to_dict()
validated_city_row = night_city.sort_values("contribution_margin_per_order").iloc[0]
dn_by_band = validated_dn.set_index("hour_band")

answers_rows = [
    (
        "Q1",
        "How many delivered orders are there after cleaning (all 16 weeks)?",
        f"{num(len(df))} delivered orders.",
        "data_quality_audit.csv; cleaned_delivered_orders.csv",
    ),
    (
        "Q2",
        "Net GMV (GMV minus refunds) by city since launch, ranked.",
        "; ".join(f"{city} {inr(value)}" for city, value in q2_net_gmv.items())
        + ".",
        "answers_q1_q5.csv (Q2)",
    ),
    (
        "Q3",
        "Share of since-launch delivered orders that are night orders.",
        f"{pct(launch_all['is_night'].mean() * 100)} "
        f"({num(int(launch_all['is_night'].sum()))} of {num(len(launch_all))}).",
        "answers_q1_q5.csv (Q3)",
    ),
    (
        "Q4",
        "Average order value (gross GMV per delivered order) since launch.",
        f"Day {inr(aov_by_band.get(False, np.nan))}; Night {inr(aov_by_band.get(True, np.nan))}.",
        "answers_q1_q5.csv (Q4)",
    ),
    (
        "Q5",
        "On-time delivery % since launch.",
        f"Day {pct(ontime_by_band.get(False, np.nan))}; Night {pct(ontime_by_band.get(True, np.nan))}.",
        "answers_q1_q5.csv (Q5)",
    ),
    (
        "Q6",
        "Contribution margin per order since launch (fully loaded).",
        f"Day {inr(dn_by_band.loc['Day', 'contribution_margin_per_order'])}; "
        f"Night {inr(dn_by_band.loc['Night', 'contribution_margin_per_order'])}. "
        f"Before fixed night-store cost, night variable contribution is "
        f"{inr(dn_by_band.loc['Night', 'variable_contribution_per_order'])}/order.",
        "contribution_margin_day_night.csv",
    ),
    (
        "Q7",
        "City with the most negative contribution margin per night order.",
        f"{validated_city_row['city']} at "
        f"{inr(validated_city_row['contribution_margin_per_order'])} per night order "
        "(fully loaded).",
        "contribution_margin_by_city.csv",
    ),
    (
        "Q8",
        "Night repeat rate since launch.",
        f"{pct(night_repeat_rate)} ({num(night_repeat_count)} of "
        f"{num(night_customers_count)} customers with at least one night order placed 2+).",
        "answers_q8_q9.csv",
    ),
    (
        "Q9",
        "Refund rate (refunded GMV as % of GMV) since launch.",
        f"Day {pct(refund_rate_by_band.get(False, np.nan))}; "
        f"Night {pct(refund_rate_by_band.get(True, np.nan))}.",
        "answers_q8_q9.csv",
    ),
    (
        "Q10",
        "How many duplicate order rows were removed?",
        f"{num(int(audit_lookup.get('Duplicate rows removed', 0)))} duplicate rows removed.",
        "data_quality_audit.csv; DATA_QUALITY_AUDIT.md",
    ),
    (
        "Q11",
        "How many raw rows have UTC timestamps?",
        f"{num(int(audit_lookup.get('Raw UTC timestamp rows', 0)))} raw rows ended in Z "
        f"(UTC); {num(int(audit_lookup.get('Raw order rows', 0)) - int(audit_lookup.get('Raw UTC timestamp rows', 0)))} "
        "had no timezone suffix and were treated as IST.",
        "data_quality_audit.csv; DATA_QUALITY_AUDIT.md",
    ),
    (
        "Q12",
        "Experiment: night orders per assigned user and % lift since launch.",
        f"Control {control_row['orders_per_assigned_user']:.3f}; free delivery "
        f"{free_row['orders_per_assigned_user']:.3f}; lift +{lift:.2f}% "
        f"(95% CI {orders_test['ci_95_lower']:.4f} to {orders_test['ci_95_upper']:.4f}; "
        f"p = {format_p(orders_test['p_value'])}). Variable contribution/user difference "
        f"{inr(vc_test['difference_free_minus_control'], 2, signed=True)} "
        f"(p = {format_p(vc_test['p_value'])}).",
        "experiment_group_summary.csv; experiment_economics_tests.csv",
    ),
]

with st.expander("Validated answers to all 12 business questions", expanded=False):
    st.dataframe(
        pd.DataFrame(
            answers_rows,
            columns=["Question", "Business question", "Validated answer", "Source"],
        ),
        hide_index=True,
        width="stretch",
        alt="Reference table of validated answers to all 12 Zippto Night Owl business questions with source files.",
    )
    st.caption(
        "Q1–Q12 are documented in ANALYTICAL_ANSWERS.md, DATA_QUALITY_AUDIT.md, "
        "UNIT_ECONOMICS.md, EXPERIMENT_ANALYSIS.md, CFO_DECISION_MEMO.md and the "
        "cleaned_data output files. Run `python validate_project.py` to re-check "
        "every displayed figure."
    )

st.caption(
    "Data sources: cleaned delivered orders (all 16 weeks, "
    f"{num(316981)} rows), linked refunds, validated Q6/Q7 contribution outputs, "
    "and validated experiment outputs. Raw datasets and row-level cleaned CSVs stay "
    "out of Git; rebuild the compact dashboard file with "
    "`python prepare_dashboard_data.py`."
)
