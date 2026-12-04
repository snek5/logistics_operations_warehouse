"""Logistics Operations dashboard (BI layer).

Reads only the dbt datamarts (mart_*) through the read-only warehouse helper.
Run:  uv run logistics-operations bi   (or: uv run streamlit run bi/app.py)
"""

import altair as alt
import pandas as pd
import streamlit as st

from logistics_operations.warehouse import table

st.set_page_config(page_title="Logistics Operations", page_icon="🚚", layout="wide")


# ---------------------------------------------------------------- data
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


# ---------------------------------------------------------------- chart helpers
def show(chart: alt.Chart) -> None:
    st.altair_chart(chart, width="stretch")


def hbar(series: pd.Series, title: str, fmt: str = ",.0f", ascending: bool = False) -> alt.Chart:
    """Horizontal bars sorted by value, with full category labels."""
    df = series.rename("value").rename_axis("label").reset_index()
    return (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("value:Q", title=title, axis=alt.Axis(format=fmt)),
            y=alt.Y("label:N", title=None, sort="x" if ascending else "-x",
                    axis=alt.Axis(labelLimit=320, labelOverlap=False)),
            tooltip=[alt.Tooltip("label:N", title=""), alt.Tooltip("value:Q", title=title, format=fmt)],
        )
        .properties(height=alt.Step(32))  # fixed height per bar, so labels never collide
    )


def lines(df: pd.DataFrame, columns: dict[str, str], title: str, fmt: str = ",.0f",
          zero: bool = True) -> alt.Chart:
    """Monthly line chart. `columns` maps dataframe column -> legend label."""
    long = (
        df.reset_index()
        .melt(id_vars="month_start_date", value_vars=list(columns), var_name="series", value_name="value")
        .replace({"series": columns})
    )
    legend = alt.Legend(orient="bottom", title=None) if len(columns) > 1 else None
    return (
        alt.Chart(long)
        .mark_line()
        .encode(
            x=alt.X("month_start_date:T", title=None),
            y=alt.Y("value:Q", title=title, axis=alt.Axis(format=fmt), scale=alt.Scale(zero=zero)),
            color=alt.Color("series:N", legend=legend),
            tooltip=[alt.Tooltip("month_start_date:T", title="Month", format="%b %Y"),
                     alt.Tooltip("series:N", title=""), alt.Tooltip("value:Q", format=fmt)],
        )
        .properties(height=280)
    )


def monthly_bars(series: pd.Series, title: str, fmt: str = ",.0f") -> alt.Chart:
    df = series.rename("value").reset_index()
    return (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("yearmonth(month_start_date):T", title=None),
            y=alt.Y("value:Q", title=title, axis=alt.Axis(format=fmt)),
            tooltip=[alt.Tooltip("yearmonth(month_start_date):T", title="Month", format="%b %Y"),
                     alt.Tooltip("value:Q", title=title, format=fmt)],
        )
        .properties(height=280)
    )


MONEY = st.column_config.NumberColumn(format="$%,.0f")
PCT = st.column_config.NumberColumn(format="percent")
DATE = st.column_config.DateColumn(format="YYYY-MM-DD")

# ---------------------------------------------------------------- load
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

