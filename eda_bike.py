
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "day.csv"
OUTPUT_DPI = 160

SEASON_CODES = {
    1: "Winter",
    2: "Spring",
    3: "Summer",
    4: "Fall"
}

WEATHER_CODES = {
    1: "Clear or partly cloudy",
    2: "Mist or cloudy",
    3: "Light rain or snow",
    4: "Heavy rain or snow"
}

SEASON_SEQUENCE = ["Winter", "Spring", "Summer", "Fall"]
WEATHER_SEQUENCE = list(WEATHER_CODES.values())


def read_source():
    frame = pd.read_csv(DATASET)
    frame["dteday"] = pd.to_datetime(frame["dteday"])

    required_fields = {
        "dteday", "season", "weathersit", "temp",
        "hum", "cnt", "casual", "registered"
    }

    missing_fields = required_fields.difference(frame.columns)

    if missing_fields:
        raise ValueError(f"Missing required columns: {sorted(missing_fields)}")

    source_columns = frame.columns[:16].tolist()

    return frame, source_columns


def inspect_source(frame):
    calendar = frame["dteday"]

    print("\n========== DATA QUALITY ==========")
    print("Dataset shape:", frame.shape)
    print("Date datatype:", calendar.dtype)
    print("Coverage:", calendar.min().date(), "to", calendar.max().date())
    print("Missing cells:", int(frame.isna().sum().sum()))
    print("Duplicate records:", int(frame.duplicated().sum()))
    print("Duplicate calendar dates:", int(calendar.duplicated().sum()))

    valid_totals = frame["cnt"].eq(
        frame["casual"].add(frame["registered"])
    )

    print(
        "Correct rental totals:",
        f"{valid_totals.sum()} / {len(frame)}"
    )

    invalid_humidity = frame["hum"].eq(0)

    print("Zero-humidity observations:", int(invalid_humidity.sum()))

    if invalid_humidity.any():
        affected_dates = calendar.loc[invalid_humidity].dt.strftime(
            "%Y-%m-%d"
        ).tolist()
        print("Affected dates:", affected_dates)


def prepare_features(frame):
    result = frame.copy()

    result["season_label"] = result["season"].replace(SEASON_CODES)
    result["weather_label"] = result["weathersit"].replace(WEATHER_CODES)

    result["temperature_celsius"] = result["temp"].mul(47).sub(8)

    result["calendar_year"] = result["dteday"].dt.year
    result["calendar_month"] = result["dteday"].dt.month

    return result


def examine_calendar(frame):
    print("\n========== CALENDAR ANALYSIS ==========")

    selected = [
        "dteday",
        "season",
        "season_label",
        "weathersit",
        "weather_label",
        "temp",
        "temperature_celsius"
    ]

    print(frame[selected].head().to_string(index=False))

    seasonal_dates = (
        frame.groupby("season_label")["dteday"]
        .agg(first_day="min", last_day="max", observations="size")
        .reindex(SEASON_SEQUENCE)
    )

    print("\nSeason coverage:")
    print(seasonal_dates)

    winter = frame.loc[frame["season_label"].eq("Winter")]

    print("\nWinter records by calendar month:")
    print(
        winter.groupby(winter["dteday"].dt.month)["dteday"]
        .agg(first_day="min", last_day="max", observations="size")
    )

    print("\nWeather code frequencies:")
    print(frame["weathersit"].value_counts().sort_index())

    print(
        "\nTemperature range:",
        f"{frame['temperature_celsius'].min():.1f} to",
        f"{frame['temperature_celsius'].max():.1f} °C"
    )


