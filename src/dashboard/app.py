from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import psycopg
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class MetricConfig:
    label: str
    col: str
    unit: str
    fmt: str
    lower_is_better: bool | None  # True = pollution (higher is worse), None = neutral weather
    guideline_value: float | None = None
    guideline_label: str | None = None


METRICS: dict[str, MetricConfig] = {
    "PM2.5 (µg/m³)": MetricConfig(
        label="PM2.5",
        col="avg_pm2_5",
        unit="µg/m³",
        fmt=".1f",
        lower_is_better=True,
        guideline_value=15.0,
        guideline_label="WHO 24h Guideline (15 µg/m³)",
    ),
    "US AQI": MetricConfig(
        label="US AQI",
        col="avg_us_aqi",
        unit="AQI",
        fmt=".0f",
        lower_is_better=True,
        guideline_value=50.0,
        guideline_label="Good AQI Threshold (50)",
    ),
    "PM10 (µg/m³)": MetricConfig(
        label="PM10",
        col="avg_pm10",
        unit="µg/m³",
        fmt=".1f",
        lower_is_better=True,
        guideline_value=45.0,
        guideline_label="WHO 24h Guideline (45 µg/m³)",
    ),
    "Temperature (°C)": MetricConfig(
        label="Temperature",
        col="avg_temperature_2m",
        unit="°C",
        fmt=".1f",
        lower_is_better=None,
    ),
    "Relative Humidity (%)": MetricConfig(
        label="Relative Humidity",
        col="avg_relative_humidity_2m",
        unit="%",
        fmt=".1f",
        lower_is_better=None,
    ),
    "Wind Speed (km/h)": MetricConfig(
        label="Wind Speed",
        col="avg_wind_speed_10m",
        unit="km/h",
        fmt=".1f",
        lower_is_better=None,
    ),
}

# Colorblind-friendly palette (Okabe-Ito inspired)
COLOR_GLOBAL = "#64748B"          # Neutral slate gray (baseline)
COLOR_THAILAND = "#0F766E"        # Deep teal (primary highlight)
COLOR_WORSE = "#D95F02"           # Vermilion orange-red (unfavorable delta)
COLOR_BETTER = "#0072B2"          # Strong blue (favorable delta)
COLOR_HIGHER_NEUTRAL = "#D97706"  # Warm amber (higher weather value)
COLOR_LOWER_NEUTRAL = "#2563EB"   # Cool blue (lower weather value)
COLOR_GRID = "rgba(148, 163, 184, 0.2)"
COLOR_ZERO = "rgba(100, 116, 139, 0.55)"

# Colorblind-friendly categorical sequence for multi-city trend lines
CITY_PALETTE = [
    "#0F766E",  # Teal
    "#D95F02",  # Vermilion
    "#0072B2",  # Blue
    "#CC79A7",  # Reddish purple
    "#E69F00",  # Orange
    "#56B4E9",  # Sky blue
    "#009E73",  # Bluish green
    "#64748B",  # Slate
]

st.set_page_config(
    page_title="Thailand vs. Global Weather & Air Quality",
    page_icon="🌤️",
    layout="wide",
)


def get_database_url() -> str:
    try:
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"])
    except Exception:
        pass

    url = os.getenv("DATABASE_URL")
    if not url:
        st.error(
            "Missing `DATABASE_URL`. Set it in Streamlit Secrets (cloud) or `.env` (local)."
        )
        st.stop()
    return url


