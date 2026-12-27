# Daily Bike Demand in Washington D.C. (2011-2012): Exploratory Analysis

## Overview

- The typical (median) day saw 4,548 rentals, over 731 days.
- 2012 was ahead of 2011 in all twelve months, and 64.9% ahead for the year.
- Demand rose with temperature (r = 0.63), though less strongly within individual seasons.
- The median on light rain or snow days was 62.5% below that on clear days.

These results are exploratory associations, not causal effects.

**Source:** Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894 (CC BY 4.0), file `day.csv`.

## 1. Purpose

The Operations Manager asked: "Rentals go up and down and I do not know why. Help me plan bike rebalancing and maintenance for the next quarter."

The analysis should therefore help decide when, and in what weather, most bikes need to be ready, and which quiet periods suit maintenance. Demand is measured as `cnt`, the number of bikes rented in a day (`casual + registered`).

We ask:

1. Across all 731 days, what are the median, IQR and 1.5 × IQR outlier count for daily `cnt`?
2. How does median daily `cnt` compare across the three observed weather categories, and how many days are in each category?
3. Across the full 2011–2012 period, what is the Pearson correlation between `temp_c` and daily `cnt`?
4. For each calendar month, how does the total `cnt` in 2012 compare with the same month in 2011?
5. Within each season, how does the Pearson correlation between `temp_c` and `cnt` compare with the overall correlation?

## 2. Preparing the data

The file has 731 rows and 16 columns covering 2011-01-01 to 2012-12-31, with `dteday` read as a date. It has no null cells, repeated rows or repeated dates, and `casual + registered` matches `cnt` on every day.

These features were derived without altering values or dropping rows:

| Feature | How it is built |
|---|---|
| `season_name` | 1 Winter, 2 Spring, 3 Summer, 4 Fall (UCI table; code 1 runs 21 December to 20 March) |
| `sky_condition` | From `weathersit`: 1 Clear or partly cloudy, 2 Mist or cloudy, 3 Light rain or snow, 4 Heavy rain or snow (never occurs) |
| `temp_c` | `temp x 47 - 8`, reversing the UCI scaling (t_min = -8, t_max = 39); spans -5.2 to 32.5 °C |
| `cal_year`, `cal_month` | Taken from `dteday` |

A humidity of 0 on 2011-03-10 is implausible. The row stays because its rental count is real and humidity is used only in the AI claim test.

### Daily demand at a glance (731 days)

| Statistic | Value |
|---|---:|
| Mean | 4,504.3 |
| Median | 4,548.0 |
| Standard deviation | 1,937.2 |
| First / third quartile | 3,152.0 / 5,956.0 |
| Interquartile range | 2,804.0 |
| Skewness | -0.05 |
| Outlier limits | -1,054.0 to 10,162.0 |

No day falls outside the limits, so none was removed. The quietest day (22 rentals, 2012-10-29, light rain or snow) is a genuine low. Mean and median are close and skew is near zero, but we still lead with the median and IQR because the two years sit at very different levels.

## 3. Results

All five results are exploratory.

### F1. The middle half of days ran from 3,152 to 5,956 rentals
**EXPLORATORY.** Across **n = 731 days**, the median was 4,548 and the full range was 22 to 8,714. Part of this spread comes from mixing two years, with medians of 3,740 (2011) and 5,927 (2012).

*Chart: `fig1_daily_rentals_distribution.png` (code section "Chart 1")*

### F2. Demand was much lower in light rain or snow
**EXPLORATORY.** 
| Sky condition | Days | Median rentals |
|---|---:|---:|
| Clear or partly cloudy | 463 | 4,844 |
| Mist or cloudy | 247 | 4,040 |
| Light rain or snow | 21 | 1,817 |

The wet-day median is 62.5% below the clear-day median. The wet group is small, and 10 of its 21 days are in Fall, so season may explain part of the gap.

*Chart: `fig2_rentals_by_weather.png` (code section "Chart 2")*

