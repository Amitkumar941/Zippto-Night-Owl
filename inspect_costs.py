import pandas as pd
import json

# Inspect cost sheet
with open("data/cost_sheet.json", "r") as file:
    costs = json.load(file)

print("\n===== COST SHEET =====")
print(json.dumps(costs, indent=4))

# Inspect supporting datasets
files = [
    "cost_rider_by_hour",
    "stores",
    "riders",
    "experiment_assignment"
]

for name in files:

    df = pd.read_csv(f"data/{name}.csv")

    print(f"\n===== {name.upper()} =====")

    print("Shape:", df.shape)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nSample records:")
    print(df.head().to_string(index=False))

    print("\nMissing values:")
    print(df.isna().sum())