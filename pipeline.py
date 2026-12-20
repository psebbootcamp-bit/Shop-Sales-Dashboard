from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
CHART_DIR = BASE_DIR / "charts"
for folder in (RAW_DIR, CLEAN_DIR, CHART_DIR):
    folder.mkdir(parents=True, exist_ok=True)

CUSTOMERS_FILE = RAW_DIR / "customers.csv"
ORDERS_FILE = RAW_DIR / "orders.csv"


def require_columns(df, required, filename):
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"{filename} is missing required columns: {', '.join(missing)}")


def main():
    if not CUSTOMERS_FILE.exists() or not ORDERS_FILE.exists():
        raise FileNotFoundError(
            "Raw CSV files not found. Put customers.csv and orders.csv in data/raw/."
        )

    customers = pd.read_csv(CUSTOMERS_FILE)
    orders = pd.read_csv(ORDERS_FILE)
    require_columns(customers, ["customer_id", "city"], "customers.csv")
    require_columns(orders, ["order_id", "customer_id", "category", "qty", "price", "rating", "order_date", "delivery_days"], "orders.csv")

    print(f"Customers: {len(customers)} | Orders: {len(orders)}")
    raw_count = len(orders)
    orders = orders.drop_duplicates().copy()
    duplicates_removed = raw_count - len(orders)

    orders["category"] = orders["category"].fillna("Unknown").astype(str).str.strip().str.title()
    orders["category"] = orders["category"].replace({"Electronic": "Electronics", "Clothes": "Clothing"})
    orders["price"] = (orders["price"].astype(str)
                       .str.replace(r"(?i)rs\.?\s*", "", regex=True)
                       .str.replace(",", "", regex=False).str.strip())
    orders["price"] = pd.to_numeric(orders["price"], errors="coerce")
    for col in ("qty", "delivery_days", "rating"):
        orders[col] = pd.to_numeric(orders[col], errors="coerce")
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")

    orders["reason"] = ""
    checks = [
        (orders["qty"].isna(), "Quantity is missing or invalid"),
        ((orders["qty"] < 1), "Quantity is below 1"),
        (orders["price"].isna(), "Price is missing or invalid"),
        ((orders["price"] <= 0), "Price must be greater than zero"),
        ((orders["price"] > 100000), "Price is too high"),
        (orders["order_date"].isna(), "Date does not exist"),
    ]
    for mask, reason in checks:
        orders.loc[(orders["reason"] == "") & mask, "reason"] = reason

    rejected = orders.loc[orders["reason"] != ""].copy()
    clean_orders = orders.loc[orders["reason"] == ""].drop(columns="reason").copy()
    customers = customers.drop_duplicates().copy()
    customers["city"] = customers["city"].fillna("Unknown").astype(str).str.strip().str.title()
    clean_orders["total"] = clean_orders["qty"] * clean_orders["price"]

    db_path = BASE_DIR / "data" / "shop.db"
    with sqlite3.connect(db_path) as con:
        customers.to_sql("customers", con, if_exists="replace", index=False)
        clean_orders.to_sql("orders", con, if_exists="replace", index=False)
        query = """SELECT o.*, COALESCE(c.city, 'Unknown') AS city
                   FROM orders o LEFT JOIN customers c
                   ON o.customer_id = c.customer_id"""
        data = pd.read_sql_query(query, con)

    data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce")
    data.to_csv(CLEAN_DIR / "orders_clean.csv", index=False)
    rejected.to_csv(CLEAN_DIR / "rejected_orders.csv", index=False)

    # Save analysis charts (safe even when no clean rows remain).
    if not data.empty:
        by_category = data.groupby("category")["total"].sum().sort_values(ascending=False)
        plt.figure(figsize=(9, 5)); by_category.plot(kind="bar")
        plt.title("Sales by Category"); plt.xlabel("Category"); plt.ylabel("Sales (Rs)")
        plt.tight_layout(); plt.savefig(CHART_DIR / "1_category.png"); plt.close()

        data["month"] = data["order_date"].dt.strftime("%Y-%m")
        by_month = data.groupby("month")["total"].sum().sort_index()
        plt.figure(figsize=(10, 5)); by_month.plot(marker="o")
        plt.title("Monthly Sales"); plt.xlabel("Month"); plt.ylabel("Sales (Rs)")
        plt.tight_layout(); plt.savefig(CHART_DIR / "2_month.png"); plt.close()

        plt.figure(figsize=(8, 5)); plt.scatter(data["delivery_days"], data["rating"])
        plt.title("Delivery Days vs Customer Rating"); plt.xlabel("Delivery Days"); plt.ylabel("Rating")
        plt.tight_layout(); plt.savefig(CHART_DIR / "3_rating.png"); plt.close()

    report_path = BASE_DIR / "quality_report.txt"
    with report_path.open("w", encoding="utf-8") as report:
        report.write(f"Raw orders: {raw_count}\nDuplicates removed: {duplicates_removed}\n")
        report.write(f"Rejected orders: {len(rejected)}\nClean orders: {len(clean_orders)}\n\n")
        report.write(rejected[["order_id", "reason"]].to_string(index=False))

    print("\nPipeline completed successfully.")
    print(f"Clean orders: {len(clean_orders)} | Rejected: {len(rejected)}")
    print(f"Database: {db_path}")
    print(f"Clean CSV: {CLEAN_DIR / 'orders_clean.csv'}")


if __name__ == "__main__":
    main()