def run_query(query: str, params: tuple | None = None) -> pd.DataFrame:
    db_url = get_database_url()
    with psycopg.connect(db_url, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
    return pd.DataFrame(rows, columns=columns)


@st.cache_data(ttl=600)
def load_region_daily() -> pd.DataFrame:
    df = run_query(
        """
        SELECT
            observed_date_local,
            region_group,
            city_count,
            avg_temperature_2m,
            avg_relative_humidity_2m,
            avg_wind_speed_10m,
            avg_daily_precipitation,
            avg_pm2_5,
            avg_pm10,
            avg_us_aqi,
            avg_european_aqi
        FROM gold.mart_thailand_vs_global
        ORDER BY observed_date_local, region_group
        """
    )
    df["observed_date_local"] = pd.to_datetime(df["observed_date_local"]).dt.date
    for col in df.columns:
        if col not in ("observed_date_local", "region_group", "city_count"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data(ttl=600)
def load_city_daily() -> pd.DataFrame:
    df = run_query(
        """
        SELECT
            observed_date_local,
            location_id,
            city,
            country,
            region_group,
            hours_observed,
            avg_temperature_2m,
            avg_relative_humidity_2m,
            avg_wind_speed_10m,
            avg_pm2_5,
            avg_pm10,
            avg_us_aqi,
            avg_european_aqi,
            max_pm2_5,
            max_us_aqi,
            total_precipitation
        FROM gold.mart_daily_summary
        ORDER BY observed_date_local DESC, region_group, city
        """
    )
    df["observed_date_local"] = pd.to_datetime(df["observed_date_local"]).dt.date
    numeric_cols = [
        col
        for col in df.columns
        if col
        not in (
            "observed_date_local",
            "location_id",
            "city",
            "country",
            "region_group",
        )
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data(ttl=600)
def load_latest_timestamp() -> str | None:
    df = run_query("SELECT max(observed_at_utc) AS latest_utc FROM gold.fct_city_hourly")
    if df.empty or pd.isna(df.loc[0, "latest_utc"]):
        return None
    ts = pd.to_datetime(df.loc[0, "latest_utc"], utc=True)
    return ts.strftime("%Y-%m-%d %H:%M UTC")


def delta_color_for(diff: float, lower_is_better: bool | None) -> str:
    if abs(diff) < 1e-9:
        return COLOR_GLOBAL
    if lower_is_better is True:
        return COLOR_WORSE if diff > 0 else COLOR_BETTER
    if lower_is_better is False:
        return COLOR_BETTER if diff > 0 else COLOR_WORSE
    return COLOR_HIGHER_NEUTRAL if diff > 0 else COLOR_LOWER_NEUTRAL


def format_val(value: float | None, metric: MetricConfig) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:{metric.fmt}}"


def format_delta(diff: float, pct: float | None, metric: MetricConfig) -> str:
    sign_val = f"{diff:+{metric.fmt}} {metric.unit}"
    if pct is not None and pd.notna(pct):
        return f"{sign_val} ({pct:+.0f}%)"
    return sign_val


def build_trend_figure(
    pivot_df: pd.DataFrame,
    metric: MetricConfig,
    show_guideline: bool,
) -> go.Figure:
    """Dual-line chart with shaded variance between Thailand and Global."""
    df = pivot_df.copy().reset_index()
    has_th = "Thailand" in df.columns
    has_gl = "Global" in df.columns

    if has_th and has_gl:
        df["diff"] = df["Thailand"] - df["Global"]
        df["pct_diff"] = (df["diff"] / df["Global"].replace(0, pd.NA)) * 100
        avg_diff = df["diff"].mean()
        avg_gl = df["Global"].mean()
        avg_pct = (avg_diff / avg_gl * 100) if avg_gl and pd.notna(avg_gl) else None
        direction = "above" if avg_diff >= 0 else "below"
        title_text = (
            f"Thailand {metric.label} averaged {abs(avg_diff):{metric.fmt}} {metric.unit} "
            f"{direction} Global"
            + (f" ({avg_pct:+.0f}%)" if avg_pct is not None else "")
        )
    else:
        df["diff"] = pd.NA
        df["pct_diff"] = pd.NA
        title_text = f"Daily {metric.label} Trend"

    fig = go.Figure()

    if has_gl:
        fig.add_trace(
            go.Scatter(
                x=df["observed_date_local"],
                y=df["Global"],
                name="Global Baseline",
                mode="lines",
                line=dict(color=COLOR_GLOBAL, width=2, dash="dot"),
                hovertemplate=(
                    f"<b>Global</b>: %{{y:{metric.fmt}}} {metric.unit}<extra></extra>"
                ),
            )
        )

    if has_th:
        custom_hover = [
            (
                f"{d:+{metric.fmt}} {metric.unit} ({p:+.0f}%)"
                if pd.notna(d) and pd.notna(p)
                else (f"{d:+{metric.fmt}} {metric.unit}" if pd.notna(d) else "N/A")
            )
            for d, p in zip(df["diff"], df["pct_diff"])
        ]
        fill_color = (
            "rgba(217, 95, 2, 0.14)"
            if (metric.lower_is_better and has_gl and df["diff"].mean() > 0)
            else "rgba(15, 118, 110, 0.14)"
        )
        fig.add_trace(
            go.Scatter(
                x=df["observed_date_local"],
                y=df["Thailand"],
                name="Thailand",
                mode="lines+markers",
                line=dict(color=COLOR_THAILAND, width=3),
                marker=dict(size=5, color=COLOR_THAILAND),
                fill="tonexty" if has_gl else None,
                fillcolor=fill_color,
                customdata=custom_hover,
                hovertemplate=(
                    f"<b>Thailand</b>: %{{y:{metric.fmt}}} {metric.unit}<br>"
                    "<b>Difference</b>: %{customdata}<extra></extra>"
                ),
            )
        )

    if show_guideline and metric.guideline_value is not None:
        fig.add_hline(
            y=metric.guideline_value,
            line_dash="dash",
            line_color="rgba(217, 95, 2, 0.65)",
            line_width=1.5,
            annotation_text=metric.guideline_label,
            annotation_position="top right",
            annotation_font=dict(size=11, color=COLOR_WORSE),
        )

    fig.update_layout(
        title=dict(text=title_text, font=dict(size=16), x=0, xanchor="left"),
        hovermode="x unified",
        height=350,
        margin=dict(l=10, r=20, t=65, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            title=None,
        ),
        xaxis=dict(showgrid=False, title=None),
        yaxis=dict(
            showgrid=True,
            gridcolor=COLOR_GRID,
            zeroline=False,
            title=metric.unit,
        ),
    )
    return fig


def build_city_diverging_figure(
    city_df: pd.DataFrame,
    baseline_val: float,
    baseline_label: str,
    metric: MetricConfig,
) -> go.Figure:
    """Horizontal diverging delta bar chart comparing chosen cities against a baseline."""
    grouped = (
        city_df.groupby(["city", "region_group"], as_index=False)[metric.col]
        .mean()
        .dropna(subset=[metric.col])
    )
    grouped["delta"] = grouped[metric.col] - baseline_val
    grouped["pct_delta"] = (
        (grouped["delta"] / baseline_val * 100) if baseline_val else pd.NA
    )
    grouped = grouped.sort_values("delta", ascending=True)

    grouped["display_city"] = grouped.apply(
        lambda r: f"★ {r['city']}" if r["region_group"] == "Thailand" else r["city"],
        axis=1,
    )
    colors = [
        delta_color_for(d, metric.lower_is_better) for d in grouped["delta"]
    ]
    labels = [
        "Baseline"
        if abs(d) < 1e-9
        else f"{d:+{metric.fmt}} ({p:+.0f}%)" if pd.notna(p) else f"{d:+{metric.fmt}}"
        for d, p in zip(grouped["delta"], grouped["pct_delta"])
    ]

    if len(grouped) >= 2:
        top = grouped.iloc[-1]
        bottom = grouped.iloc[0]
        spread = top[metric.col] - bottom[metric.col]
        title_text = (
            f"{top['city']} is {spread:{metric.fmt}} {metric.unit} higher than {bottom['city']} "
            f"(Baseline: {baseline_label} = {baseline_val:{metric.fmt}} {metric.unit})"
        )
    elif len(grouped) == 1:
        only = grouped.iloc[0]
        direction = "above" if only["delta"] >= 0 else "below"
        title_text = (
            f"{only['city']} is {abs(only['delta']):{metric.fmt}} {metric.unit} "
            f"{direction} {baseline_label} ({baseline_val:{metric.fmt}} {metric.unit})"
        )
    else:
        title_text = f"City Difference vs. {baseline_label}"

    fig = go.Figure(
        go.Bar(
            x=grouped["delta"],
            y=grouped["display_city"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=labels,
            textposition="outside",
            cliponaxis=False,
            customdata=grouped[[metric.col, "pct_delta", "region_group"]].to_numpy(),
            hovertemplate=(
                "<b>%{y}</b> (%{customdata[2]})<br>"
                f"City Avg: %{{customdata[0]:{metric.fmt}}} {metric.unit}<br>"
                f"{baseline_label}: {baseline_val:{metric.fmt}} {metric.unit}<br>"
                f"Difference: %{{x:+{metric.fmt}}} {metric.unit} (%{{customdata[1]:+.0f}}%)"
                "<extra></extra>"
            ),
        )
    )

    fig.add_vline(x=0, line_color=COLOR_ZERO, line_width=1.5)

    max_abs = max(abs(grouped["delta"].min()), abs(grouped["delta"].max()), 1.0)
    fig.update_layout(
        title=dict(text=title_text, font=dict(size=15), x=0, xanchor="left"),
        height=max(260, 34 * len(grouped) + 100),
        margin=dict(l=10, r=95, t=55, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        xaxis=dict(
            title=f"Difference vs. {baseline_label} ({metric.unit})",
            range=[-max_abs * 1.32, max_abs * 1.32],
            showgrid=True,
            gridcolor=COLOR_GRID,
            zeroline=False,
        ),
        yaxis=dict(showgrid=False, title=None),
    )
    return fig


def build_selected_cities_trend_figure(
    city_df: pd.DataFrame,
    selected_cities: list[str],
    baseline_val: float,
    baseline_label: str,
    metric: MetricConfig,
) -> go.Figure:
    """Multi-line daily comparison for the user-selected cities."""
    fig = go.Figure()

    for idx, city in enumerate(selected_cities):
        sub = (
            city_df[city_df["city"] == city]
            .sort_values("observed_date_local")
            .dropna(subset=[metric.col])
        )
        if sub.empty:
            continue
        diffs = sub[metric.col] - baseline_val
        color = CITY_PALETTE[idx % len(CITY_PALETTE)]
        fig.add_trace(
            go.Scatter(
                x=sub["observed_date_local"],
                y=sub[metric.col],
                name=city,
                mode="lines+markers",
                line=dict(color=color, width=2.5),
                marker=dict(size=5, color=color),
                customdata=diffs,
                hovertemplate=(
                    f"<b>{city}</b>: %{{y:{metric.fmt}}} {metric.unit} "
                    f"(%{{customdata:+{metric.fmt}}} vs {baseline_label})<extra></extra>"
                ),
            )
        )

    fig.add_hline(
        y=baseline_val,
        line_dash="dot",
        line_color=COLOR_GLOBAL,
        line_width=1.5,
        annotation_text=f"{baseline_label} ({baseline_val:{metric.fmt}} {metric.unit})",
        annotation_position="top right",
        annotation_font=dict(size=11, color=COLOR_GLOBAL),
    )

    fig.update_layout(
        title=dict(
            text=f"Daily {metric.label} Comparison — {', '.join(selected_cities)}",
            font=dict(size=15),
            x=0,
            xanchor="left",
        ),
        hovermode="x unified",
        height=330,
        margin=dict(l=10, r=20, t=65, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            title=None,
        ),
        xaxis=dict(showgrid=False, title=None),
        yaxis=dict(
            showgrid=True,
            gridcolor=COLOR_GRID,
            zeroline=False,
            title=metric.unit,
        ),
    )
    return fig


def main() -> None:
    st.title("Thailand vs. Global Weather & Air Quality")
    st.caption(
        "Automated daily pipeline powered by Open-Meteo, PostgreSQL (Neon), dbt-postgres, "
        "GitHub Actions, and Streamlit."
    )

    with st.spinner("Loading analytics data from gold layer..."):
        region_df = load_region_daily()
        city_df = load_city_daily()
        latest_utc = load_latest_timestamp()

    if region_df.empty or city_df.empty:
        st.warning("No data found in `gold` tables yet. Run the pipeline first.")
        st.stop()

    min_date: date = region_df["observed_date_local"].min()
    max_date: date = region_df["observed_date_local"].max()
    default_start = max(min_date, max_date - timedelta(days=30))

    all_cities = sorted(city_df["city"].dropna().unique())

    with st.sidebar:
        st.header("Controls")
        selected_key = st.selectbox("Primary metric", list(METRICS.keys()), index=0)
        metric = METRICS[selected_key]

        date_range = st.date_input(
            "Date range (local date)",
            value=(default_start, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = min_date, max_date

        region_filter = st.radio(
            "Region scope",
            ["All", "Thailand", "Global"],
            horizontal=True,
        )

        selected_cities = st.multiselect(
            "Filter cities to compare",
            options=all_cities,
            default=[],
            placeholder="All cities in scope (pick 2+ to compare directly)",
        )

        baseline_options = ["Global Average", "Thailand Average"] + all_cities
        baseline_choice = st.selectbox(
            "Compare against (Baseline)",
            options=baseline_options,
            index=0,
        )

        show_guideline = False
        if metric.guideline_value is not None:
            show_guideline = st.toggle(
                f"Show {metric.guideline_label}",
                value=True,
            )

        if latest_utc:
            st.divider()
            st.caption(f"Latest observation: **{latest_utc}**")
        if st.button("Refresh data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    reg_filtered = region_df[
        (region_df["observed_date_local"] >= start_date)
        & (region_df["observed_date_local"] <= end_date)
    ]
    city_filtered = city_df[
        (city_df["observed_date_local"] >= start_date)
        & (city_df["observed_date_local"] <= end_date)
    ]

    if reg_filtered.empty or city_filtered.empty:
        st.info("No observations in the selected date range. Try widening the dates.")
        st.stop()

    # Compute regional summary KPIs
    pivot_df = reg_filtered.pivot_table(
        index="observed_date_local",
        columns="region_group",
        values=metric.col,
        aggfunc="mean",
    ).sort_index()

    th_mean = (
        float(pivot_df["Thailand"].dropna().mean())
        if "Thailand" in pivot_df.columns and not pivot_df["Thailand"].dropna().empty
        else None
    )
    gl_mean = (
        float(pivot_df["Global"].dropna().mean())
        if "Global" in pivot_df.columns and not pivot_df["Global"].dropna().empty
        else None
    )
    diff_mean = (
        th_mean - gl_mean if th_mean is not None and gl_mean is not None else None
    )
    pct_mean = (
        (diff_mean / gl_mean * 100)
        if diff_mean is not None and gl_mean not in (None, 0)
        else None
    )

    paired = (
        pivot_df[["Thailand", "Global"]].dropna()
        if {"Thailand", "Global"}.issubset(pivot_df.columns)
        else pd.DataFrame()
    )
    if not paired.empty:
        daily_diff = paired["Thailand"] - paired["Global"]
        days_above = int((daily_diff > 0).sum())
        total_days = len(daily_diff)
        peak_date = daily_diff.abs().idxmax()
        peak_diff = float(daily_diff.loc[peak_date])
    else:
        days_above, total_days, peak_date, peak_diff = 0, 0, None, None

    kpi_delta_color = (
        "inverse"
        if metric.lower_is_better is True
        else ("normal" if metric.lower_is_better is False else "off")
    )

    # KPI Strip in bordered cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        with st.container(border=True):
            st.metric(
                f"Thailand Avg {metric.label}",
                f"{format_val(th_mean, metric)} {metric.unit}",
                delta=(
                    f"{format_delta(diff_mean, pct_mean, metric)} vs Global"
                    if diff_mean is not None
                    else None
                ),
                delta_color=kpi_delta_color,
            )
    with c2:
        with st.container(border=True):
            st.metric(
                f"Global Baseline {metric.label}",
                f"{format_val(gl_mean, metric)} {metric.unit}",
                delta=f"{start_date} → {end_date}",
                delta_color="off",
            )
    with c3:
        with st.container(border=True):
            pct_days = (days_above / total_days * 100) if total_days else 0.0
            st.metric(
                "Days Thailand > Global",
                f"{days_above} / {total_days}" if total_days else "N/A",
                delta=f"{pct_days:.0f}% of observed days" if total_days else None,
                delta_color="off",
            )
    with c4:
        with st.container(border=True):
            st.metric(
                "Largest Single-Day Gap",
                (
                    f"{peak_diff:+{metric.fmt}} {metric.unit}"
                    if peak_diff is not None
                    else "N/A"
                ),
                delta=f"on {peak_date}" if peak_date is not None else None,
                delta_color="off",
            )

    # Primary chart: Thailand vs. Global dual-line with shaded variance
    with st.container(border=True):
        trend_fig = build_trend_figure(pivot_df, metric, show_guideline)
        st.plotly_chart(
            trend_fig,
            use_container_width=True,
            config={"displayModeBar": False},
        )

    # Resolve baseline value for city comparison
    if baseline_choice == "Global Average":
        baseline_val = gl_mean
    elif baseline_choice == "Thailand Average":
        baseline_val = th_mean
    else:
        base_series = city_filtered.loc[
            city_filtered["city"] == baseline_choice, metric.col
        ].dropna()
        baseline_val = float(base_series.mean()) if not base_series.empty else None

    # Filter cities for comparison charts
    if selected_cities:
        cities_to_show = list(selected_cities)
        if (
            baseline_choice not in ("Global Average", "Thailand Average")
            and baseline_choice not in cities_to_show
        ):
            cities_to_show.append(baseline_choice)
        city_compare_df = city_filtered[city_filtered["city"].isin(cities_to_show)]
    elif region_filter != "All":
        city_compare_df = city_filtered[city_filtered["region_group"] == region_filter]
    else:
        city_compare_df = city_filtered

    # City Difference Comparison
    with st.container(border=True):
        if baseline_val is not None and not city_compare_df.empty:
            div_fig = build_city_diverging_figure(
                city_compare_df, baseline_val, baseline_choice, metric
            )
            st.plotly_chart(
                div_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )
            st.caption(
                f"★ indicates Thailand cities. Zero line = {baseline_choice} "
                f"({baseline_val:{metric.fmt}} {metric.unit})."
            )

            # When the user chooses specific cities, also show their daily trend side-by-side
            if selected_cities:
                city_trend_fig = build_selected_cities_trend_figure(
                    city_compare_df,
                    cities_to_show,
                    baseline_val,
                    baseline_choice,
                    metric,
                )
                st.plotly_chart(
                    city_trend_fig,
                    use_container_width=True,
                    config={"displayModeBar": False},
                )
        else:
            st.info(
                f"No data available for baseline **{baseline_choice}** in this date range."
            )

    # Detailed table
    with st.expander("Explore Daily City Summary Table"):
        table_df = (
            city_compare_df
            if selected_cities or region_filter != "All"
            else city_filtered
        )
        st.dataframe(table_df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download filtered CSV",
            data=table_df.to_csv(index=False).encode("utf-8"),
            file_name=f"weather_aq_daily_{start_date}_{end_date}.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