k = by_year(kpis, years).set_index("month_start_date")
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
        delta = (delta_fmt or fmt).format(value - fn(prev)) if not prev.empty else None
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
        st.markdown("**Monthly revenue vs. estimated fuel cost**")
        show(lines(k, {"total_revenue": "Revenue", "estimated_fuel_cost": "Estimated fuel cost"},
                   "USD", fmt="$,.2s"))
    with right:
        st.markdown("**Monthly loads by booking type**")
        mix = (
            k[["dedicated_loads", "contract_loads", "spot_loads"]]
            .rename(columns={"dedicated_loads": "Dedicated", "contract_loads": "Contract",
                             "spot_loads": "Spot"})
            .reset_index()
            .melt(id_vars="month_start_date", var_name="booking_type", value_name="loads")
        )
        show(
            alt.Chart(mix).mark_bar().encode(
                x=alt.X("yearmonth(month_start_date):T", title=None),
                y=alt.Y("loads:Q", title="Loads"),
                color=alt.Color("booking_type:N", title=None, legend=alt.Legend(orient="bottom")),
                tooltip=[alt.Tooltip("yearmonth(month_start_date):T", title="Month", format="%b %Y"),
                         "booking_type:N", "loads:Q"],
            ).properties(height=280)
        )
    left, right = st.columns(2)
    with left:
        st.markdown("**Contribution margin** (axis not from zero)")
        show(lines(k, {"contribution_margin": "Margin"}, "Margin", fmt=".0%", zero=False))
    with right:
        st.markdown("**Fuel price per gallon** (axis not from zero)")
        show(lines(k, {"fuel_price_per_gallon": "Price"}, "USD / gallon", fmt="$.2f", zero=False))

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
    margin = lane.set_index("lane")["contribution_margin"]
    left, right = st.columns(2)
    with left:
        st.markdown("**Most profitable lanes**")
        show(hbar(margin.head(n), "Contribution margin", fmt=".0%"))
    with right:
        st.markdown("**Least profitable lanes**")
        show(hbar(margin.tail(n), "Contribution margin", fmt=".0%", ascending=True))
    st.dataframe(
        lane, hide_index=True, width="stretch",
        column_config={
            "total_revenue": MONEY, "contribution_after_fuel": MONEY, "contribution_margin": PCT,
            "revenue_per_mile": st.column_config.NumberColumn(format="$%.3f"),
            "base_rate_per_mile": st.column_config.NumberColumn(format="$%.3f"),
        },
    )

    st.subheader("Customers")
    cust = by_year(customers, years)
    # Group by customer_id: names are not unique (e.g. seven different "First Group" accounts).
    cust = cust.assign(on_time_loads=cust["on_time_delivery_rate"] * cust["loads"]).groupby(
        ["customer_id", "customer_name", "customer_type"], as_index=False
    ).agg(loads=("loads", "sum"), total_revenue=("total_revenue", "sum"),
          contribution_after_fuel=("contribution_after_fuel", "sum"),
          on_time_loads=("on_time_loads", "sum"),
          detention_minutes=("total_detention_minutes", "sum"),
          incidents=("incidents", "sum"))
    cust["on_time_delivery_rate"] = cust.pop("on_time_loads") / cust["loads"]
    cust["avg_detention_min"] = cust.pop("detention_minutes") / cust["loads"]
    cust = cust.sort_values("total_revenue", ascending=False)
    left, right = st.columns(2)
    with left:
        st.markdown("**Revenue by customer type**")
        show(hbar(cust.groupby("customer_type")["total_revenue"].sum(), "Revenue", fmt="$,.3s"))
    with right:
        st.markdown("**Top 10 customers by revenue**")
        # Names are not unique, so label with the customer id.
        top = cust.head(10).assign(label=lambda d: d["customer_name"] + " · " + d["customer_id"])
        show(hbar(top.set_index("label")["total_revenue"], "Revenue", fmt="$,.3s"))
    st.dataframe(
        cust, hide_index=True, width="stretch",
        column_config={
            "total_revenue": MONEY, "contribution_after_fuel": MONEY, "on_time_delivery_rate": PCT,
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
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Average truck utilization** (trips ÷ days in month)")
        show(lines(monthly, {"avg_utilization": "Utilization"}, "Utilization", fmt=".2f"))
    with right:
        st.markdown("**Maintenance cost by month**")
        show(monthly_bars(monthly["maintenance_cost"], "USD", fmt="$,.2s"))

    per_truck = t.groupby(["truck_id", "make", "model_year"], as_index=False).agg(
        trips=("trips_completed", "sum"), miles=("total_miles", "sum"),
        revenue=("total_revenue", "sum"), maintenance_cost=("maintenance_cost", "sum"),
        maintenance_events=("maintenance_events", "sum"), downtime_hours=("downtime_hours", "sum"),
        avg_utilization=("utilization_rate", "mean"),
    )
    # Trucks that never ran (Inactive / in Maintenance) have no per-mile cost.
    running = per_truck[per_truck["miles"] > 0].copy()
    running["maintenance_cost_per_mile"] = running["maintenance_cost"] / running["miles"]
    make = running.groupby("make")[["maintenance_cost", "miles"]].sum()

    left, right = st.columns([1, 2])
    with left:
        st.markdown("**Maintenance cost per mile by make**")
        show(hbar(make["maintenance_cost"] / make["miles"], "USD per mile", fmt="$.3f"))
    with right:
        st.markdown(f"**Trucks by maintenance cost per mile** ({len(running)} trucks with trips; "
                    f"{len(per_truck) - len(running)} parked trucks excluded)")
        st.dataframe(
            running.sort_values("maintenance_cost_per_mile", ascending=False),
            hide_index=True, width="stretch", height=300,
            column_config={
                "model_year": st.column_config.NumberColumn(format="%d"),
                "revenue": MONEY, "maintenance_cost": MONEY,
                "maintenance_cost_per_mile": st.column_config.NumberColumn(format="$%.4f"),
                "avg_utilization": st.column_config.NumberColumn(format="%.2f"),
            },
        )

    st.subheader("Fuel card spend")
    f = by_year(fuel, years)
    by_state = f.groupby("location_state")[["fuel_spend", "gallons"]].sum()
    left, right = st.columns(2)
    with left:
        st.markdown("**Spend by month**")
        show(monthly_bars(f.groupby("month_start_date")["fuel_spend"].sum(), "USD", fmt="$,.2s"))
    with right:
        st.markdown(
            f"**Spend by purchase state** (average price ${by_state['fuel_spend'].sum() / by_state['gallons'].sum():.2f}"
            f"/gal; it barely varies by state)"
        )
        show(hbar(by_state["fuel_spend"], "USD", fmt="$,.2s"))

# ---------------------------------------------------------------- drivers
with tab_drivers:
    st.subheader("Driver scorecard (2022–2024)")
    status = st.multiselect("Employment status", ["Active", "Terminated"], default=["Active"])
    sc = scorecard[scorecard["employment_status"].isin(status)]
    st.markdown("**On-time delivery vs. incidents per million miles** (each dot is a driver, sized by miles)")
    show(
        alt.Chart(sc).mark_circle(opacity=0.7).encode(
            x=alt.X("on_time_delivery_rate:Q", title="On-time delivery rate",
                    scale=alt.Scale(zero=False), axis=alt.Axis(format=".0%")),
            y=alt.Y("incidents_per_million_miles:Q", title="Incidents per million miles"),
            size=alt.Size("total_miles:Q", title="Total miles", legend=alt.Legend(orient="bottom")),
            color=alt.Color("employment_status:N", title=None, legend=alt.Legend(orient="bottom")),
            tooltip=["driver_name:N", "home_terminal:N",
                     alt.Tooltip("on_time_delivery_rate:Q", format=".1%"),
                     alt.Tooltip("incidents_per_million_miles:Q", format=".2f"),
                     alt.Tooltip("total_miles:Q", format=",")],
        ).properties(height=360)
    )
    st.dataframe(
        sc.sort_values("total_revenue", ascending=False), hide_index=True, width="stretch",
        column_config={
            "hire_date": DATE, "first_trip_date": DATE, "last_trip_date": DATE,
            "total_revenue": MONEY, "contribution_after_fuel": MONEY, "claim_amount": MONEY,
            "on_time_delivery_rate": PCT,
            "revenue_per_mile": st.column_config.NumberColumn(format="$%.3f"),
        },
    )

    st.subheader("Driver trend")
    # Select by driver_id: names are not unique (e.g. two different "Thomas Gonzalez").
    drivers = (
        driver_months[["driver_id", "driver_name"]].drop_duplicates()
        .sort_values(["driver_name", "driver_id"])
    )
    label = dict(zip(drivers["driver_id"], drivers["driver_name"] + " · " + drivers["driver_id"]))
    ids = list(drivers["driver_id"])
    top_id = sc.sort_values("total_revenue", ascending=False)["driver_id"].iloc[0] if len(sc) else ids[0]
    driver_id = st.selectbox("Driver", ids, index=ids.index(top_id), format_func=label.get)
    one = by_year(driver_months, years).query("driver_id == @driver_id").set_index("month_start_date")
    left, right = st.columns(2)
    with left:
        st.markdown("**Miles per month**")
        show(monthly_bars(one["total_miles"], "Miles"))
    with right:
        st.markdown("**Average MPG** (axis not from zero)")
        show(lines(one, {"average_mpg": "MPG"}, "MPG", fmt=".1f", zero=False))

# ---------------------------------------------------------------- safety
with tab_safety:
    s = by_year(safety, years)
    st.subheader("Safety incidents")
    c = st.columns(4)
    c[0].metric("Incidents", f"{s['incidents'].sum():,}")
    c[1].metric("Preventable", f"{s['preventable_incidents'].sum():,}")
    c[2].metric("Per million miles", f"{ratio(s['incidents'].sum() * 1e6, k['total_miles'].sum()):.2f}")
    c[3].metric("Claims", f"${s['claim_amount'].sum() / 1e6:,.2f}M")

    left, right = st.columns(2)
    with left:
        st.markdown("**Incidents by quarter and type**")
        s_q = (
            s.assign(quarter=s["month_start_date"].dt.to_period("Q").dt.start_time)
            .groupby(["quarter", "incident_type"], as_index=False)["incidents"].sum()
        )
        show(
            alt.Chart(s_q).mark_bar().encode(
                x=alt.X("quarter:T", title=None, timeUnit="yearquarter",
                        axis=alt.Axis(format="Q%q %Y", labelAngle=-45)),
                y=alt.Y("incidents:Q", title="Incidents"),
                color=alt.Color("incident_type:N", title=None,
                                legend=alt.Legend(orient="bottom", columns=3, labelLimit=200)),
                tooltip=[alt.Tooltip("quarter:T", format="Q%q %Y", title="Quarter"),
                         "incident_type:N", "incidents:Q"],
            ).properties(height=320)
        )
    with right:
        st.markdown("**Claim amount by incident type**")
        show(hbar(s.groupby("incident_type")["claim_amount"].sum(), "USD", fmt="$,.3s"))
    st.dataframe(
        s.groupby("incident_type", as_index=False)[
            ["incidents", "at_fault_incidents", "preventable_incidents", "injury_incidents",
             "claim_amount"]
        ].sum().sort_values("incidents", ascending=False),
        hide_index=True, width="stretch",
        column_config={"claim_amount": MONEY},
    )
