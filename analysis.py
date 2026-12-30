"""Reproducible product analytics for the Olist marketplace."""

from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns

CUTOFF = pd.Period("2018-08", freq="M")
END_DATE = CUTOFF.to_timestamp(how="end")
START_ICE = pd.Period("2017-06", freq="M")
VALID_STATUSES = {"approved", "invoiced", "processing", "shipped", "delivered"}
FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "items": "olist_order_items_dataset.csv",
}
DATES = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_customer_date", "order_estimated_delivery_date",
]
BLUE = "#245B78"
TEAL = "#007F80"
CORAL = "#D56C47"
INK = "#233B48"
MUTED = "#526977"


def load_data(data_dir):
    """Load the three CSVs and validate primary keys."""
    root = Path(data_dir)
    orders = pd.read_csv(root / FILES["orders"], parse_dates=DATES)
    customers = pd.read_csv(root / FILES["customers"])
    items = pd.read_csv(root / FILES["items"])

    assert orders.order_id.is_unique, "Duplicate order_id"
    assert customers.customer_id.is_unique, "Duplicate customer_id"
    assert not items.duplicated(["order_id", "order_item_id"]).any()
    assert orders.order_purchase_timestamp.notna().all()
    return orders, customers, items


def prepare_purchases(orders, customers, items, cutoff=CUTOFF):
    """Filter confirmed orders and keep one row per order."""
    merged = orders.merge(
        customers[["customer_id", "customer_unique_id"]],
        on="customer_id", how="left", validate="one_to_one"
    )
    assert merged.customer_unique_id.notna().all()
    approved = merged.order_approved_at.notna()
    status_ok = merged.order_status.isin(VALID_STATUSES)
    valid = (approved & status_ok) | merged.order_status.eq("delivered")
    merged["purchase_month"] = (
        merged.order_purchase_timestamp.dt.to_period("M")
    )
    purchase = merged.loc[
        valid & merged.purchase_month.le(cutoff)
    ].copy()

    values = items.groupby("order_id").price.sum(min_count=1)
    purchase = purchase.merge(
        values.rename("order_value"),
        on="order_id", how="left", validate="one_to_one"
    )
    assert purchase.order_id.is_unique
    return merged, purchase


def cohort_retention(purchase, cutoff=CUTOFF):
    """Return counts and monthly cohort retention percentages."""
    data = purchase.loc[purchase.purchase_month.le(cutoff)].copy()
    data["cohort"] = data.groupby("customer_unique_id")[
        "purchase_month"
    ].transform("min")
    data["age"] = (
        data.purchase_month.astype("int64") - data.cohort.astype("int64")
    )
    counts = (
        data.groupby(["cohort", "age"]).customer_unique_id
        .nunique().unstack()
    )
    ages = range((cutoff - counts.index.min()).n + 1)
    counts = counts.reindex(columns=ages)
    observed = pd.DataFrame(
        [[m + age <= cutoff for age in counts.columns]
         for m in counts.index],
        index=counts.index, columns=counts.columns
    )
    counts = counts.fillna(0).where(observed)
    retention = counts.div(counts[0], axis=0) * 100
    return counts, retention


def monthly_metrics(purchase, all_orders):
    """Monthly metrics: GMV, buyers, retention, orders and cancellations."""
    months = pd.period_range(
        purchase.purchase_month.min(), CUTOFF, freq="M"
    )
    g = purchase.groupby("purchase_month")
    result = pd.DataFrame({
        "gmv_brl": g.order_value.sum(min_count=1),
        "active_buyers": g.customer_unique_id.nunique(),
        "confirmed_orders": g.order_id.nunique(),
    }).reindex(months)
    result.index.name = "month"
    result["gmv_per_buyer_brl"] = (
        result.gmv_brl / result.active_buyers
    )

    sets = g.customer_unique_id.agg(set)
    repeat = {}
    for month in months:
        if month in sets and month - 1 in sets:
            previous = sets.loc[month - 1]
            current = sets.loc[month]
            repeat[month] = 100 * len(current & previous) / len(previous)
    result["monthly_retention_pct"] = pd.Series(repeat)
    full = all_orders.loc[all_orders.purchase_month.le(CUTOFF)].copy()
    full["is_canceled"] = full.order_status.eq("canceled")
    full["is_delivered"] = full.order_status.eq("delivered")
    raw = full.groupby("purchase_month").agg(
        all_orders=("order_id", "nunique"),
        canceled_orders=("is_canceled", "sum"),
        delivered_orders=("is_delivered", "sum")
    )
    result = result.join(raw)
    result["cancel_rate_pct"] = (
        100 * result.canceled_orders / result.all_orders
    )
    return result


