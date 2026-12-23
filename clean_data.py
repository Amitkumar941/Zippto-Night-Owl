import pandas as pd
from pathlib import Path

# ==========================================
# 1. LOAD RAW DATA
# ==========================================

df = pd.read_csv("data/orders.csv", dtype={"order_id": str})

raw_rows = len(df)
raw_utc_rows = df["created_at"].str.endswith("Z").sum()
raw_test_rows = df["is_test"].sum()

print("Original rows:", raw_rows)

# ==========================================
# 2. REMOVE EXACT DUPLICATES
# ==========================================

df = df.drop_duplicates().copy()

exact_duplicates = raw_rows - len(df)
rows_after_duplicates = len(df)

# ==========================================
# 3. REMOVE TEST ORDERS
# ==========================================

before = len(df)

df = df[df["is_test"] == False].copy()

test_orders_removed = before - len(df)
rows_after_test_removal = len(df)

# ==========================================
# 4. STANDARDIZE CITY NAMES
# ==========================================

original_city = df["city"].copy()
cities_before = df["city"].nunique()

city_mapping = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

df["city"] = df["city"].str.strip().str.lower()
df["city"] = df["city"].replace(city_mapping)

cities_corrected = (original_city != df["city"]).sum()
cities_after = df["city"].nunique()

# ==========================================
# 5. CONVERT TIMESTAMPS TO IST
# ==========================================

utc_mask = df["created_at"].str.endswith("Z")
utc_converted = utc_mask.sum()

df["created_at_ist"] = pd.NaT

