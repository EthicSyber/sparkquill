---
title: pandas
group: Libraries
summary: DataFrames for loading, inspecting, filtering, cleaning, grouping, joining and exporting tabular data, with the patterns that keep code fast.
---
```bash
uv add pandas openpyxl      # openpyxl for Excel files
```

```python
import pandas as pd
```

## Load and look

```python
df = pd.read_csv("sales.csv", parse_dates=["date"])
# also: pd.read_excel("x.xlsx"), pd.read_json(...), pd.read_sql(query, con), pd.read_parquet(...)

df.head()          # first 5 rows
df.shape           # (rows, columns)
df.dtypes          # column types
df.info()          # types and missing values
df.describe()      # count, mean, min, max … for number columns
df["region"].value_counts()
```

## Select

```python
df["amount"]                         # one column (a Series)
df[["date", "amount"]]               # several columns
df.loc[df["amount"] > 100]           # rows by condition
df.loc[(df["region"] == "north") & (df["amount"] > 100), ["date", "amount"]]
df.query("region == 'north' and amount > 100")
df.iloc[0], df.iloc[:10]             # by position
```

> [!PITFALL]
> Combine conditions with `&`, `|` and `~`, each side in brackets. `and`/`or` raise "The truth value of a Series is ambiguous".

## Add and clean

```python
df["amount_eur"] = df["amount"] * 0.92            # vectorized: no loop
df["month"] = df["date"].dt.to_period("M")
df["region"] = df["region"].str.strip().str.lower()
df = df.rename(columns={"amt": "amount"})
df = df.dropna(subset=["amount"])                 # drop rows missing amount
df["note"] = df["note"].fillna("")
df = df.drop_duplicates()
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")   # bad values → NaN
```

> [!TIP]
> Avoid looping over rows (`for i, row in df.iterrows()`): it's 100× slower than column maths. Express the change as an operation on whole columns.

## Group and summarize

```python
df.groupby("region")["amount"].sum()
df.groupby(["region", "month"]).agg(total=("amount", "sum"), orders=("amount", "size"))
df.pivot_table(index="month", columns="region", values="amount", aggfunc="sum", fill_value=0)
df.sort_values("amount", ascending=False).head(10)
```

## Combine

```python
merged = orders.merge(customers, on="customer_id", how="left")   # SQL-style join
both = pd.concat([jan, feb], ignore_index=True)                  # stack rows
```

## Save

```python
df.to_csv("clean.csv", index=False)
df.to_excel("report.xlsx", index=False, sheet_name="Sales")
df.to_json("data.json", orient="records", indent=2)
```

## Try it

```python
import io
import pandas as pd

csv = io.StringIO("""date,region,amount
2026-12-01,north,120
2026-12-03,south,80
2026-12-15,north,45
2026-11-28,south,200
2026-12-20,east,
""")
df = pd.read_csv(csv, parse_dates=["date"]).dropna(subset=["amount"])
df["month"] = df["date"].dt.strftime("%Y-%m")
summary = df.groupby(["month", "region"], as_index=False)["amount"].sum()
print(summary.to_string(index=False))
print("biggest sale:", df.loc[df["amount"].idxmax(), "region"])
```

> [!NOTE]
> pandas 3 (2026) turned on copy-on-write and a dedicated string type by default. Code that modified a slice in place (`df[df.x > 0]["y"] = 1`) no longer changes the original: use `df.loc[df.x > 0, "y"] = 1`. For very large data, look at **polars** or **DuckDB**.