def delivery_repeat_analysis(purchase, cutoff=END_DATE, days=90):
    """Descriptive 90-day repeat rate after the first delivered order.

    Use the first observed confirmed purchase per buyer; it must be
    delivered with known dates. Every included buyer has an equally
    long follow-up window after actual delivery. Purchases before or
    at delivery are excluded from the repeat event.
    """
    s = purchase.sort_values(["order_purchase_timestamp", "order_id"])
    first = s.drop_duplicates("customer_unique_id", keep="first").copy()
    first = first.loc[
        first.order_status.eq("delivered")
        & first.order_delivered_customer_date.notna()
        & first.order_estimated_delivery_date.notna()
    ].copy()
    delivery = first.order_delivered_customer_date
    first["followup_end"] = delivery + pd.Timedelta(days=days)
    first = first.loc[
        first.followup_end.le(cutoff)
        & delivery.ge(first.order_purchase_timestamp)
    ].copy()
    actual_day = first.order_delivered_customer_date.dt.normalize()
    promised_day = first.order_estimated_delivery_date.dt.normalize()
    first["delivery_group"] = np.where(
        actual_day > promised_day, "Late", "On time"
    )
    anchors = first[[
        "customer_unique_id", "order_id",
        "order_delivered_customer_date", "followup_end"
    ]].rename(columns={"order_id": "first_order_id"})
    events = s[[
        "customer_unique_id", "order_id", "order_purchase_timestamp"
    ]].merge(anchors, on="customer_unique_id", validate="many_to_one")
    repeat = events.loc[
        events.order_id.ne(events.first_order_id)
        & events.order_purchase_timestamp.gt(
            events.order_delivered_customer_date
        )
        & events.order_purchase_timestamp.le(events.followup_end),
        "customer_unique_id"
    ]
    first["repeat_90d"] = first.customer_unique_id.isin(repeat)
    summary = first.groupby("delivery_group").agg(
        eligible_buyers=("customer_unique_id", "nunique"),
        repeat_buyers=("repeat_90d", "sum"),
    ).reindex(["On time", "Late"])
    summary["repeat_rate_pct"] = (
        100 * summary.repeat_buyers / summary.eligible_buyers
    )
    return summary


def impact_score(incremental_orders):
    """Map rounded projected orders to the scenario scale."""
    thresholds = [50, 150, 350, 750, 1550, 3150, 6350, 12750, 25550]
    return int(np.searchsorted(thresholds, incremental_orders, side="left") + 1)


def prioritization(all_orders, purchase, retention):
    """Illustrative opportunity sizing; no causal effects inferred."""
    conversion = retention[1].median() / 100
    period = all_orders.purchase_month.between(START_ICE, CUTOFF)
    observed = all_orders.loc[period]
    canceled = observed.order_status.eq("canceled").sum()
    actual = observed.order_delivered_customer_date.dt.normalize()
    promised = observed.order_estimated_delivery_date.dt.normalize()
    late = observed.loc[
        observed.order_status.eq("delivered") & actual.gt(promised)
    ]
    late_buyers = late.customer_unique_id.nunique()
    one_order = purchase.groupby("customer_unique_id").order_id.nunique()
    eligible = purchase.loc[
        purchase.purchase_month.ge(START_ICE)
        & purchase.customer_unique_id.isin(one_order[one_order.eq(1)].index)
    ].customer_unique_id.nunique()
    table = pd.DataFrame({
        "hypothesis": ["Fix order processing", "Reduce late deliveries",
                       "Introduce payment option"],
        "eligible_opportunities": [canceled, late_buyers, eligible],
        "projected_additional_orders": [
            int(canceled), round(late_buyers * conversion),
            round(eligible * conversion)
        ],
        "confidence": [8, 10, 5],
        "ease": [6, 4, 9],
    })
    table["impact"] = table.projected_additional_orders.map(impact_score)
    table["ice"] = table.impact * table.confidence * table.ease
    return table.sort_values("ice", ascending=False).reset_index(drop=True)


def style():
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelcolor": INK,
        "axes.edgecolor": "#CBD5D9",
        "grid.color": "#E6ECEF",
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def plot_cohorts(retention, counts, output=None):
    style()
    display = retention.loc[:, 1:12].copy()
    display.index = [
        f"{m}  ({int(counts.loc[m, 0]):,})" for m in display.index
    ]
    display.columns = [f"M{i}" for i in display.columns]
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.set_facecolor("#EDF1F3")
    sns.heatmap(
        display, mask=display.isna(), annot=True, fmt=".2f",
        cmap="Blues", vmin=0, vmax=1, linewidths=0.6,
        annot_kws={"fontsize": 8},
        cbar_kws={"label": "Retention (%) · color scale capped at 1%"},
        ax=ax
    )
    ax.set_title("Repeat purchasing is rare across monthly cohorts", pad=15)
    ax.set_xlabel("Calendar months after first confirmed order")
    ax.set_ylabel("First-purchase cohort (buyers)")
    ax.tick_params(axis="y", rotation=0)
    fig.tight_layout()
    if output:
        fig.savefig(output, dpi=160, bbox_inches="tight")
    return fig