# Convert UTC timestamps to IST
df.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(df.loc[utc_mask, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps are treated as local IST
df.loc[~utc_mask, "created_at_ist"] = pd.to_datetime(
    df.loc[~utc_mask, "created_at"]
)

# ==========================================
# 6. CREATE TIME-BASED FEATURES
# ==========================================

df["hour"] = df["created_at_ist"].dt.hour
df["date"] = df["created_at_ist"].dt.date

# Night: 00:00 to 03:59 IST
df["hour_band"] = "Day"
df.loc[df["hour"] < 4, "hour_band"] = "Night"

# Night delivery launch date
launch_date = pd.Timestamp("2026-09-28")

df["since_launch"] = df["created_at_ist"] >= launch_date

# Dataset week number
start_date = pd.Timestamp("2026-08-03")

df["week"] = (
    (df["created_at_ist"].dt.normalize() - start_date)
    .dt.days // 7
) + 1

# ==========================================
# 7. REMOVE LOGICAL DUPLICATES
# ==========================================

before = len(df)

# Verify repeated IDs contain identical business data
business_columns = [
    col for col in df.columns
    if col not in ["created_at", "source_system", "order_id"]
]

conflicts = (
    df.groupby("order_id")[business_columns]
    .nunique(dropna=False)
    .gt(1)
    .any(axis=1)
)

assert not conflicts.any(), (
    "Conflicting order IDs found. Investigate before deduplication."
)

df = df.drop_duplicates(
    subset=["order_id"], keep="first"
).copy()

logical_duplicates = before - len(df)

total_duplicates = exact_duplicates + logical_duplicates

# ==========================================
# 8. SEPARATE ORDER STATUSES
# ==========================================

delivered = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()
cancelled = df[df["status"] == "CANCELLED"].copy()

# ==========================================
# 9. RECONCILE REFUNDS
# ==========================================

# Remove -R suffix to identify original order
refunds["original_order_id"] = (
    refunds["order_id"].str.removesuffix("-R")
)

# Check unmatched refunds
unmatched_refunds = (
    ~refunds["original_order_id"].isin(delivered["order_id"])
).sum()

assert unmatched_refunds == 0, "Unmatched refunds found!"

# Calculate refund amount for each original order
refund_summary = refunds.groupby(
    "original_order_id", as_index=False
)["gmv"].sum()

refund_summary = refund_summary.rename(
    columns={
        "original_order_id": "order_id",
        "gmv": "refund_amount"
    }
)

# Convert negative refund values to positive amounts
refund_summary["refund_amount"] *= -1

# Join refunds with delivered orders
delivered = delivered.merge(
    refund_summary,
    on="order_id",
    how="left",
    validate="one_to_one"
)

# Orders without refunds
delivered["refund_amount"] = (
    delivered["refund_amount"].fillna(0)
)

# Calculate net GMV
delivered["net_gmv"] = (
    delivered["gmv"] - delivered["refund_amount"]
).round(2)

# ==========================================
# 10. CREATE DELIVERY PERFORMANCE FEATURE
# ==========================================

delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

# ==========================================
# 11. VALIDATE CLEANED DATA
# ==========================================

assert delivered["order_id"].is_unique, "Duplicate IDs found!"

assert delivered["created_at_ist"].notna().all(), (
    "Missing timestamps found!"
)

assert delivered["delivered_minutes"].notna().all(), (
    "Missing delivery minutes found!"
)

assert set(delivered["city"].unique()) == {
    "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"
}, "Unexpected city names!"

assert (delivered["net_gmv"] >= 0).all(), (
    "Negative net GMV found!"
)

refund_difference = round(
    refunds["gmv"].sum() + delivered["refund_amount"].sum(),
    2
)

assert refund_difference == 0, "Refund reconciliation failed!"

# ==========================================
# 12. SAVE CLEANED DATASET
# ==========================================

delivered.to_csv("data/cleaned_orders.csv", index=False)

# ==========================================
# 13. CREATE DATA QUALITY AUDIT REPORT
# ==========================================

audit = {
    "Original raw rows": raw_rows,
    "Exact duplicates removed": exact_duplicates,
    "Rows after exact deduplication": rows_after_duplicates,
    "Raw test rows": raw_test_rows,
    "Test rows removed": test_orders_removed,
    "Rows after test removal": rows_after_test_removal,
    "City names before cleaning": cities_before,
    "City names corrected": cities_corrected,
    "City names after cleaning": cities_after,
    "Raw UTC rows": raw_utc_rows,
    "UTC rows converted": utc_converted,
    "Logical duplicates removed": logical_duplicates,
    "Total duplicates removed": total_duplicates,
    "Cleaned cancelled records": len(cancelled),
    "Cleaned refund records": len(refunds),
    "Unmatched refunds": unmatched_refunds,
    "Final delivered orders": len(delivered),
    "Orders with refunds": (delivered["refund_amount"] > 0).sum(),
    "Missing IST timestamps": delivered["created_at_ist"].isna().sum(),
    "Missing delivery minutes": delivered["delivered_minutes"].isna().sum(),
    "Remaining duplicate delivered IDs": delivered["order_id"].duplicated().sum(),
    "Total GMV": round(delivered["gmv"].sum(), 2),
    "Total refunds": round(delivered["refund_amount"].sum(), 2),
    "Total net GMV": round(delivered["net_gmv"].sum(), 2),
    "Refund reconciliation difference": refund_difference
}

audit_df = pd.DataFrame(
    audit.items(),
    columns=["Metric", "Value"]
)

Path("reports").mkdir(exist_ok=True)

audit_df.to_csv(
    "reports/data_quality_audit.csv",
    index=False
)

# ==========================================
# 14. DISPLAY FINAL SUMMARY
# ==========================================

print("\n" + "=" * 55)
print("ZIP PTO NIGHT OWL - DATA CLEANING REPORT")
print("=" * 55)

for metric, value in audit.items():
    print(f"{metric}: {value}")

print("\nAll validation checks passed!")
print("Cleaned dataset: data/cleaned_orders.csv")
print("Audit report: reports/data_quality_audit.csv")
print("\nDATA CLEANING COMPLETED SUCCESSFULLY!")