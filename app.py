from pathlib import Path
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "clean" / "orders_clean.csv"

st.set_page_config(page_title="Shop Sales Dashboard", page_icon="🛍️", layout="wide")
st.title("🛍️ Shop Sales Dashboard")
st.caption("Explore sales, orders, customer ratings and delivery performance.")

if not DATA_FILE.exists():
    st.error("Cleaned data was not found. Run the data pipeline first.")
    st.code("python pipeline.py\nstreamlit run app.py", language="powershell")
    st.stop()

data = pd.read_csv(DATA_FILE)
required = {"order_id", "category", "city", "total", "order_date", "rating", "delivery_days"}
missing = required - set(data.columns)
if missing:
    st.error("The cleaned CSV is missing columns: " + ", ".join(sorted(missing)))
    st.stop()

if data.empty:
    st.warning("There are no valid orders to display. Check data/raw/orders.csv and run pipeline.py again.")
    st.stop()

data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce")
data["month"] = data["order_date"].dt.strftime("%Y-%m")
for col in ("total", "rating", "delivery_days"):
    data[col] = pd.to_numeric(data[col], errors="coerce")
data["city"] = data["city"].fillna("Unknown").astype(str)
data["category"] = data["category"].fillna("Unknown").astype(str)

st.sidebar.header("Filters")
cities = sorted(data["city"].unique().tolist())
categories = sorted(data["category"].unique().tolist())
chosen_cities = st.sidebar.multiselect("City", cities, default=cities)
chosen_categories = st.sidebar.multiselect("Category", categories, default=categories)
view = data[data["city"].isin(chosen_cities) & data["category"].isin(chosen_categories)]

if view.empty:
    st.info("No orders match the selected filters. Select at least one city and category.")
    st.stop()

a, b, c = st.columns(3)
a.metric("Total sales (Rs)", f"{view['total'].sum():,.0f}")
b.metric("Orders", f"{len(view):,}")
avg_rating = view["rating"].mean()
c.metric("Average rating", "—" if pd.isna(avg_rating) else f"{avg_rating:.2f} / 5")

left, right = st.columns(2)
with left:
    st.subheader("Sales by category")
    st.bar_chart(view.groupby("category")["total"].sum().sort_values(ascending=False))
with right:
    st.subheader("Sales per month")
    monthly = view.dropna(subset=["month"]).groupby("month")["total"].sum().sort_index()
    st.line_chart(monthly)

st.subheader("Delivery days and customer rating")
st.scatter_chart(view.dropna(subset=["delivery_days", "rating"]), x="delivery_days", y="rating")
st.subheader("Orders")
st.dataframe(view, use_container_width=True, hide_index=True)
st.download_button("Download filtered orders (CSV)", view.to_csv(index=False).encode("utf-8"), "filtered_orders.csv", "text/csv")