def plot_dashboard(metrics, counts, retention, delivery, output=None):
    style()
    m = metrics.loc["2017-01":]
    t = m.index.to_timestamp()
    fig, axes = plt.subplots(2, 3, figsize=(16, 9.4))
    ax = axes.ravel()

    ax[0].plot(t, m.gmv_brl / 1e6, color=BLUE, marker="o", ms=3)
    ax[0].set_title("Monthly GMV")
    ax[0].set_ylabel("Million BRL")
    ax[1].plot(t, m.active_buyers, color=TEAL, marker="o", ms=3)
    ax[1].set_title("Monthly active buyers")
    ax[1].yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax[1].set_ylabel("Unique buyers")
    ax[2].plot(t, m.gmv_per_buyer_brl, color=BLUE, marker="o", ms=3)
    ax[2].set_title("GMV per active buyer")
    ax[2].set_ylabel("BRL per buyer")

    normal_m = m.loc["2017-02":]
    ax[3].plot(normal_m.index.to_timestamp(),
               normal_m.monthly_retention_pct, color=CORAL,
               marker="o", ms=4)
    ax[3].set_title("Adjacent-month buyer retention")
    ax[3].set_ylabel("% of previous month's buyers")
    ax[3].set_ylim(0, 1.0)

    fixed = retention.loc[retention[6].notna(), 1:6]
    ax[4].plot(fixed.columns, fixed.median(), color=TEAL, marker="s",
               label="Fixed cohorts (n=17)")
    ax[4].plot(range(1, 7), retention.loc[:, 1:6].median(),
               linestyle="--", marker="o", color=BLUE,
               label="All observed cohorts")
    ax[4].set_title("Cohort retention (M1–M6)")
    ax[4].set_ylabel("Median retention (%)")
    ax[4].set_xlabel("Months since first order")
    ax[4].set_xticks(range(1, 7))
    ax[4].set_ylim(0, .6)
    ax[4].legend(fontsize=8, frameon=False)

    bars = ax[5].bar(delivery.index, delivery.repeat_rate_pct,
                     color=[TEAL, CORAL], width=.55)
    ax[5].set_title("90-day repeat after first delivery")
    ax[5].set_ylabel("Eligible buyers (%)")
    ax[5].set_ylim(0, max(delivery.repeat_rate_pct) * 1.3)
    for bar, (_, row) in zip(bars, delivery.iterrows()):
        ax[5].annotate(
            f"{row.repeat_rate_pct:.2f}%\nn={int(row.eligible_buyers):,}",
            (bar.get_x() + bar.get_width()/2, bar.get_height()),
            ha="center", va="bottom", fontsize=9, xytext=(0, 5),
            textcoords="offset points"
        )
    for i in [0, 1, 2, 3]:
        ax[i].tick_params(axis="x", rotation=30)
        ax[i].set_xlim(t[0], t[-1])
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.suptitle("OLIST / MARKETPLACE PERFORMANCE", x=.05, y=.98,
                 ha="left", fontsize=23, fontweight="bold", color=INK)
    fig.text(.05, .935,
             "Confirmed orders · Jan 2017–Aug 2018 trends ·"
             " 90-day delivery follow-up is descriptive, not causal",
             color=MUTED, fontsize=12)
    fig.subplots_adjust(left=.065, right=.98, bottom=.10, top=.87,
                        hspace=.56, wspace=.35)
    if output:
        fig.savefig(output, dpi=155, bbox_inches="tight")
    return fig


def plot_hypotheses(table, output=None):
    style()
    fig, ax = plt.subplots(figsize=(9, 4.1))
    bars = ax.barh(table.hypothesis, table.ice, color=[TEAL, BLUE, "#A5BDC8"])
    ax.invert_yaxis()
    ax.bar_label(bars, padding=5)
    ax.set_xlim(0, 220)
    ax.set_title("Scenario prioritization | ICE score")
    ax.set_xlabel("Impact × Confidence × Ease")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    if output:
        fig.savefig(output, dpi=160, bbox_inches="tight")
    return fig


def run(data_dir, output_root):
    root = Path(output_root)
    (root / "outputs").mkdir(parents=True, exist_ok=True)
    (root / "figures").mkdir(parents=True, exist_ok=True)
    orders, customers, items = load_data(data_dir)
    all_orders, purchase = prepare_purchases(orders, customers, items)
    counts, retention = cohort_retention(purchase)
    metrics = monthly_metrics(purchase, all_orders)
    delivery = delivery_repeat_analysis(purchase)
    hypotheses = prioritization(all_orders, purchase, retention)
    result_tables = {
        "monthly_metrics": metrics,
        "cohort_counts": counts,
        "cohort_retention_pct": retention,
        "delivery_repeat_90d": delivery,
        "hypothesis_prioritization": hypotheses,
    }
    for name, table in result_tables.items():
        table.to_csv(root / "outputs" / f"{name}.csv",
                     index=name != "hypothesis_prioritization")
    figs = root / "figures"
    plot_cohorts(retention, counts, figs / "cohort_retention.png")
    plot_dashboard(metrics, counts, retention, delivery,
                   figs / "marketplace_dashboard.png")
    plot_hypotheses(hypotheses, figs / "hypothesis_prioritization.png")
    plt.close("all")
    return result_tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output-root", default=".")
    args = parser.parse_args()
    run(args.data_dir, args.output_root)