def calculate_demand_statistics(frame):
    rentals = frame["cnt"]

    first_quartile, third_quartile = rentals.quantile(
        [0.25, 0.75]
    )

    interquartile_range = third_quartile - first_quartile

    minimum_boundary = first_quartile - 1.5 * interquartile_range
    maximum_boundary = third_quartile + 1.5 * interquartile_range

    unusual_days = frame.loc[
        rentals.lt(minimum_boundary) |
        rentals.gt(maximum_boundary)
    ]

    lowest_position = rentals.idxmin()
    highest_position = rentals.idxmax()

    print("\n========== DAILY DEMAND STATISTICS ==========")
    print("Number of observations:", rentals.size)
    print(f"Arithmetic mean: {rentals.mean():.1f}")
    print(f"Median: {rentals.median():.1f}")
    print(f"Sample standard deviation: {rentals.std():.1f}")
    print(
        f"Q1: {first_quartile:.1f} | Q3: {third_quartile:.1f}"
    )
    print(f"IQR: {interquartile_range:.1f}")
    print(f"Skewness: {rentals.skew():.2f}")

    print(
        f"Outlier boundaries: {minimum_boundary:.1f} to "
        f"{maximum_boundary:.1f}"
    )

    print("Observations outside boundaries:", len(unusual_days))

    print(
        "Minimum-demand date:",
        frame.at[lowest_position, "dteday"].date(),
        "| Rentals:",
        rentals.loc[lowest_position]
    )

    print(
        "Maximum-demand date:",
        frame.at[highest_position, "dteday"].date(),
        "| Rentals:",
        rentals.loc[highest_position]
    )

    print("\nThree days with the lowest demand:")

    print(
        frame.nsmallest(3, "cnt")[
            ["dteday", "cnt", "season_label", "weather_label"]
        ].to_string(index=False)
    )

    return first_quartile, third_quartile


def export_figure(figure, filename):
    destination = ROOT / filename

    figure.savefig(
        destination,
        dpi=OUTPUT_DPI,
        bbox_inches="tight"
    )

    plt.close(figure)

    print("Generated:", destination.name)


def visualize_demand_distribution(frame, lower_quartile, upper_quartile):
    rentals = frame["cnt"]
    median_value = rentals.median()

    annual_medians = frame.groupby("calendar_year")["cnt"].median()

    print("\nMedian daily demand by year:")
    print(annual_medians.to_dict())

    figure, axis = plt.subplots(figsize=(9, 5))

    axis.hist(
        rentals,
        bins=30,
        edgecolor="white",
        linewidth=0.8
    )

    axis.axvspan(
        lower_quartile,
        upper_quartile,
        alpha=0.18,
        label="Middle 50% of observations"
    )

    axis.axvline(
        median_value,
        linestyle="--",
        linewidth=2,
        color="black",
        label=f"Median: {median_value:,.0f}"
    )

    axis.set_title("Distribution of daily bicycle rental demand")
    axis.set_xlabel("Daily rentals")
    axis.set_ylabel("Number of days")
    axis.legend()

    export_figure(figure, "daily_demand_overview.png")


def examine_weather_effect(frame):
    weather_summary = (
        frame.groupby("weather_label")["cnt"]
        .agg(
            observations="size",
            median_demand="median",
            average_demand="mean"
        )
        .reindex(WEATHER_SEQUENCE)
        .dropna()
    )

    print("\n========== WEATHER COMPARISON ==========")
    print(weather_summary.round(1))

    clear_median = weather_summary.loc[
        "Clear or partly cloudy", "median_demand"
    ]

    rainy_median = weather_summary.loc[
        "Light rain or snow", "median_demand"
    ]

    reduction = (
        (clear_median - rainy_median) / clear_median
    ) * 100

    print(
        f"Median demand reduction during light rain/snow: "
        f"{reduction:.1f}%"
    )

    rainy_days = frame.loc[frame["weathersit"].eq(3)]

    print(
        "Rainy-day seasonal distribution:",
        rainy_days["season_label"].value_counts().to_dict()
    )

    figure, axis = plt.subplots(figsize=(10, 5))

    distributions = [
        frame.loc[
            frame["weather_label"].eq(condition), "cnt"
        ].dropna().to_numpy()
        for condition in weather_summary.index
    ]

    positions = np.arange(1, len(distributions) + 1)

    box = axis.boxplot(
        distributions,
        positions=positions,
        patch_artist=True,
        showmeans=True,
        medianprops={"color": "black", "linewidth": 2},
        meanprops={
            "marker": "D",
            "markerfacecolor": "white",
            "markeredgecolor": "black"
        }
    )

    for patch in box["boxes"]:
        patch.set_alpha(0.65)

    axis.set_xticks(positions)
    axis.set_xticklabels(
        weather_summary.index,
        rotation=12,
        ha="right"
    )

    for position, (_, record) in zip(
        positions, weather_summary.iterrows()
    ):
        axis.text(
            position,
            axis.get_ylim()[1] * 0.94,
            f"n={int(record['observations'])}",
            ha="center",
            fontsize=9
        )

    axis.set_title("Rental demand distribution across weather conditions")
    axis.set_xlabel("Weather classification")
    axis.set_ylabel("Daily rentals")

    export_figure(figure, "weather_impact_comparison.png")


