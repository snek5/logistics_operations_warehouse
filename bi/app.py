"""Logistics Operations dashboard (BI layer).

Reads only the dbt datamarts (mart_*) through the read-only warehouse helper.
Run:  uv run logistics-operations bi   (or: uv run streamlit run bi/app.py)
"""

import pandas as pd
import streamlit as st

from logistics_operations.warehouse import table

st.set_page_config(page_title="Logistics Operations", page_icon="🚚", layout="wide")


@st.cache_data(ttl=600, show_spinner="Loading from warehouse…")
def load(schema: str, name: str) -> pd.DataFrame:
    df = table(schema, name)
    if "month_start_date" in df:
        df["month_start_date"] = pd.to_datetime(df["month_start_date"])
        df["year"] = df["month_start_date"].dt.year
    return df


def by_year(df: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    return df[df["year"].isin(years)] if "year" in df else df


def ratio(num: float, den: float) -> float:
    return num / den if den else float("nan")


kpis = load("mart_operations", "ops_kpis_monthly")
lanes = load("mart_operations", "ops_lane_monthly")
customers = load("mart_operations", "ops_customer_monthly")
trucks = load("mart_fleet", "fleet_truck_monthly")
fuel = load("mart_fleet", "fleet_fuel_purchases_monthly")
driver_months = load("mart_drivers", "driver_monthly_performance")
scorecard = load("mart_drivers", "driver_scorecard")
safety = load("mart_safety", "safety_incidents_monthly")

# ---------------------------------------------------------------- sidebar
all_years = sorted(kpis["year"].unique())
st.sidebar.title("🚚 Logistics Ops")
years = st.sidebar.multiselect("Year", all_years, default=all_years)
if not years:
    st.warning("Select at least one year.")
    st.stop()
st.sidebar.caption(
    "Source: Postgres datamarts built by dbt. "
    "Margin = contribution after **estimated** fuel cost (no driver pay/overhead in source)."
)
if st.sidebar.button("Reload data"):
    st.cache_data.clear()
    st.rerun()

k = by_year(kpis, years)
st.title("Logistics Operations")
tab_overview, tab_ops, tab_fleet, tab_drivers, tab_safety = st.tabs(
    ["Overview", "Lanes & Customers", "Fleet", "Drivers", "Safety"]
)

# ---------------------------------------------------------------- overview
with tab_overview:
    latest = max(years)
    cur, prev = kpis[kpis["year"] == latest], kpis[kpis["year"] == latest - 1]

    def kpi(col, label, fn, fmt, delta_fmt=None):
        value = fn(cur)
        delta = None
        if not prev.empty:
            d = value - fn(prev)
            delta = (delta_fmt or fmt).format(d)
        col.metric(label, fmt.format(value), delta)

    st.subheader(f"{latest} at a glance" + (" vs prior year" if not prev.empty else ""))
    c = st.columns(5)
    kpi(c[0], "Loads", lambda d: d["loads"].sum(), "{:,.0f}", "{:+,.0f}")
    kpi(c[1], "Revenue", lambda d: d["total_revenue"].sum() / 1e6, "${:,.2f}M", "{:+,.2f}M")
    kpi(c[2], "Contribution margin",
        lambda d: ratio(d["contribution_after_fuel"].sum(), d["total_revenue"].sum()) * 100,
        "{:.1f}%", "{:+.1f} pp")
    kpi(c[3], "Revenue / mile",
        lambda d: ratio(d["total_revenue"].sum(), d["total_miles"].sum()), "${:.3f}", "{:+.3f}")
    kpi(c[4], "On-time delivery",
        lambda d: ratio((d["on_time_delivery_rate"] * d["loads"]).sum(), d["loads"].sum()) * 100,
        "{:.1f}%", "{:+.1f} pp")

    left, right = st.columns(2)
    with left:
        st.markdown("**Monthly revenue vs. estimated fuel cost ($)**")
        st.line_chart(k.set_index("month_start_date")[["total_revenue", "estimated_fuel_cost"]])
    with right:
        st.markdown("**Monthly loads by booking type**")
        st.bar_chart(
            k.set_index("month_start_date")[["dedicated_loads", "contract_loads", "spot_loads"]]
        )
    left, right = st.columns(2)
    with left:
        st.markdown("**Contribution margin**")
        st.line_chart(k.set_index("month_start_date")["contribution_margin"])
    with right:
        st.markdown("**Fuel price per gallon ($)**")
        st.line_chart(k.set_index("month_start_date")["fuel_price_per_gallon"])

# ---------------------------------------------------------------- lanes & customers
with tab_ops:
    lane = (
        by_year(lanes, years)
        .groupby("lane", as_index=False)
        .agg(loads=("loads", "sum"), total_miles=("total_miles", "sum"),
             total_revenue=("total_revenue", "sum"),
             contribution_after_fuel=("contribution_after_fuel", "sum"),
             base_rate_per_mile=("base_rate_per_mile", "max"))
    )
    lane["contribution_margin"] = lane["contribution_after_fuel"] / lane["total_revenue"]
    lane["revenue_per_mile"] = lane["total_revenue"] / lane["total_miles"]
    lane = lane.sort_values("contribution_margin", ascending=False)

    st.subheader("Lane profitability")
    n = st.slider("Lanes to show (top and bottom by margin)", 5, 20, 10)
    left, right = st.columns(2)
    left.markdown("**Most profitable lanes**")
    left.bar_chart(lane.head(n).set_index("lane")["contribution_margin"], horizontal=True)
    right.markdown("**Least profitable lanes**")
    right.bar_chart(lane.tail(n).set_index("lane")["contribution_margin"], horizontal=True)
    st.dataframe(
        lane, hide_index=True, width="stretch",
        column_config={
            "total_revenue": st.column_config.NumberColumn(format="$%.0f"),
            "contribution_after_fuel": st.column_config.NumberColumn(format="$%.0f"),
            "contribution_margin": st.column_config.NumberColumn(format="percent"),
            "revenue_per_mile": st.column_config.NumberColumn(format="$%.3f"),
            "base_rate_per_mile": st.column_config.NumberColumn(format="$%.3f"),
        },
    )

    st.subheader("Customers")
    cust = by_year(customers, years)
    cust = cust.assign(on_time_loads=cust["on_time_delivery_rate"] * cust["loads"]).groupby(
        ["customer_name", "customer_type"], as_index=False
    ).agg(loads=("loads", "sum"), total_revenue=("total_revenue", "sum"),
          contribution_after_fuel=("contribution_after_fuel", "sum"),
          on_time_loads=("on_time_loads", "sum"),
          detention_minutes=("total_detention_minutes", "sum"),
          incidents=("incidents", "sum"))
    cust["on_time_delivery_rate"] = cust.pop("on_time_loads") / cust["loads"]
    cust["avg_detention_min"] = cust.pop("detention_minutes") / cust["loads"]
    cust = cust.sort_values("total_revenue", ascending=False)
    st.markdown("**Revenue by customer type**")
    st.bar_chart(cust.groupby("customer_type")["total_revenue"].sum())
    st.dataframe(
        cust, hide_index=True, width="stretch",
        column_config={
            "total_revenue": st.column_config.NumberColumn(format="$%.0f"),
            "contribution_after_fuel": st.column_config.NumberColumn(format="$%.0f"),
            "on_time_delivery_rate": st.column_config.NumberColumn(format="percent"),
            "avg_detention_min": st.column_config.NumberColumn(format="%.0f"),
        },
    )

# ---------------------------------------------------------------- fleet
with tab_fleet:
    t = by_year(trucks, years)
    st.subheader("Fleet utilization & maintenance")
    monthly = t.groupby("month_start_date").agg(
        avg_utilization=("utilization_rate", "mean"),
        maintenance_cost=("maintenance_cost", "sum"),
        downtime_hours=("downtime_hours", "sum"),
    )
    left, right = st.columns(2)
    left.markdown("**Average truck utilization (trips ÷ days in month)**")
    left.line_chart(monthly["avg_utilization"])
    right.markdown("**Maintenance cost ($) by month**")
    right.bar_chart(monthly["maintenance_cost"])

    per_truck = t.groupby(["truck_id", "make", "model_year"], as_index=False).agg(
        trips=("trips_completed", "sum"), miles=("total_miles", "sum"),
        revenue=("total_revenue", "sum"), maintenance_cost=("maintenance_cost", "sum"),
        maintenance_events=("maintenance_events", "sum"), downtime_hours=("downtime_hours", "sum"),
        avg_utilization=("utilization_rate", "mean"),
    )
    per_truck["maintenance_cost_per_mile"] = per_truck["maintenance_cost"] / per_truck["miles"]
    st.markdown("**Maintenance cost per mile by make**")
    make = per_truck.groupby("make")[["maintenance_cost", "miles"]].sum()
    st.bar_chart(make["maintenance_cost"] / make["miles"])
    st.dataframe(
        per_truck.sort_values("maintenance_cost_per_mile", ascending=False),
        hide_index=True, width="stretch",
        column_config={
            "revenue": st.column_config.NumberColumn(format="$%.0f"),
            "maintenance_cost": st.column_config.NumberColumn(format="$%.0f"),
            "maintenance_cost_per_mile": st.column_config.NumberColumn(format="$%.4f"),
            "avg_utilization": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    st.subheader("Fuel card spend")
    f = by_year(fuel, years)
    left, right = st.columns(2)
    left.markdown("**Spend by month ($)**")
    left.bar_chart(f.groupby("month_start_date")["fuel_spend"].sum())
    by_state = f.groupby("location_state")[["fuel_spend", "gallons"]].sum()
    by_state["avg_price_per_gallon"] = by_state["fuel_spend"] / by_state["gallons"]
    right.markdown("**Average price per gallon by state ($)**")
    right.bar_chart(by_state["avg_price_per_gallon"].sort_values(ascending=False))

# ---------------------------------------------------------------- drivers
with tab_drivers:
    st.subheader("Driver scorecard (2022–2024)")
    status = st.multiselect("Employment status", ["Active", "Terminated"], default=["Active"])
    sc = scorecard[scorecard["employment_status"].isin(status)]
    st.markdown("**On-time delivery vs. incidents per million miles** (each dot is a driver)")
    st.scatter_chart(sc, x="on_time_delivery_rate", y="incidents_per_million_miles",
                     size="total_miles", color="employment_status")
    st.dataframe(
        sc.sort_values("total_revenue", ascending=False), hide_index=True, width="stretch",
        column_config={
            "total_revenue": st.column_config.NumberColumn(format="$%.0f"),
            "contribution_after_fuel": st.column_config.NumberColumn(format="$%.0f"),
            "claim_amount": st.column_config.NumberColumn(format="$%.0f"),
            "on_time_delivery_rate": st.column_config.NumberColumn(format="percent"),
            "revenue_per_mile": st.column_config.NumberColumn(format="$%.3f"),
        },
    )

    st.subheader("Driver trend")
    name = st.selectbox("Driver", sorted(driver_months["driver_name"].unique()))
    one = by_year(driver_months, years).query("driver_name == @name").set_index("month_start_date")
    left, right = st.columns(2)
    left.markdown("**Miles per month**")
    left.bar_chart(one["total_miles"])
    right.markdown("**Average MPG**")
    right.line_chart(one["average_mpg"])

# ---------------------------------------------------------------- safety
with tab_safety:
    s = by_year(safety, years)
    st.subheader("Safety incidents")
    c = st.columns(4)
    miles = k["total_miles"].sum()
    c[0].metric("Incidents", f"{s['incidents'].sum():,}")
    c[1].metric("Preventable", f"{s['preventable_incidents'].sum():,}")
    c[2].metric("Per million miles", f"{ratio(s['incidents'].sum() * 1e6, miles):.2f}")
    c[3].metric("Claims", f"${s['claim_amount'].sum() / 1e6:,.2f}M")

    left, right = st.columns(2)
    left.markdown("**Incidents by quarter and type**")
    s_q = s.assign(quarter=s["month_start_date"].dt.to_period("Q").dt.start_time)
    left.bar_chart(s_q.pivot_table(index="quarter", columns="incident_type",
                                   values="incidents", aggfunc="sum", fill_value=0))
    right.markdown("**Claim amount by type ($)**")
    right.bar_chart(s.groupby("incident_type")["claim_amount"].sum().sort_values())
    st.dataframe(
        s.groupby("incident_type", as_index=False)[
            ["incidents", "at_fault_incidents", "preventable_incidents", "injury_incidents",
             "claim_amount"]
        ].sum().sort_values("incidents", ascending=False),
        hide_index=True, width="stretch",
        column_config={"claim_amount": st.column_config.NumberColumn(format="$%.0f")},
    )
