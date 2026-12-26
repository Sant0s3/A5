# %% Imports and configuration
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

BASE_PATH = Path(__file__).resolve().parent
SOURCE_CSV = BASE_PATH / "day.csv"
CHART_SIZE = (8, 4.5)
CHART_RESOLUTION = 150

for option, value in (("display.width", 140), ("display.max_columns", 20)):
    pd.set_option(option, value)

# Season codes follow the UCI variable table
SEASON_LOOKUP = dict(enumerate(["Winter", "Spring", "Summer", "Fall"], start=1))
SEASONS = list(SEASON_LOOKUP.values())
SKY_LOOKUP = dict(enumerate(
    ["Clear or partly cloudy", "Mist or cloudy", "Light rain or snow", "Heavy rain or snow"], start=1
))
# Bounds used to turn the normalised temperature back into Celsius
CELSIUS_LOW, CELSIUS_HIGH = -8, 39


def export_chart(figure, filename):
    figure.savefig(BASE_PATH / filename, dpi=CHART_RESOLUTION, bbox_inches="tight")
    plt.close(figure)
    print("Chart written:", filename)


# %% Read data and run quality checks
rides = pd.read_csv(SOURCE_CSV, parse_dates=["dteday"])
dates = rides["dteday"]
zero_humidity = rides["hum"].eq(0)

print("Table dimensions:", rides.shape)
print("Type of date column:", dates.dtype)
print("Period covered:", dates.min().date(), "-", dates.max().date())
print("Total null cells:", rides.isna().sum().sum())
print("Repeated rows:", rides.duplicated().sum())
print("Repeated dates:", dates.duplicated().sum())
print("Rows where casual + registered matches cnt:",
      rides["cnt"].eq(rides["casual"] + rides["registered"]).sum(), "/", len(rides))
print("Zero-humidity records:", zero_humidity.sum(),
      rides.loc[zero_humidity, "dteday"].dt.strftime("%Y-%m-%d").tolist())

# %% Derived features
rides = rides.assign(
    season_label=rides["season"].map(SEASON_LOOKUP),
    sky_condition=rides["weathersit"].map(SKY_LOOKUP),
    celsius=rides["temp"] * (CELSIUS_HIGH - CELSIUS_LOW) + CELSIUS_LOW,
    cal_year=dates.dt.year,
    cal_month=dates.dt.month,
)

preview_cols = ["dteday", "season", "season_label", "weathersit", "sky_condition", "temp", "celsius"]
print(rides[preview_cols].head())
print("\nStart date, end date and length of every season:")
print(rides.groupby("season_label")["dteday"].agg(["min", "max", "count"]).reindex(SEASONS))
print("\nMonthly breakdown of winter (21 Dec - 20 Mar):")
winter_rows = rides.query("season_label == 'Winter'")
print(winter_rows.groupby("cal_month")["dteday"].agg(["min", "max", "count"]))
print("\nRecord count for each weather code:")
print(rides["weathersit"].value_counts().sort_index())
print(f"Temperature span (°C): {rides['celsius'].min():.1f} / {rides['celsius'].max():.1f}")

# %% Summary of daily demand
demand = rides["cnt"]
lower_quart, upper_quart = demand.quantile([0.25, 0.75])
spread = upper_quart - lower_quart
floor_limit = lower_quart - 1.5 * spread
ceil_limit = upper_quart + 1.5 * spread
extremes = rides[(demand < floor_limit) | (demand > ceil_limit)]

print(f"Observations: {len(demand)}")
print(f"Average: {demand.mean():.1f}")
print(f"Middle value: {demand.median():.1f}")
print(f"Standard deviation: {demand.std():.1f}")
print(f"Quartiles: {lower_quart:.1f} / {upper_quart:.1f} (range {spread:.1f})")
print(f"Skewness: {demand.skew():.2f}")
print(f"Outlier limits: [{floor_limit:.1f}, {ceil_limit:.1f}]")
print(f"Outlier count: {len(extremes)}")
quietest, busiest = demand.idxmin(), demand.idxmax()
print(f"Quietest day: {dates[quietest].date()} ({demand.min()} rides)")
print(f"Busiest day: {dates[busiest].date()} ({demand.max()} rides)")
print("\nThree weakest days:")
print(rides.nsmallest(3, "cnt")[["dteday", "cnt", "season_label", "sky_condition"]].to_string(index=False))

# %% Chart 1: histogram of demand
print("Typical daily demand per year:", rides.groupby("cal_year")["cnt"].median().to_dict())

figure, panel = plt.subplots(figsize=CHART_SIZE)
sns.histplot(x=demand, bins=30, ax=panel)
panel.axvline(demand.median(), color="black", linestyle="--", label=f"median = {demand.median():,.0f}")
panel.set(
    title=f"Daily demand varies widely: the middle 50% runs from {lower_quart:,.0f} to {upper_quart:,.0f}",
    xlabel="Bikes rented per day",
    ylabel="Count of days",
)
panel.legend()
export_chart(figure, "demand_histogram.png")

