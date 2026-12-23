import duckdb
import pandas as pd

con = duckdb.connect("zippto.duckdb")

# Calculate weekly night orders by city
df = con.execute("""
    SELECT
        DATE_TRUNC('week', date) AS week_start,
        city,
        COUNT(*) AS orders
    FROM order_economics
    WHERE hour_band = 'Night'
    GROUP BY week_start, city
    ORDER BY week_start
""").df()

con.close()

weekly = df.pivot(
    index="week_start",
    columns="city",
    values="orders"
).fillna(0)

weekly = weekly.reindex(
    pd.date_range(
        weekly.index.min(),
        weekly.index.max(),
        freq="W-MON"
    ),
    fill_value=0
)

# Split historical data for validation
train = weekly.iloc[:-2]
test = weekly.iloc[-2:]

# Predict last two weeks using training data
prediction = train.tail(4).mean()

errors = test.sub(prediction).abs()

mae = errors.stack().mean()

wape = errors.sum().sum() / test.sum().sum() * 100

print("\nHistorical Weekly Orders:")
print(weekly)

print("\nValidation MAE:", round(mae, 2))
print("Validation WAPE (%):", round(wape, 2))

# Forecast next four weeks using all historical data
forecast = pd.DataFrame(
    [weekly.tail(4).mean()] * 4,
    index=pd.date_range(
        weekly.index.max() + pd.Timedelta(days=7),
        periods=4,
        freq="W-MON"
    )
).round().astype(int)

forecast["Total"] = forecast.sum(axis=1)

print("\nFour-Week Night Demand Forecast:")
print(forecast)

forecast.to_csv("reports/demand_forecast.csv",
                index_label="week_start")

weekly.to_csv("reports/historical_demand.csv",
              index_label="week_start")