def investigate_temperature(frame):
    temperature = frame["temperature_celsius"]
    rentals = frame["cnt"]

    correlation = temperature.corr(rentals)

    print("\n========== TEMPERATURE RELATIONSHIP ==========")
    print(
        f"Pearson correlation: {correlation:.2f} "
        f"based on {len(frame)} observations"
    )

    figure, axis = plt.subplots(figsize=(9, 5))

    axis.scatter(
        temperature,
        rentals,
        alpha=0.45,
        s=22
    )

    axis.set_title(
        f"Temperature and daily rental demand (r = {correlation:.2f})"
    )

    axis.set_xlabel("Temperature (°C)")
    axis.set_ylabel("Daily rentals")

    export_figure(
        figure,
        "temperature_demand_relationship.png"
    )

    return correlation


def compare_annual_performance(frame):
    monthly_totals = (
        frame.groupby(["calendar_month", "calendar_year"])["cnt"]
        .sum()
        .unstack("calendar_year")
        .sort_index()
    )

    yearly_totals = frame.groupby("calendar_year")["cnt"].sum()
    yearly_days = frame.groupby("calendar_year")["cnt"].size()

    print("\n========== ANNUAL PERFORMANCE ==========")
    print("\nMonthly rental totals:")
    print(monthly_totals)

    print("\nRecorded days per year:")
    print(yearly_days.to_dict())

    print("\nAnnual rental totals:")
    print(yearly_totals.to_dict())

    growth = (
        yearly_totals.loc[2012] - yearly_totals.loc[2011]
    ) / yearly_totals.loc[2011] * 100

    print(f"Annual growth from 2011 to 2012: {growth:+.1f}%")

    monthly_wins = monthly_totals[2012].gt(monthly_totals[2011])

    print(
        "Months where 2012 exceeded 2011:",
        f"{monthly_wins.sum()} / 12"
    )

    for year in monthly_totals.columns:
        peak_month = monthly_totals[year].idxmax()

        print(
            f"Peak month in {year}: {peak_month} "
            f"({monthly_totals.at[peak_month, year]:,.0f} rentals)"
        )

    figure, axis = plt.subplots(figsize=(10, 5))

    month_positions = np.arange(1, 13)
    bar_width = 0.36

    for offset, year in zip(
        [-bar_width / 2, bar_width / 2],
        monthly_totals.columns
    ):
        axis.bar(
            month_positions + offset,
            monthly_totals[year],
            width=bar_width,
            label=str(year)
        )

    axis.set_xticks(month_positions)
    axis.set_xticklabels(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
         "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    )

    axis.set_title("Monthly rental volume: 2011 compared with 2012")
    axis.set_xlabel("Calendar month")
    axis.set_ylabel("Total rentals")
    axis.legend(title="Year")

    export_figure(
        figure,
        "annual_monthly_demand_comparison.png"
    )


def assess_seasonal_confounding(frame, overall_correlation):
    seasonal_results = {}

    for season in SEASON_SEQUENCE:
        subset = frame.loc[frame["season_label"].eq(season)]

        seasonal_results[season] = {
            "observations": len(subset),
            "correlation": subset[
                "temperature_celsius"
            ].corr(subset["cnt"])
        }

    seasonal_table = pd.DataFrame.from_dict(
        seasonal_results,
        orient="index"
    )

    print("\n========== SEASONAL CONFOUNDING ANALYSIS ==========")
    print(seasonal_table.round(2))

    print(f"\nOverall temperature correlation: {overall_correlation:.2f}")

    yearly_results = (
        frame.groupby(["calendar_year", "season_label"])
        .apply(
            lambda part: part["temperature_celsius"].corr(part["cnt"]),
            include_groups=False
        )
        .unstack()
        .reindex(columns=SEASON_SEQUENCE)
    )

    print("\nTemperature correlations by year and season:")
    print(yearly_results.round(2))

    figure, panels = plt.subplots(
        2,
        2,
        figsize=(13, 9),
        sharey=True
    )

    for panel, season in zip(
        panels.flat, SEASON_SEQUENCE
    ):
        seasonal_data = frame.loc[
            frame["season_label"].eq(season)
        ]

        for year, group in seasonal_data.groupby("calendar_year"):
            panel.scatter(
                group["temperature_celsius"],
                group["cnt"],
                alpha=0.55,
                s=20,
                label=str(year)
            )

        result = seasonal_table.loc[season]

        panel.set_title(
            f"{season}: r={result['correlation']:.2f}, "
            f"n={int(result['observations'])}"
        )

        panel.set_xlabel("Temperature (°C)")
        panel.set_ylabel("Daily rentals")
        panel.legend(title="Year")

    figure.suptitle(
        "Temperature and rental demand within individual seasons",
        fontsize=14
    )

    figure.tight_layout()

    export_figure(
        figure,
        "seasonal_temperature_analysis.png"
    )

    print(
        "\nInterpretation: Comparing the overall correlation with "
        "within-season correlations helps investigate whether season "
        "influences the observed temperature-demand relationship."
    )


def prepare_ai_reference(frame, original_columns):
    print("\n========== AI DATASET REFERENCE ==========")

    schema = frame.loc[:, original_columns]

    print("\nOriginal variable types:")
    print(schema.dtypes.to_string())

    print("\nDescriptive statistics:")
    print(schema.describe().round(3).to_string())

    print(
        "\nOnly the original dataset schema and aggregate statistics "
        "are displayed; individual raw records are not included."
    )


def investigate_humidity(frame):
    print("\n========== HUMIDITY CLAIM INVESTIGATION ==========")

    available = {"hum", "cnt"}.issubset(frame.columns)

    print("Required variables available:", available)

    if not available:
        return

    humidity_correlation = frame["hum"].corr(frame["cnt"])

    print(
        f"Humidity-demand Pearson correlation: "
        f"{humidity_correlation:.2f} "
        f"across {len(frame)} days"
    )

    frame = frame.copy()

    frame["humidity_quartile"] = pd.qcut(
        frame["hum"],
        q=4,
        labels=[
            "Q1 driest",
            "Q2",
            "Q3",
            "Q4 wettest"
        ]
    )

    quartile_summary = (
        frame.groupby("humidity_quartile", observed=True)["cnt"]
        .agg(
            observations="size",
            median_demand="median"
        )
    )

    print("\nDemand across humidity quartiles:")
    print(quartile_summary)

    weather_humidity = (
        frame.groupby("weather_label")["hum"]
        .median()
        .reindex(WEATHER_SEQUENCE)
    )

    print("\nMedian humidity within each weather condition:")
    print(weather_humidity.round(2).to_dict())

    print(
        "\nInterpretation: A negative correlation alone does not prove "
        "that humidity causes lower rentals. Weather conditions and "
        "seasonal differences may influence both humidity and demand."
    )


def run_analysis():
    dataset, original_schema = read_source()

    inspect_source(dataset)

    enriched_data = prepare_features(dataset)

    examine_calendar(enriched_data)

    first_quartile, third_quartile = calculate_demand_statistics(
        enriched_data
    )

    visualize_demand_distribution(
        enriched_data,
        first_quartile,
        third_quartile
    )

    examine_weather_effect(enriched_data)

    overall_correlation = investigate_temperature(enriched_data)

    compare_annual_performance(enriched_data)

    assess_seasonal_confounding(
        enriched_data,
        overall_correlation
    )

    prepare_ai_reference(
        enriched_data,
        original_schema
    )

    investigate_humidity(enriched_data)

    print("\n========== ANALYSIS COMPLETED ==========")


if __name__ == "__main__":
    run_analysis()