# %% Chart 2: demand under each sky condition
present = set(rides["sky_condition"])
sky_stats = (
    rides.groupby("sky_condition")["cnt"]
    .agg(n_days="count", mid="median", avg="mean")
    .reindex([name for name in SKY_LOOKUP.values() if name in present])
)
print(sky_stats.round(1))
fair_mid = sky_stats.at["Clear or partly cloudy", "mid"]
wet_mid = sky_stats.at["Light rain or snow", "mid"]
print(f"Drop in median from clear to light rain/snow: {(fair_mid - wet_mid) / fair_mid * 100:.1f}%")
print("Seasonal split of light rain/snow days:",
      rides.loc[rides["weathersit"] == 3, "season_label"].value_counts().to_dict())

figure, panel = plt.subplots(figsize=CHART_SIZE)
columns = panel.bar(sky_stats.index, sky_stats["mid"], color="steelblue")
for column, n_days in zip(columns, sky_stats["n_days"]):
    center = column.get_x() + column.get_width() / 2
    panel.text(center, column.get_height() + 80, f"n = {n_days} days", ha="center")
panel.set_ylim(0, sky_stats["mid"].max() * 1.15)
panel.set(
    title="Light rain or snow coincides with much lower demand",
    xlabel="Sky condition",
    ylabel="Median bikes rented per day",
)
export_chart(figure, "demand_by_sky.png")

# %% Chart 3: demand against temperature
overall_corr = rides["celsius"].corr(demand)
print(f"Correlation of temperature with demand: {overall_corr:.2f} ({len(rides)} days)")

figure, panel = plt.subplots(figsize=CHART_SIZE)
panel.scatter(rides["celsius"], demand, alpha=0.5, s=15)
panel.set(
    title=f"Demand rises on warmer days (r = {overall_corr:.2f}, n = {len(rides)} days)",
    xlabel="Temperature (°C)",
    ylabel="Bikes rented per day",
)
export_chart(figure, "demand_vs_temperature.png")

# %% Chart 4: month-by-month comparison of the two years
by_month = rides.pivot_table(index="cal_month", columns="cal_year", values="cnt", aggfunc="sum")
print(by_month)
annual = rides.groupby("cal_year")["cnt"].sum()
print("Days recorded each year:", rides.groupby("cal_year").size().to_dict())
print("Annual ride totals:", annual.to_dict())
print(f"Growth from 2011 to 2012: {(annual[2012] - annual[2011]) / annual[2011] * 100:+.1f}%")
print("Months in which 2012 beat 2011:", by_month[2012].gt(by_month[2011]).sum(), "/ 12")
for yr, series in by_month.items():
    print(f"Best month of {yr}: {series.idxmax()} ({series.max():.0f} rides)")

figure, panel = plt.subplots(figsize=CHART_SIZE)
for yr, series in by_month.items():
    panel.plot(series.index, series, marker="o", label=str(yr))
panel.set_ylim(0, by_month.max().max() * 1.1)
panel.set_xticks(range(1, 13))
panel.set(
    title="2012 outperformed 2011 in all twelve months",
    xlabel="Calendar month (1 = January)",
    ylabel="Bikes rented per month",
)
panel.legend(title="Year")
export_chart(figure, "monthly_comparison.png")

# %% Chart 5: does season confound the temperature effect?


def temp_demand_corr(subset):
    return subset["celsius"].corr(subset["cnt"])


season_groups = rides.groupby("season_label")
season_summary = pd.DataFrame({
    "n_days": season_groups["cnt"].count(),
    "corr": season_groups[["celsius", "cnt"]].apply(temp_demand_corr),
}).reindex(SEASONS)
print(season_summary.round(2))
print(f"Correlation across all days: {overall_corr:.2f}")
year_season = rides.groupby(["cal_year", "season_label"])[["celsius", "cnt"]].apply(temp_demand_corr)
print(year_season.unstack()[SEASONS].round(2))

figure, panels = plt.subplots(1, 4, figsize=(16, 4.5), sharey=True)
for panel, name in zip(panels, SEASONS):
    sns.scatterplot(
        data=rides[rides["season_label"] == name],
        x="celsius", y="cnt", hue="cal_year", palette="deep", s=18, ax=panel,
    )
    panel.set(
        title=f"{name} (r = {season_summary.at[name, 'corr']:.2f}, {season_summary.at[name, 'n_days']} days)",
        xlabel="Temperature (°C)",
        ylabel="Bikes rented per day",
    )
    panel.legend(title="Year")
figure.suptitle("Within a single season temperature matters less, and not at all in summer", y=1.02)
export_chart(figure, "seasonal_temperature_panels.png")

# %% Dataset description to share with an AI (schema and statistics, no rows)
raw_fields = rides.columns[:16]
print(rides[raw_fields].dtypes.to_string())
print(rides[raw_fields].describe().round(3).to_string())

# %% Testing the claim "Higher humidity causes fewer rentals"
print("Required fields present:", {"hum", "cnt"}.issubset(rides.columns))
print(f"Correlation of humidity with demand: {rides['hum'].corr(rides['cnt']):.2f} ({len(rides)} days)")
rides["humidity_group"] = pd.qcut(rides["hum"], 4, labels=["Q1 driest", "Q2", "Q3", "Q4 wettest"])
print(rides.groupby("humidity_group", observed=True)["cnt"].agg(["count", "median"]))
print("Typical humidity for each sky condition:",
      rides.groupby("sky_condition")["hum"].median().round(2).to_dict())