### F3. Warmer days tended to have more rentals
**EXPLORATORY.** Across **n = 731 days**, temperature and demand have a Pearson correlation of **r = 0.63**. The pattern flattens on the hottest days, and temperature also shifts with season and year (see F5).

*Chart: `fig3_temperature_vs_rentals.png` (code section "Chart 3")*

### F4. 2012 led 2011 in every month
**EXPLORATORY.** Annual rentals rose from 1,243,103 (365 days) to 2,049,576 (366 days), up 64.9%. The busiest months were June 2011 (143,512) and September 2012 (218,573). Two years cannot establish a lasting trend, and without fleet or station counts, system growth cannot be separated from demand.

*Chart: `fig4_monthly_rentals_trend.png` (code section "Chart 4")*

### F5. Within seasons, the temperature link weakens
**EXPLORATORY.** 
| Season | Days | r |
|---|---:|---:|
| Winter | 181 | 0.67 |
| Spring | 184 | 0.48 |
| Summer | 188 | -0.03 |
| Fall | 178 | 0.40 |
| All days | 731 | 0.63 |

Winter is slightly above the overall figure, the other seasons are below it, and summer shows essentially no linear link. Season is a likely confounder because it moves with both temperature and demand. Year is another: summer r is 0.02 in 2011 and -0.33 in 2012.

*Chart: `fig5_temperature_by_season.png` (code section "Chart 5")*

## 4. Testing an AI-suggested claim

Claude (Anthropic) was given only column names, data types and `describe()` output, with no raw rows, and asked for 5 hypotheses and the columns each uses. This one was tested, quoted unchanged:

> "Higher humidity causes fewer rentals (uses hum, cnt)."

- **Columns:** both `hum` and `cnt` exist.
- **Evidence:** r = -0.10 across 731 days. Excluding the single zero-humidity record changes r to -0.11, so that record does not change the interpretation. Median rentals from the driest to the most humid quarter are 4,587, 4,762.5, 4,710.5 and 4,035 (184, 182, 182 and 183 days), so only the top quarter is lower.
- **Confounding:** weather is a likely confounder, with median humidity of 0.89 on light rain or snow days against 0.57 on clear days.
- **Language:** "causes" is too strong for observational data.

**Verdict: not supported.**

## 5. Status of claims

| ID | Claim | Evidence | Status |
|---|---|---|---|
| F1 | Middle half of days: 3,152 to 5,956 rentals | n = 731; median 4,548; IQR 2,804 | EXPLORATORY |
| F2 | Fewer rentals in light rain or snow | 21 days; median 1,817 vs 4,844 on 463 clear days | EXPLORATORY; small weather group |
| F3 | Warmer days tended to have more rentals | Pearson r = 0.63; n = 731 | EXPLORATORY; association |
| F4 | All months higher in 2012 | 12/12 months; annual total +64.9% | EXPLORATORY; two years only |
| F5 | Temperature link differs within seasons | Seasonal r ranges from -0.03 to 0.67; year split changes summer r | EXPLORATORY; confounding |
| AI | Humidity causes fewer rentals | r = -0.10; quartile medians not steadily decreasing | Not supported |

## 6. Limitations and follow-up

**Limitations**

- The data are observational and cannot show what a change would cause.
- One city over two years may not represent other places or times.
- Weather groups are uneven, with no heavy rain or snow days at all.
- Daily totals hide the hourly pattern that rebalancing depends on.

**Follow-up**

- Use `hour.csv` to check whether R3 and R5 hold at matching hours of the day.
- Request monthly fleet and station counts to see whether the rise in R4 coincides with a larger system.

## 7. Reproducing the results

Place `eda_bike.py` and `day.csv` in the same folder. From that folder, run:

```bash
python eda_bike.py
```

On macOS or Linux, use `python3 eda_bike.py` if `python` points to Python 2. The script prints the summary statistics and saves all five chart files listed in Section 3 in the same directory. The submitted PNGs were regenerated by running this script against the included `day.csv`. Environment: Python 3.13, pandas 2.2.3, Matplotlib 3.11, Seaborn 0.13.2.
