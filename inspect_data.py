import pandas as pd

# Load orders dataset
df = pd.read_csv("data/orders.csv")

# Check total rows and columns
print("Dataset shape:", df.shape)

# Display column names
print("\nColumn names:")
print(df.columns.tolist())

# Display first five rows
print("\nFirst 5 rows:")
print(df.head())

# Check missing values
print("\nMissing values:")
print(df.isnull().sum())

# Check exact duplicate rows
print("\nDuplicate rows:")
print(df.duplicated().sum())
print("\nTotal raw rows:")
print(len(df))

print("\nOrder status counts:")
print(df["status"].value_counts())

print("\nCity names:")
print(df["city"].value_counts())

print("\nSource systems:")
print(df["source_system"].value_counts())

print("\nTest orders:")
print(df["is_test"].value_counts())

print("\nNegative GMV rows:")
print((df["gmv"] < 0).sum())

print("\nRepeated order IDs:")
print(df["order_id"].duplicated().sum())

print("\nMissing delivery minutes by status:")
print(df[df["delivered_minutes"].isna()]["status"].value_counts())
# Inspect timestamps by source system

print("\nApp timestamps:")
print(
    df[df["source_system"] == "app"]
    [["created_at", "source_system"]].head(10)
)

print("\nLegacy POS timestamps:")
print(
    df[df["source_system"] == "legacy_pos"]
    [["created_at", "source_system"]].head(10)
)

# Inspect timestamp endings
print("\nTimestamp endings by source:")
print(
    df.groupby("source_system")["created_at"]
    .apply(lambda x: x.str[-6:].value_counts().head(5))
)